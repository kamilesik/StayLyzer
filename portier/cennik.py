"""Etap 1: cennik startowy na typy apartamentów i Etap 2: powiadomienia o istotnych zmianach.

Cennik startowy upraszcza propozycje nocy do tego, co właściciel wpisuje w system rezerwacji:
okresy (miesiące i wydarzenia) x dzień powszedni / weekend x typ apartamentu.
Typ obserwowany na Booking.com (own_unit_type) dostaje cenę z silnika, pozostałe typy
przesuwamy proporcją cen bazowych z konfiguracji klienta. Min/max z konfiguracji obcinają wynik.
"""
import json
import statistics
from datetime import date
from pathlib import Path

from .pricing import EVENTS_2027, PEAK, SHOULDER, apply_profile, limits

MNF = ["Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec", "Lipiec", "Sierpień", "Wrzesień",
       "Październik", "Listopad", "Grudzień"]


def _round(x, r=10):
    return int(round(x / r) * r)


def periods(nights, events=None):
    """Okresy cennika: wydarzenia osobno, reszta po miesiącach. events: [(od, do, pct, nazwa)]."""
    ev = {}
    for s, e, _, name in (EVENTS_2027 if events is None else events):
        for n in nights:
            if s <= n["date"] <= e:
                ev[n["date"]] = name.split(",")[0].split(" (")[0]
    out = {}
    for n in nights:
        # miesiąc dzielimy na część przed wakacjami i w wakacjach (np. czerwiec 1-25 i 26-30)
        key = ("ev", ev[n["date"]]) if n["date"] in ev else ("m", n["month"], bool(n.get("peak")))
        out.setdefault(key, []).append(n)
    return out


def price_list(res, client, profile, events=None, ustawienia=None):
    types = client.get("unit_types", [])
    ref_id = client.get("compset", {}).get("own_unit_type") or (types[0]["id"] if types else None)
    ref = next((t for t in types if t["id"] == ref_id), None)
    lo, hi = limits(client)
    rows = []
    for key, ns in periods(res["nights"], events).items():
        kind, k = key[0], key[1]
        ns = [n for n in ns if not n.get("sold")]
        if not ns:
            continue
        prop = {n["date"]: apply_profile(n, profile, min_pln=lo, max_pln=hi, ustawienia=ustawienia)[0] for n in ns}
        wk = [prop[n["date"]] for n in ns if n["dow"] in (4, 5)]
        wd = [prop[n["date"]] for n in ns if n["dow"] not in (4, 5)]
        a, b = ns[0]["date"], ns[-1]["date"]
        m = int(a[5:7])
        closed = all(n["closed"] for n in ns)
        own_ms = [n["min_stay"] for n in ns if n.get("min_stay")]
        peak = all(n.get("peak", PEAK[0] <= date.fromisoformat(n["date"]) <= PEAK[1]) for n in ns)
        ms_now = min(own_ms) if own_ms else None
        ms_new = ms_now if peak else (min(ms_now, 3) if ms_now else 3)
        row = {"label": k if kind == "ev" else MNF[k - 1], "event": kind == "ev", "from": a, "to": b,
               "closed": closed, "min_stay_now": ms_now, "min_stay": ms_new, "types": []}
        for t in types:
            f = (t["base_price_pln"] / ref["base_price_pln"]) if ref and t.get("base_price_pln") else 1.0
            vals = []
            for xs in (wd, wk):
                if not xs:
                    vals.append(None)
                    continue
                v = statistics.median(xs) * f
                if t.get("min_price_pln"):
                    v = max(v, t["min_price_pln"])
                if t.get("max_price_pln"):
                    v = min(v, t["max_price_pln"])
                vals.append(_round(v))
            row["types"].append({"id": t["id"], "name": t["name"], "weekday": vals[0], "weekend": vals[1]})
        rows.append(row)
    rows.sort(key=lambda r: (r["from"], not r["event"]))
    return {"profile": profile, "ref_type": ref_id, "rows": rows}


def alerts(res, profile, state_path, min_pln=None, limity=(None, None), ustawienia=None):
    """Noce z istotną zmianą względem ostatnio wysłanej propozycji (albo ceny obecnej, gdy pierwszy raz).

    Zwraca (lista zmian, nowy stan). Stan pamięta ostatnio zgłoszoną cenę każdej nocy, więc ta sama
    propozycja nie wraca codziennie: powiadomienie idzie tylko, gdy coś się naprawdę zmieniło.
    """
    from .pricing import PROFILES
    pr = PROFILES[profile]
    state = {}
    p = Path(state_path)
    if p.exists():
        state = json.loads(p.read_text(encoding="utf-8"))
    sent = state.get("sent", {})
    first = not sent
    out = []
    fx = float(res.get("fx") or 1.0)
    for n in res["nights"]:
        if n.get("sold") or n["closed"]:
            continue
        new, total, alert = apply_profile(n, profile, min_pln=limity[0], max_pln=limity[1], ustawienia=ustawienia)
        last = sent.get(n["date"], {})
        # zmianę liczymy w EUR (w tej walucie są dane), żeby sama zmiana kursu EUR/PLN nie wywoływała powiadomień
        base_eur = last.get("eur") or (last["price"] / fx if "price" in last else n["current_pln"] / fx)
        diff_eur = new / fx - base_eur
        diff = round(diff_eur * fx)
        if abs(diff) >= (min_pln or pr["alert_pln"]) and abs(diff_eur) / base_eur >= max(pr["alert_pct"], 0.03):
            out.append({"date": n["date"], "now": n["current_pln"], "last": last.get("price"),
                        "new": new, "diff": diff, "why": [s["label"] for s in sorted(n["signals"], key=lambda s: -abs(s["pct"]))][:3]})
            sent[n["date"]] = {"price": new, "eur": round(new / fx, 2), "on": res["scanned"]}
    if first:
        # pierwszy przebieg: punkt odniesienia = cała propozycja (to jest cennik startowy), bez listy zmian
        for n in res["nights"]:
            if not (n.get("sold") or n["closed"]):
                pv = apply_profile(n, profile, min_pln=limity[0], max_pln=limity[1], ustawienia=ustawienia)[0]
                sent[n["date"]] = {"price": pv, "eur": round(pv / fx, 2), "on": res["scanned"]}
        out = []
    return out, {"profile": profile, "sent": sent, "updated": res["scanned"]}


def digest_md(changes, scanned, report_url=None):
    """Krótki komunikat (Markdown) z zakresami nocy, gotowy do e-maila, WhatsAppa lub zgłoszenia na GitHubie."""
    if not changes:
        return ""
    groups = []
    for c in changes:
        g = groups[-1] if groups else None
        if g and g["new"] == c["new"] and (date.fromisoformat(c["date"]) - date.fromisoformat(g["to"])).days == 1:
            g["to"] = c["date"]
            g["n"] += 1
        else:
            groups.append({"from": c["date"], "to": c["date"], "new": c["new"], "now": c["now"], "n": 1, "why": c["why"]})
    lines = [f"**Propozycja zmian cen** (dane z {scanned}), {len(changes)} nocy:", ""]
    for g in groups:
        rng = g["from"] if g["from"] == g["to"] else f"{g['from']} – {g['to']}"
        lines.append(f"- {rng}: **{g['new']} zł** (teraz {g['now']} zł, {(g['new'] / g['now'] - 1) * 100:+.0f}%); "
                     f"powody: {', '.join(g['why']) or 'rynek'}")
    if report_url:
        lines += ["", f"Szczegóły i uzasadnienie każdej nocy: {report_url}"]
    return "\n".join(lines)
