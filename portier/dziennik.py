"""Dziennik zmian cen (etap A planu cen dynamicznych): kto, co, kiedy i dlaczego zmienił.

Codzienny przebieg raportu dopisuje do pliku JSON Lines (jedna zmiana w wierszu, w prywatnym repozytorium
klienta) trzy rodzaje wpisów:

- ``silnik``: propozycja zmiany ceny wysłana w powiadomieniu (zakres nocy, cena przed i po, skąd zmiana),
- ``wlasciciel``: zmiana ustawień w pliku klienta (poziom, składniki, korekty dni, granice min/max),
- ``booking``: zmiana ceny obserwowanej na Booking.com (czyli to, co właściciel naprawdę wpisał).

Wpisy ``silnik`` i ``booking`` mają zakres nocy, więc w etapie B (historia rezerwacji) da się sprawdzić,
czy zmiana przyniosła rezerwacje po 7 i 30 dniach. Stan potrzebny do wykrywania zmian (ostatnie ustawienia,
ostatnie ceny z Booking.com) leży obok dziennika w pliku ``<dziennik>.stan.json``.
"""
import json
from datetime import date
from pathlib import Path

from . import ustawienia as ust_mod

PROG_BOOKING_PLN = 10   # mniejsze różnice ceny z Booking.com to szum odtwarzania ceny nocy z pobytów


def _zakresy(noce, klucz):
    """Kolejne noce z tą samą wartością klucza → zakresy {od, do, noce, ...}."""
    out = []
    for n in sorted(noce, key=lambda x: x["date"]):
        g = out[-1] if out else None
        if g and klucz(n) == g["_k"] and (date.fromisoformat(n["date"]) - date.fromisoformat(g["do"])).days == 1:
            g["do"], g["noce"] = n["date"], g["noce"] + 1
        else:
            out.append({"_k": klucz(n), "od": n["date"], "do": n["date"], "noce": 1, **{"_n": n}})
    return out


def migawka_ustawien(client):
    """To, co właściciel ustawia w pliku klienta i co wpływa na cenę."""
    pr = (client or {}).get("pricing") or {}
    typy = {t["id"]: {"min": t.get("min_price_pln"), "max": t.get("max_price_pln")}
            for t in (client or {}).get("unit_types") or []}
    return {"poziom": ust_mod.poziom(pr.get("profile")), "skladniki": pr.get("skladniki") or {},
            "korekty": pr.get("korekty") or [], "granice": typy}


def _opis_ustawien(stare, nowe):
    """Lista zdań o zmianach ustawień (porównanie dwóch migawek)."""
    out = []
    if stare["poziom"] != nowe["poziom"]:
        P = ust_mod.POZIOMY
        out.append(f"Poziom ogólny: {P[stare['poziom']]['label']} → {P[nowe['poziom']]['label']}")
    for sid in sorted(set(stare["skladniki"]) | set(nowe["skladniki"])):
        a, b = stare["skladniki"].get(sid) or {}, nowe["skladniki"].get(sid) or {}
        if a != b:
            nazwa = ust_mod.PO_ID.get(sid, {}).get("nazwa", sid)
            out.append(f"Składnik {nazwa}: {_cfg(a)} → {_cfg(b)}")
    ka = {json.dumps(k, sort_keys=True, default=str) for k in stare["korekty"]}
    kb = {json.dumps(k, sort_keys=True, default=str) for k in nowe["korekty"]}
    for k in sorted(kb - ka):
        out.append("Nowa korekta: " + _kor(json.loads(k)))
    for k in sorted(ka - kb):
        out.append("Usunięta korekta: " + _kor(json.loads(k)))
    for t in sorted(set(stare["granice"]) | set(nowe["granice"])):
        a, b = stare["granice"].get(t) or {}, nowe["granice"].get(t) or {}
        for f, nazwa in (("min", "Cena minimalna"), ("max", "Cena maksymalna")):
            if a.get(f) != b.get(f):
                out.append(f"{nazwa} ({t}): {a.get(f) or 'brak'} → {b.get(f) or 'brak'} zł")
    return out


def _cfg(c):
    if not c:
        return "automatycznie"
    stan = {"auto": "automatycznie", "zasada": "Twoja zasada", "wylaczony": "wyłączony"}.get(c.get("stan", "auto"))
    if c.get("poziom"):
        stan += f", poziom {ust_mod.POZIOMY[ust_mod.poziom(c['poziom'])]['label']}"
    if c.get("wartosci"):
        stan += " (" + ", ".join(f"{k}: {v:+}%" for k, v in c["wartosci"].items()) + ")"
    return stan


def _kor(k):
    od, do = str(k.get("od")), str(k.get("do") or k.get("od"))
    zakres = od if od == do else f"{od} – {do}"
    w = {"procent": f"{k.get('wartosc')}%", "stala": f"{k.get('wartosc')} zł", "zamrozenie": "zamrożona cena"}
    return f"{zakres}, {w.get(k.get('rodzaj'), k.get('rodzaj'))}" + (f" ({k['powod']})" if k.get("powod") else "")


