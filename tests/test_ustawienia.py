"""Składniki ceny: trzy stany (auto / zasada / wyłączony) i trzy poziomy (etap A planu cen dynamicznych)."""
import random

import pytest

from portier import ustawienia as U
from portier.pricing import PROFILES, apply_profile


def stara_formula(n, profil, rounding=10, min_pln=None, max_pln=None):
    """apply_profile sprzed składników (do 2026-12-06): wzorzec zgodności wstecz."""
    pr = {"lagodny": (0.5, 0.10, 0.10, 50), "zrownowazony": (1.0, 0.20, 0.08, 40),
          "agresywny": (1.5, 0.30, 0.05, 30)}[profil]
    total = sum(s["pct"] for s in n["signals"]) * pr[0]
    total = max(-pr[1], min(pr[1], total))
    new = round(n["current_pln"] * (1 + total) / rounding) * rounding
    if min_pln:
        new = max(new, int(min_pln))
    if max_pln:
        new = min(new, int(max_pln))
    diff = new - n["current_pln"]
    return new, total, abs(diff) >= pr[3] and abs(diff) / n["current_pln"] >= pr[2]


KLUCZE = ["rynek", "podaz", "benchmark", "tempo", "wydarzenie", "dni_wolne", "pogoda", "weekend", "trends", "gus"]


def noc(rng):
    return {"current_pln": rng.randrange(300, 1200), "month": rng.randrange(5, 10), "dow": rng.randrange(7),
            "signals": [{"key": rng.choice(KLUCZE), "label": "x", "pct": round(rng.uniform(-0.12, 0.12), 4)}
                        for _ in range(rng.randrange(0, 5))]}


def test_domyslne_ustawienia_daja_ten_sam_wynik_co_dawniej():
    rng = random.Random(7)
    ust = U.z_klienta({})
    assert ust["domyslne"] and ust["poziom"] == "zalecany"
    for _ in range(3000):
        n = noc(rng)
        lo, hi = rng.choice([(None, None), (400, None), (None, 900), (450, 1000)])
        for stary, nowy in (("lagodny", "ostrozny"), ("zrownowazony", "zalecany"), ("agresywny", "odwazny")):
            exp = stara_formula(n, stary, min_pln=lo, max_pln=hi)
            assert apply_profile(n, stary, min_pln=lo, max_pln=hi) == exp
            assert apply_profile(n, nowy, min_pln=lo, max_pln=hi, ustawienia=ust) == exp


def test_stare_nazwy_poziomow_dzialaja_a_lista_ma_tylko_nowe():
    assert list(PROFILES) == ["ostrozny", "zalecany", "odwazny"]
    assert PROFILES["agresywny"] is PROFILES["odwazny"]
    assert "zrownowazony" in PROFILES and "xyz" not in PROFILES
    assert PROFILES["odwazny"]["label"] == "Odważny"
    assert U.z_klienta({"pricing": {"profile": "lagodny"}})["poziom"] == "ostrozny"
    with pytest.raises(U.BladUstawien):
        U.poziom("turbo")


def n_z(*sig, cur=500, month=6, dow=4):
    return {"current_pln": cur, "month": month, "dow": dow,
            "signals": [{"key": k, "label": k, "pct": p} for k, p in sig]}


def test_wylaczony_skladnik_nie_wplywa_na_cene():
    ust = U.z_klienta({"pricing": {"skladniki": {"pogoda": {"stan": "wylaczony"}}}})
    w = U.wycena(n_z(("pogoda", 0.06), ("rynek", 0.04)), ust)
    assert w["cena"] == 520 and abs(w["suma"] - 0.04) < 1e-9
    assert [x.get("pominiety") for x in w["wklad"]] == ["wylaczony", None]
    assert not ust["domyslne"]


def test_poziom_skladnika_nadpisuje_poziom_ogolny():
    ust = U.z_klienta({"pricing": {"profile": "zalecany", "skladniki": {"rynek": {"poziom": "odwazny"}}}})
    w = U.wycena(n_z(("rynek", 0.04), ("podaz", 0.02)), ust)
    assert abs(w["suma"] - (0.06 + 0.02)) < 1e-9
    # przełącznik poziomu w raporcie zmienia tylko składniki bez własnego poziomu
    w2 = U.wycena(n_z(("rynek", 0.04), ("podaz", 0.02)), ust, "ostrozny")
    assert abs(w2["suma"] - (0.06 + 0.01)) < 1e-9


def test_zasada_dnia_tygodnia_zastepuje_weekend_z_danych_i_nie_jest_obcinana():
    ust = U.z_klienta({"pricing": {"skladniki": {"dzien_tygodnia": {"stan": "zasada", "wartosci": {"pt": 8, "sobota": 12}}}}})
    w = U.wycena(n_z(("weekend", 0.05), ("rynek", 0.10), cur=500, dow=4), ust)
    assert abs(w["suma"] - (0.10 + 0.08)) < 1e-9 and w["cena"] == 590
    w = U.wycena(n_z(("rynek", 0.10), cur=500, dow=5), ust)
    assert abs(w["suma"] - 0.22) < 1e-9          # zasada 12% ponad limit zmiany 20% części automatycznej
    w = U.wycena(n_z(("rynek", 0.10), cur=500, dow=0), ust)
    assert abs(w["suma"] - 0.10) < 1e-9


