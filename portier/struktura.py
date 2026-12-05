"""Profil cenowy obiektów z testu struktury cen (staylyzer.struktura).

Dla każdego obiektu (tylko ceny z Booking.com):
- osoby: cena za noc przy 1-6 osobach względem 2 osób (pobyt 7 nocy, a gdy brak, 3 nocy), dopłata za osobę
  w zł za noc, największa liczba osób z ofertą w jednej jednostce;
- długość: cena za noc przy 1-14 nocach względem 7 nocy (2 osoby), opłata za pobyt i rabat za długi pobyt;
- minimalny pobyt w dzień powszedni i w weekend;
- weekend: cena 1 nocy w piątek względem wtorku w tym samym miesiącu.
Każda liczba ma n (liczbę terminów); przy n < 3 pokazujemy „za mało danych”.

Uruchomienie: python -m portier.struktura --data <dane> --fx 4.45 --out profil.json [--html struktura.html]
"""
import argparse
import html
import json
import statistics
from pathlib import Path

import yaml

from . import warehouse
from .pricing import BOOKING_RE


def load(con, ref_like="ref LIKE 'struktura-%'"):
    """Najnowszy test każdego obiektu: {klucz: {(przyjazd, noce, osoby): cena lub None}}."""
    rows = con.execute(f"""
        WITH b AS (SELECT hotel_key, check_in, nights, adults, status, ref, observed_at,
                          TRY_CAST(regexp_extract(coalesce(offers, ''), '{BOOKING_RE}', 1) AS DOUBLE) AS bk
                   FROM rate_obs WHERE origin = 'monthscan' AND {ref_like} AND rooms = 1
                     AND status IN ('ok', 'empty')),
             last AS (SELECT hotel_key, max(observed_at) AS t FROM b GROUP BY 1)
        SELECT b.hotel_key, check_in, nights, adults, CASE WHEN status = 'ok' THEN bk END
        FROM b JOIN last ON b.hotel_key = last.hotel_key AND b.observed_at = last.t""").fetchall()
    out = {}
    for hk, ci, n, a, p in rows:
        out.setdefault(hk, {})[(ci, n, a)] = p
    return out


def _med(v):
    return (round(statistics.median(v), 3), len(v)) if len(v) >= 3 else (None, len(v))


def profile(obs, fx):
    dates = sorted({k[0] for k in obs})
    res = {"terminy": [d.isoformat() for d in dates]}
    # osoby
    base_n = 7 if any(obs.get((d, 7, 2)) for d in dates) else 3
    ppl = {}
    for g in range(1, 7):
        r = [obs[(d, base_n, g)] / obs[(d, base_n, 2)] for d in dates
             if obs.get((d, base_n, g)) and obs.get((d, base_n, 2))]
        ppl[g] = _med(r)
    res["osoby"] = {"noce": base_n, "wzgledem_2": {g: v for g, (v, n) in ppl.items()},
                    "n": {g: n for g, (v, n) in ppl.items()}}
    maxg = [g for g in range(1, 7) if any(obs.get((d, n, g)) for d in dates for n in (1, 2, 3, 4, 5, 7, 14))]
    res["max_osob"] = max(maxg) if maxg else None
    extra = [((obs[(d, base_n, 4)] - obs[(d, base_n, 2)]) / 2) * fx for d in dates
             if obs.get((d, base_n, 4)) and obs.get((d, base_n, 2))]
    res["doplata_za_osobe_pln"] = round(statistics.median(extra)) if len(extra) >= 3 else None
    # długość pobytu
    los = {}
    for L in (1, 2, 3, 4, 5, 7, 14):
        r = [obs[(d, L, 2)] / obs[(d, 7, 2)] for d in dates if obs.get((d, L, 2)) and obs.get((d, 7, 2))]
        los[L] = _med(r)
    res["dlugosc"] = {"wzgledem_7": {L: v for L, (v, n) in los.items()}, "n": {L: n for L, (v, n) in los.items()}}
    # opłata za pobyt daje r(L) = (1 + f/L) / (1 + f/7); rabat schodkowy daje skok przy jednej długości
    r = {L: v for L, (v, n) in los.items() if v}
    kind, fee_pln, tier = "brak", 0, None
    short = [L for L in (1, 2, 3) if L in r]
    if short and r[short[0]] > 1.05:
        L0 = short[0]
        f = 7 * (r[L0] - 1) / (7 / L0 - r[L0])          # f = opłata / cena nocy, z najkrótszego pobytu
        pred = {L: (1 + f / L) / (1 + f / 7) for L in r}
        if all(abs(pred[L] - r[L]) <= 0.03 for L in r if L not in (L0, 7, 14)):
            kind = "oplata"
            fees = [(obs[(d, L0, 2)] - obs[(d, 7, 2)]) * L0 * 7 / (7 - L0) * fx for d in dates
                    if obs.get((d, L0, 2)) and obs.get((d, 7, 2))]
            fee_pln = round(statistics.median(fees)) if fees else 0
        else:
            longer = [L for L in sorted(r) if L > L0 and r[L] <= 1.02]
            if longer:
                kind = "rabat_schodkowy"
                prev = max(L for L in r if L < longer[0])
                tier = {"od_nocy": longer[0], "rabat": round(1 - r[longer[0]] / r[prev], 3)}
    res["dlugosc"]["rodzaj"] = kind
    res["oplata_za_pobyt_pln"] = fee_pln
    res["rabat_schodkowy"] = tier
    r14 = los[14][0]
    res["rabat_14_nocy"] = round(1 - r14, 3) if r14 and r14 < 0.97 else 0
    # minimalny pobyt
    ms = {}
    for d in dates:
        ok = [L for L in (1, 2, 3, 4, 5, 7, 14) if obs.get((d, L, 2))]
        if ok:
            ms.setdefault("weekend" if d.weekday() in (4, 5) else "tydzien", []).append(min(ok))
    res["min_pobyt"] = {k: max(set(v), key=v.count) for k, v in ms.items()}
    # weekend: piątek vs wtorek tego samego miesiąca, 1 noc
    wk = []
    for d in dates:
        if d.weekday() == 4:
            tue = [x for x in dates if x.month == d.month and x.weekday() == 1]
            if tue and obs.get((d, 1, 2)) and obs.get((tue[0], 1, 2)):
                wk.append(obs[(d, 1, 2)] / obs[(tue[0], 1, 2)])
    res["weekend_wzgledem_tygodnia"] = round(statistics.median(wk), 3) if wk else None
    res["weekend_n"] = len(wk)
    return res