def wpisy(res, client, zmiany, stan, dzis):
    """Nowe wpisy dziennika i nowy stan. zmiany = lista z cennik.alerts() (to, co poszło w powiadomieniu)."""
    kiedy = dzis.isoformat()
    out = []
    # 1. właściciel: ustawienia
    nowe = migawka_ustawien(client)
    stare = stan.get("ustawienia")
    if stare is None:
        out.append({"kiedy": kiedy, "kto": "wlasciciel", "co": "ustawienia", "opis": ["Początek dziennika: "
                    "zapisujemy obecne ustawienia jako punkt wyjścia"], "po": nowe})
    elif stare != nowe:
        opis = _opis_ustawien(stare, nowe)
        if opis:
            out.append({"kiedy": kiedy, "kto": "wlasciciel", "co": "ustawienia", "opis": opis, "przed": stare, "po": nowe})
    # 2. silnik: propozycje wysłane w powiadomieniu
    for g in _zakresy(zmiany, lambda c: (c["new"], c["now"])):
        c = g["_n"]
        out.append({"kiedy": kiedy, "kto": "silnik", "co": "propozycja", "od": g["od"], "do": g["do"],
                    "noce": g["noce"], "przed": c["now"], "po": c["new"], "poprzednia": c.get("last"),
                    "opis": (c.get("why") or ["zaokrąglenie do pełnych 10 zł"])
                            + ([f"poprzednia propozycja: {c['last']} zł"] if c.get("last") else [])})
    # 3. Booking.com: cena obecna zmieniona (tylko noce w sprzedaży)
    ceny = {n["date"]: n["current_pln"] for n in res["nights"]
            if n.get("current_src") == "booking" and not n.get("closed")}
    stare_ceny = stan.get("booking") or {}
    zm = [{"date": d, "a": stare_ceny[d], "b": v} for d, v in ceny.items()
          if d in stare_ceny and abs(v - stare_ceny[d]) >= PROG_BOOKING_PLN]
    for g in _zakresy(zm, lambda z: (round(z["a"], -1), round(z["b"], -1))):
        z = g["_n"]
        out.append({"kiedy": kiedy, "kto": "booking", "co": "cena", "od": g["od"], "do": g["do"], "noce": g["noce"],
                    "przed": z["a"], "po": z["b"],
                    "opis": [f"Cena na Booking.com zmieniona o {(z['b'] / z['a'] - 1) * 100:+.0f}%".replace("-", "−")]})
    for e in out:
        e.pop("_k", None)
        e.pop("_n", None)
    nowy_stan = {"ustawienia": nowe, "booking": {**stare_ceny, **ceny}, "aktualizacja": kiedy}
    return out, nowy_stan


def zapisz(sciezka, res, client, zmiany, dzis):
    """Dopisuje wpisy do dziennika (JSON Lines) i aktualizuje stan obok. Zwraca liczbę nowych wpisów.

    Drugi przebieg tego samego dnia nie dubluje wpisów silnika: wpisy z dzisiejszą datą i tym samym
    zakresem nocy i ceną są pomijane.
    """
    p = Path(sciezka)
    ps = p.with_name(p.stem + ".stan.json")
    stan = json.loads(ps.read_text(encoding="utf-8")) if ps.exists() else {}
    nowe, nowy_stan = wpisy(res, client, zmiany, stan, dzis)
    stare = czytaj(p)
    klucz = lambda e: (e["kiedy"], e["kto"], e["co"], e.get("od"), e.get("do"), e.get("po") if e["co"] != "ustawienia" else None)
    juz = {klucz(e) for e in stare if e["kiedy"] == dzis.isoformat()}
    nowe = [e for e in nowe if klucz(e) not in juz]
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        for e in nowe:
            f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
    ps.write_text(json.dumps(nowy_stan, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return len(nowe)


def czytaj(sciezka):
    p = Path(sciezka)
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


KTO = {"silnik": "Propozycja silnika", "wlasciciel": "Twoje ustawienia", "booking": "Zmiana na Booking.com"}
MG = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października",
      "listopada", "grudnia"]


def _d(s):
    d = date.fromisoformat(s)
    return f"{d.day} {MG[d.month - 1]}"


def md(sciezka, najwiecej=200):
    """Dziennik jako Markdown, najnowsze na górze (raporty/dziennik.md)."""
    e = czytaj(sciezka)[::-1][:najwiecej]
    L = ["# Dziennik zmian cen", "",
         "Najnowsze na górze. „Propozycja silnika” to zmiana wysłana w powiadomieniu, „Zmiana na Booking.com” to "
         "cena, którą widzimy w sprzedaży, „Twoje ustawienia” to zmiany w pliku ustawień.", ""]
    if not e:
        return "\n".join(L + ["Brak wpisów."]) + "\n"
    L += ["| Dzień | Kto | Noce | Zmiana | Opis |", "| --- | --- | --- | --- | --- |"]
    for x in e:
        noce = "" if "od" not in x else (_d(x["od"]) if x["od"] == x["do"] else f"{_d(x['od'])} – {_d(x['do'])}")
        zm = f"{x['przed']:.0f} → {x['po']:.0f} zł" if x.get("co") in ("propozycja", "cena") else ""
        d = date.fromisoformat(x["kiedy"])
        L.append(f"| {d.day} {MG[d.month - 1]} {d.year} r. | {KTO.get(x['kto'], x['kto'])} | {noce} | {zm} | "
                 f"{'; '.join(x.get('opis') or []).replace('|', '/')} |")
    return "\n".join(L) + "\n"