def test_zasada_sezonu_po_nazwach_i_numerach_miesiecy():
    ust = U.z_klienta({"pricing": {"skladniki": {"sezon": {"stan": "zasada",
                                                            "wartosci": {"czerwiec": -5, "wrz": -8, 7: 4}}}}})
    v = ust["skladniki"]["sezon"]["wartosci"]
    assert v == {6: -0.05, 9: -0.08, 7: 0.04}
    assert U.wycena(n_z(month=9), ust)["cena"] == 460


def test_granice_obcinaja_tez_zasady():
    ust = U.z_klienta({"pricing": {"skladniki": {"sezon": {"stan": "zasada", "wartosci": {"cze": 40}}}}})
    w = U.wycena(n_z(month=6), ust, max_pln=650)
    assert w["cena"] == 650 and w["granica"] == "max"


def test_stare_przelaczniki_sygnalow_wylaczaja_skladniki():
    ust = U.z_klienta({"pricing": {"signals": {"weather": False, "market_price": True, "gap_filler": False}}})
    assert ust["skladniki"]["pogoda"]["stan"] == "wylaczony"
    assert ust["skladniki"]["rynek"]["stan"] == "auto"
    assert ust["skladniki"]["luki"]["stan"] == "wylaczony"


@pytest.mark.parametrize("cfg", [
    {"nowy": {"stan": "auto"}},
    {"rynek": {"stan": "zasada", "wartosci": {"pt": 5}}},
    {"rynek": {"stan": "czasem"}},
    {"luki": {"stan": "auto"}},
    {"sezon": {"stan": "zasada"}},
    {"sezon": {"stan": "zasada", "wartosci": {"grudzien2": 5}}},
    {"dzien_tygodnia": {"stan": "zasada", "wartosci": {"pt": 300}}},
    {"pogoda": {"poziom": "maksymalny"}},
])
def test_bledne_ustawienia_maja_czytelny_blad(cfg):
    with pytest.raises(U.BladUstawien):
        U.z_klienta({"pricing": {"skladniki": cfg}})


def test_opis_liczy_skladniki_automatyczne():
    ust = U.z_klienta({"pricing": {"skladniki": {"pogoda": {"stan": "wylaczony"}}}})
    o = U.opis(ust)
    assert o["wszystkie"] == 9 and o["auto"] == 8
    assert {x["id"] for x in o["lista"] if not x["gotowy"]} == {"wyprzedzenie", "luki", "min_pobyt"}


def test_kazdy_sygnal_silnika_ma_skladnik():
    assert set(KLUCZE) <= set(U.SYGNAL_DO_SKLADNIKA)


def test_raport_ma_gotowa_wycene_kazdego_poziomu():
    from portier.report import wyceny
    res = {"nights": [n_z(("rynek", 0.04), ("pogoda", 0.06))], "limits": {"min_pln": None, "max_pln": None}}
    ust = U.z_klienta({"pricing": {"skladniki": {"pogoda": {"stan": "wylaczony"}}}})
    out = wyceny(res, ust)[0]["w"]
    assert set(out) == {"ostrozny", "zalecany", "odwazny"}
    assert out["zalecany"]["nw"] == 520 and out["odwazny"]["nw"] == 530


def test_rozbicie_sumuje_sie_do_propozycji_co_do_zlotowki():
    rng = random.Random(11)
    for _ in range(2000):
        n = noc(rng)
        lo, hi = rng.choice([(None, None), (450, None), (None, 800)])
        for p in PROFILES:
            w = U.wycena(n, None, p, min_pln=lo, max_pln=hi)
            kr = w["rozbicie"]
            assert kr[0]["krok"] == "obecna" and kr[-1]["krok"] == "propozycja"
            assert kr[-1]["zl"] == w["cena"]
            assert sum(k["zl"] for k in kr[:-1]) == w["cena"]


def test_rozbicie_pokazuje_limit_granice_i_zasady():
    ust = U.z_klienta({"pricing": {"skladniki": {"sezon": {"stan": "zasada", "wartosci": {"cze": -5}}}}})
    n = n_z(("podaz", -0.2), ("rynek", -0.05), cur=672, month=6)
    w = U.wycena(n, ust, min_pln=500)
    kroki = [k["krok"] for k in w["rozbicie"]]
    assert "limit" in kroki
    zasada = [k for k in w["rozbicie"] if k.get("zasada")]
    assert zasada and zasada[0]["zl"] == round(672 * -0.05)
    lim = next(k for k in w["rozbicie"] if k["krok"] == "limit")
    assert "−25,0%" in lim["opis"] and "−20,0%" in lim["opis"]
    w = U.wycena(n_z(("rynek", -0.10), cur=500), None, min_pln=480)
    assert any(k["krok"] == "granica" and k["zl"] > 0 for k in w["rozbicie"])
    assert U.rozbicie_tekst(w) == ["rynek −50 zł", "Cena minimalna +30 zł"]