def describe(p):
    """Krótki opis po polsku do raportu."""
    out = []
    if p.get("oplata_za_pobyt_pln"):
        out.append(f"opłata za pobyt ok. {p['oplata_za_pobyt_pln']} zł")
    if p.get("rabat_schodkowy"):
        t = p["rabat_schodkowy"]
        out.append(f"od {t['od_nocy']} nocy taniej o {t['rabat']:.0%} za noc")
    if p.get("rabat_14_nocy"):
        out.append(f"rabat przy 14 nocach {p['rabat_14_nocy']:.0%}")
    d = p.get("doplata_za_osobe_pln")
    if d is not None:
        out.append("cena nie zależy od liczby osób" if abs(d) < 5 else f"dopłata ok. {d} zł za osobę i noc")
    if p.get("max_osob"):
        out.append(f"do {p['max_osob']} osób w jednostce")
    ms = p.get("min_pobyt", {})
    if ms:
        out.append("minimalny pobyt " + ", ".join(f"{v} {'noc' if v == 1 else 'noce' if v < 5 else 'nocy'} "
                                                  f"({'weekend' if k == 'weekend' else 'tydzień'})"
                                                  for k, v in sorted(ms.items())))
    return "; ".join(out) or "za mało danych"


def render(profiles, names, out):
    rows = "".join(f"<tr><td>{html.escape(names.get(k, k))}</td><td>{html.escape(describe(p))}</td></tr>"
                   for k, p in sorted(profiles.items(), key=lambda kv: names.get(kv[0], kv[0])))
    Path(out).write_text(f"""<!DOCTYPE html><html lang="pl"><meta charset="utf-8"><title>Struktura cen konkurencji</title>
<style>body{{font:15px/1.5 Inter,system-ui,sans-serif;max-width:960px;margin:32px auto;padding:0 16px;color:#16181d}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;border-bottom:1px solid #e3e5e8;padding:8px 6px;vertical-align:top}}</style>
<h1>Struktura cen konkurencji</h1><p>Test na wybranych terminach sezonu, ceny z Booking.com.</p>
<table><tr><th>Obiekt</th><th>Jak liczy cenę</th></tr>{rows}</table></html>""", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.struktura")
    ap.add_argument("--data", required=True)
    ap.add_argument("--fx", type=float, required=True)
    ap.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config.yml"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--html")
    a = ap.parse_args(argv)
    con = warehouse.connect(a.data)
    profiles = {hk: profile(obs, a.fx) for hk, obs in load(con).items()}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(profiles, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if a.html:
        cfg = yaml.safe_load(Path(a.config).read_text(encoding="utf-8"))
        render(profiles, {p["key"]: p["name"] for p in cfg.get("properties", []) if p.get("key")}, a.html)
    print(f"profil cenowy: {len(profiles)} obiektów")


if __name__ == "__main__":
    main()
