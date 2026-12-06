"""Cena według liczby gości (etap A planu cen dynamicznych).

Booking.com pozwala ustawić inną cenę dla 2, 3 i 4 osób w tym samym lokalu (cena za obłożenie). Ten moduł
porównuje, o ile drożej za 3., 4., 5. osobę biorą apartamenty z zestawu konkurencji, i proponuje dopłatę
właścicielowi, który dziś ma jedną cenę bez względu na liczbę gości.

Dane: test struktury cen (``portier.struktura``, ``profil/struktura.json``): mediana stosunku ceny dla g osób
do ceny dla 2 osób, z tych samych dni przyjazdu i tej samej długości pobytu (Booking.com).

Zasady:
- hotele (punkty odniesienia) pomijamy: cena hotelu za więcej osób to zwykle inny pokój;
- pomijamy obiekty, w których cena dla 4 osób jest co najmniej 1,6 razy wyższa niż dla 2: Booking.com
  pokazuje wtedy inny, większy lokal (np. Willa Art), a nie dopłatę za osobę w tym samym lokalu;
- do każdej liczby gości potrzeba co najmniej 3 obiektów z co najmniej 3 dniami (n); inaczej „za mało danych”;
- propozycja = mediana rynku, zaokrąglona do 10 zł za noc; nie dotyczy liczby gości ponad maksimum Twojego lokalu.
"""
import statistics

MIN_OBIEKTOW = 3
MIN_DNI = 3
INNY_LOKAL = 1.6


def zalecenie(struktura, own, pomin=(), ceny_miesiecy=None, max_gosci=None):
    """Zwraca słownik do raportu albo None, gdy brak danych o własnym obiekcie.

    struktura: {klucz: wynik portier.struktura.profile}; own: klucz własnego obiektu; pomin: hotele;
    ceny_miesiecy: {miesiąc: cena dla 2 osób w zł} (np. mediana cen obecnych); max_gosci: limit lokalu.
    """
    if not struktura or own not in struktura:
        return None
    o = struktura[own]["osoby"]["wzgledem_2"]
    max_g = max_gosci or struktura[own].get("max_osob") or 4
    pominiete, uzyte = [], {}
    for k, p in struktura.items():
        if k == own or k in pomin:
            continue
        w = {int(g): v for g, v in p["osoby"]["wzgledem_2"].items()}
        n = {int(g): v for g, v in p["osoby"]["n"].items()}
        if w.get(4) and w[4] >= INNY_LOKAL:
            pominiete.append({"obiekt": k, "powod": f"dla 4 osób cena ×{w[4]:.2f}: najpewniej inny, większy lokal".replace(".", ",")})
            continue
        uzyte[k] = {g: v for g, v in w.items() if v and n.get(g, 0) >= MIN_DNI}
    wiersze = []
    for g in range(3, max_g + 1):
        vals = [w[g] for w in uzyte.values() if g in w]
        own_r = o.get(str(g), o.get(g))
        if len(vals) < MIN_OBIEKTOW:
            wiersze.append({"osoby": g, "rynek": None, "n": len(vals), "ty": own_r})
            continue
        r = statistics.median(vals)
        wiersze.append({"osoby": g, "rynek": round(r, 3), "n": len(vals), "ty": own_r,
                        "rozrzut": [round(min(vals), 3), round(max(vals), 3)]})
    ceny = []
    for m, c2 in sorted((ceny_miesiecy or {}).items()):
        row = {"miesiac": m, "2": int(round(c2 / 10) * 10)}
        for w in wiersze:
            if w["rynek"]:
                row[str(w["osoby"])] = int(round(c2 * max(w["rynek"], w["ty"] or 1.0) / 10) * 10)
        ceny.append(row)
    dzialaj = [w for w in wiersze if w["rynek"] and (w["ty"] or 1.0) < w["rynek"] - 0.03]
    if dzialaj:
        w = dzialaj[-1]
        ile = f"{w['osoby']} osoby" if w["osoby"] < 5 else f"{w['osoby']} osób"
        tekst = (f"Za {ile} bierzesz tyle samo co za 2, a apartamenty z Twojej konkurencji biorą typowo o "
                 f"{(w['rynek'] - 1) * 100:.0f}% więcej (na podstawie {w['n']} obiektów). Proponujemy ustawić na "
                 "Booking.com cenę zależną od liczby gości: cena dla 2 osób zostaje bez zmian, dochodzi dopłata "
                 "za kolejne osoby.")
    elif any(w["rynek"] for w in wiersze):
        tekst = "Twoja dopłata za kolejne osoby jest zbliżona do rynku. Bez zmian."
    else:
        tekst = "Za mało danych o cenach dla 3 i więcej osób u konkurencji."
    return {"wiersze": wiersze, "ceny": ceny, "tekst": tekst, "pominiete": pominiete,
            "obiekty": sorted(uzyte), "max_gosci": max_g, "zmiana": bool(dzialaj)}


def ceny_2_osob(res):
    """Mediana ceny obecnej (2 osoby, Booking.com) w każdym miesiącu sezonu, tylko noce w sprzedaży."""
    m = {}
    for n in res["nights"]:
        if n.get("current_src") == "booking" and not n.get("closed"):
            m.setdefault(n["month"], []).append(n["current_pln"])
    return {k: statistics.median(v) for k, v in m.items()}
