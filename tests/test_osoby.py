"""Cena według liczby gości: dopłata za 3. i 4. osobę z testu struktury cen konkurencji."""
from portier import osoby


def prof(w, n=8, max_osob=4):
    return {"osoby": {"noce": 7, "wzgledem_2": {str(g): v for g, v in w.items()},
                      "n": {str(g): (n if v else 0) for g, v in w.items()}}, "max_osob": max_osob}


S = {
    "own": prof({1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0}),
    "a": prof({2: 1.0, 3: 1.0, 4: 1.0}),
    "b": prof({2: 1.0, 3: 1.162, 4: 1.162}),
    "c": prof({2: 1.0, 3: 1.226, 4: 1.226}),
    "duzy_lokal": prof({2: 1.0, 3: 1.13, 4: 1.88}),
    "hotel": prof({2: 1.0, 3: 1.59, 4: 2.49}),
    "malo_dni": prof({2: 1.0, 3: 1.5, 4: 1.5}, n=2),
}


def test_dopłata_z_mediany_apartamentow_bez_hoteli_i_innych_lokali():
    z = osoby.zalecenie(S, "own", pomin=["hotel"], ceny_miesiecy={6: 672, 9: 503})
    w = {x["osoby"]: x for x in z["wiersze"]}
    assert w[4]["rynek"] == 1.162 and w[4]["n"] == 3          # a, b, c (bez hotelu, dużego lokalu, małej próby)
    assert [p["obiekt"] for p in z["pominiete"]] == ["duzy_lokal"] and "×1,88" in z["pominiete"][0]["powod"]
    assert z["zmiana"] and "Za 4 osoby bierzesz tyle samo co za 2" in z["tekst"] and "16%" in z["tekst"]
    assert z["ceny"][0] == {"miesiac": 6, "2": 670, "3": 780, "4": 780}
    assert z["max_gosci"] == 4


def test_za_malo_obiektow_to_brak_propozycji():
    z = osoby.zalecenie({"own": S["own"], "a": S["a"], "b": S["b"]}, "own")
    assert all(x["rynek"] is None for x in z["wiersze"]) and not z["zmiana"]
    assert z["tekst"].startswith("Za mało danych")


def test_wlasna_doplata_zgodna_z_rynkiem_bez_zmian():
    s = {**S, "own": prof({2: 1.0, 3: 1.16, 4: 1.16})}
    z = osoby.zalecenie(s, "own", pomin=["hotel"])
    assert not z["zmiana"] and z["tekst"].startswith("Twoja dopłata")


def test_brak_wlasnego_obiektu_w_strukturze():
    assert osoby.zalecenie(S, "inny") is None and osoby.zalecenie({}, "own") is None


def test_ceny_2_osob_tylko_noce_w_sprzedazy():
    res = {"nights": [{"month": 6, "current_pln": 600, "current_src": "booking", "closed": False},
                      {"month": 6, "current_pln": 700, "current_src": "booking", "closed": False},
                      {"month": 6, "current_pln": 999, "current_src": "brak_oferty", "closed": False},
                      {"month": 10, "current_pln": 400, "current_src": "otwarcie", "closed": True}]}
    assert osoby.ceny_2_osob(res) == {6: 650}