def test_powiadomienie_podaje_kwoty_skladnikow(tmp_path):
    from portier.cennik import alerts, digest_md
    res = {"fx": 4.4, "scanned": "2026-12-05",
           "nights": [{**n_z(("rynek", -0.08), cur=700), "date": "2027-06-10", "closed": False}]}
    st = tmp_path / "s.json"
    st.write_text('{"sent": {"2027-06-01": {"price": 1, "eur": 1}}}', encoding="utf-8")
    ch, _ = alerts(res, "zalecany", st)
    assert ch and ch[0]["why"] == ["rynek −56 zł"]
    assert "skąd zmiana: rynek −56 zł" in digest_md(ch, "2026-12-05")


def nd(d, *sig, cur=500):
    return {**n_z(*sig, cur=cur), "date": d}


def kl(*kor):
    return {"pricing": {"korekty": list(kor)}}


def test_korekta_procentowa_plywa_z_rynkiem_i_szanuje_granice():
    from datetime import date
    ust = U.z_klienta(kl({"od": "2027-07-09", "do": "2027-07-11", "rodzaj": "procent", "wartosc": 10,
                          "powod": "Regaty"}), date(2026, 12, 6))
    assert not ust["domyslne"] and len(ust["korekty"]) == 3
    w = U.wycena(nd("2027-07-10", ("rynek", 0.04)), ust)
    assert w["silnik"] == 520 and w["cena"] == 570          # 500 × 1,04 × 1,10 = 572 → 570
    assert sum(k["zl"] for k in w["rozbicie"][:-1]) == 570
    assert any(k["krok"] == "korekta" and "Regaty" in k["label"] and "+10%" in k["label"] for k in w["rozbicie"])
    assert U.wycena(nd("2027-07-10", ("rynek", 0.04)), ust, max_pln=550)["cena"] == 550
    assert U.wycena(nd("2027-07-12", ("rynek", 0.04)), ust)["cena"] == 520   # poza zakresem korekty


def test_stala_cena_i_zamrozenie_wygrywaja_z_silnikiem_i_granicami():
    ust = U.z_klienta(kl({"od": "2027-08-14", "do": "2027-08-15", "rodzaj": "stala", "wartosc": 990},
                         {"od": "2027-06-01", "rodzaj": "zamrozenie", "powod": "Grupa"}))
    w = U.wycena(nd("2027-08-14", ("rynek", -0.1)), ust, max_pln=900)
    assert w["cena"] == 990 and w["granica"] is None and w["alert"]
    assert [k["krok"] for k in w["rozbicie"]] == ["obecna", "korekta", "propozycja"]
    assert w["rozbicie"][1]["opis"] == "silnik proponowałby 450 zł"
    w = U.wycena(nd("2027-06-01", ("rynek", 0.1)), ust)
    assert w["cena"] == 500 and not w["alert"]
    assert U.rozbicie_tekst(w) == []


def test_pozniejsza_korekta_wygrywa_a_wygasla_znika():
    from datetime import date
    raw = kl({"od": "2027-07-01", "do": "2027-07-31", "rodzaj": "procent", "wartosc": 5},
             {"od": "2027-07-10", "rodzaj": "stala", "wartosc": 700},
             {"od": "2027-08-01", "do": "2027-08-02", "rodzaj": "procent", "wartosc": -10, "wygasa": "2027-01-15"})
    ust = U.z_klienta(raw, date(2027, 2, 1))
    assert ust["korekty"]["2027-07-10"]["rodzaj"] == "stala"
    assert ust["korekty"]["2027-07-11"]["rodzaj"] == "procent"
    assert "2027-08-01" not in ust["korekty"]
    assert "2027-08-01" in U.z_klienta(raw, date(2027, 1, 10))["korekty"]
    o = U.opis(ust)
    assert sorted((k["rodzaj"], k["noce"]) for k in o["korekty"]) == [("procent", 30), ("stala", 1)]


@pytest.mark.parametrize("k", [
    {"od": "2027-07-01", "rodzaj": "rabat", "wartosc": 5},
    {"od": "2027-07-05", "do": "2027-07-01", "rodzaj": "procent", "wartosc": 5},
    {"od": "07/01/2027", "rodzaj": "procent", "wartosc": 5},
    {"od": "2027-07-01", "rodzaj": "procent", "wartosc": 0},
    {"od": "2027-07-01", "rodzaj": "stala"},
    "2027-07-01",
])
def test_bledne_korekty_maja_czytelny_blad(k):
    with pytest.raises(U.BladUstawien):
        U.z_klienta(kl(k))
