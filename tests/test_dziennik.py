"""Dziennik zmian cen: wpisy silnika, właściciela i Booking.com, bez dublowania."""
from datetime import date

from portier import dziennik as D


def res(ceny):
    return {"nights": [{"date": d, "current_pln": v, "current_src": "booking", "closed": False} for d, v in ceny.items()]}


KLIENT = {"pricing": {"profile": "zrownowazony"}, "unit_types": [{"id": "ap5", "min_price_pln": 450}]}


def test_pierwszy_przebieg_zapisuje_punkt_wyjscia(tmp_path):
    p = tmp_path / "dziennik" / "k.jsonl"
    n = D.zapisz(p, res({"2027-06-01": 600}), KLIENT, [], date(2026, 12, 6))
    e = D.czytaj(p)
    assert n == 1 and e[0]["kto"] == "wlasciciel" and e[0]["po"]["poziom"] == "zalecany"
    assert (tmp_path / "dziennik" / "k.stan.json").exists()


def test_zmiany_ustawien_cen_booking_i_propozycje(tmp_path):
    p = tmp_path / "k.jsonl"
    D.zapisz(p, res({"2027-06-01": 600, "2027-06-02": 600, "2027-06-03": 600}), KLIENT, [], date(2026, 12, 6))
    k2 = {"pricing": {"profile": "odwazny", "skladniki": {"pogoda": {"stan": "wylaczony"}},
                      "korekty": [{"od": "2027-07-09", "do": "2027-07-11", "rodzaj": "procent", "wartosc": 10,
                                   "powod": "Regaty"}]},
          "unit_types": [{"id": "ap5", "min_price_pln": 480}]}
    zmiany = [{"date": "2027-06-04", "now": 600, "new": 560, "why": ["Rynek tanieje −40 zł"]},
              {"date": "2027-06-05", "now": 600, "new": 560, "why": ["Rynek tanieje −40 zł"]}]
    n = D.zapisz(p, res({"2027-06-01": 640, "2027-06-02": 640, "2027-06-03": 605}), k2, zmiany, date(2026, 12, 7))
    e = D.czytaj(p)[1:]
    assert n == 3
    wl = next(x for x in e if x["kto"] == "wlasciciel")
    assert "Poziom ogólny: Zalecany → Odważny" in wl["opis"]
    assert any(o.startswith("Składnik Pogoda: automatycznie → wyłączony") for o in wl["opis"])
    assert any("Regaty" in o and o.startswith("Nowa korekta: 2027-07-09 – 2027-07-11, 10%") for o in wl["opis"])
    assert "Cena minimalna (ap5): 450 → 480 zł" in wl["opis"]
    s = next(x for x in e if x["kto"] == "silnik")
    assert (s["od"], s["do"], s["noce"], s["przed"], s["po"]) == ("2027-06-04", "2027-06-05", 2, 600, 560)
    b = next(x for x in e if x["kto"] == "booking")   # 3 czerwca +5 zł to szum, poniżej progu
    assert (b["od"], b["do"], b["noce"]) == ("2027-06-01", "2027-06-02", 2) and b["opis"] == ["Cena na Booking.com zmieniona o +7%"]


def test_drugi_przebieg_tego_samego_dnia_nie_dubluje(tmp_path):
    p = tmp_path / "k.jsonl"
    D.zapisz(p, res({"2027-06-01": 600}), KLIENT, [], date(2026, 12, 6))
    z = [{"date": "2027-06-04", "now": 600, "new": 560, "why": []}]
    D.zapisz(p, res({"2027-06-01": 600}), KLIENT, z, date(2026, 12, 7))
    assert D.zapisz(p, res({"2027-06-01": 600}), KLIENT, z, date(2026, 12, 7)) == 0
    assert len(D.czytaj(p)) == 2


def test_markdown_najnowsze_na_gorze_z_polskimi_datami(tmp_path):
    p = tmp_path / "k.jsonl"
    D.zapisz(p, res({"2027-06-01": 600}), KLIENT, [], date(2026, 12, 6))
    D.zapisz(p, res({"2027-06-01": 600}), KLIENT, [{"date": "2027-06-04", "now": 600, "new": 560,
                                                     "why": ["Rynek tanieje −40 zł"]}], date(2026, 12, 7))
    md = D.md(p)
    i, j = md.index("7 grudnia 2026 r."), md.index("6 grudnia 2026 r.")
    assert i < j and "| Propozycja silnika | 4 czerwca | 600 → 560 zł | Rynek tanieje −40 zł |" in md
    z = [{"date": "2027-06-09", "now": 497, "new": 500, "last": 520, "why": []}]
    e, _ = D.wpisy(res({}), KLIENT, z, {"ustawienia": D.migawka_ustawien(KLIENT)}, date(2026, 12, 8))
    assert e[0]["opis"] == ["zaokrąglenie do pełnych 10 zł", "poprzednia propozycja: 520 zł"]
    assert "Brak wpisów." in D.md(tmp_path / "nie.jsonl")
