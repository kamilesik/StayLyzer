"""Analiza na żądanie (staylyzer.analiza) i indeks obiektów (staylyzer.indeks): bez internetu (tryb MOCK)."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(*args):
    env = dict(os.environ, STAYLYZER_MOCK="1")
    return subprocess.run([sys.executable, "-m", *args], cwd=ROOT, env=env, check=True,
                          capture_output=True, text=True)


def test_klucze_z_linkow():
    from staylyzer.analiza import keys_from_text
    t = ("https://www.tripadvisor.com/Hotel_Review-g815488-d15847702-Reviews-Mikroklimat.html, g815488-d617599\n"
         "g815488-d617599 https://pl.tripadvisor.com/Hotel_Review-g274812-d277626-Reviews-x.html")
    assert keys_from_text(t) == ["g815488-d15847702", "g815488-d617599", "g274812-d277626"]


def test_nazwa_miejscowosci_z_linkow():
    from staylyzer.indeks import town_name
    u = "https://www.tripadvisor.com/Hotel_Review-g1-d{}-Reviews-{}-{}_Lesser_Poland_Province_Southern_Poland.html"
    assert town_name([u.format(1, "Willa_Art", "Jastarnia"), u.format(2, "Dom-Zdrojowy", "Jastarnia")]) == "Jastarnia"
    assert town_name([u.format(1, "Hotel_Lipa", "Krynica_Zdroj"), u.format(2, "Pod-Debem", "Krynica_Zdroj"),
                      u.format(3, "Willa", "Krynica_Zdroj")]) == "Krynica-Zdrój"
    # dwuczłonowe województwo, ucięty koniec linku, link bez województwa
    v = "https://www.tripadvisor.com/Hotel_Review-g1-d{}-Reviews-{}.html"
    assert town_name([v.format(1, "A-Torun_Kuyavia_Pomerania_Province_Central_Poland"),
                      v.format(2, "B-Torun_Kuyavia_Pomerania_Prov")]) == "Toruń"
    assert town_name([v.format(1, "A-Mikolajki_Warmia_Masuria_Province_Northern_Poland"),
                      v.format(2, "B-Mikolajki_Southern_Poland")]) == "Mikołajki"
    assert town_name([v.format(1, "A-Polanica_Zdroj_Lower_Silesia_Province_Southern_Poland")]) == "Polanica-Zdrój"
    # koniec ucięty w nazwie regionu, nazwa miejscowości z członem województwa
    assert town_name([v.format(1, "A-Koszarawa_Silesia_Province_Sou")]) == "Koszarawa"
    assert town_name([v.format(1, "A-Pestkownica_Greater_Poland_Province_Central")]) == "Pestkownica"
    assert town_name([v.format(1, "A-Opole_Lubelskie_Lublin_Province_Eastern_Poland")]) == "Opole Lubelskie"


def test_analiza_od_poczatku_do_konca(tmp_path):
    d = str(tmp_path)
    run("staylyzer.analiza", "obiekty", "--wlasny", "g815488-d1", "--konkurenci", "g815488-d2 g815488-d3 g815488-d5",
        "--out", d, "--github-output", os.path.join(d, "gho"))
    ob = json.load(open(os.path.join(d, "obiekty.json"), encoding="utf-8"))
    assert ob["wlasny"]["key"] == "g815488-d1" and len(ob["konkurenci"]) == 3
    assert "klucze=" in open(os.path.join(d, "gho")).read()
    for k in ["d1", "d2", "d3", "d5"]:
        run("staylyzer.analiza", "skan", "--klucz", f"g815488-{k}", "--id", "t", "--od", "2027-06-01",
            "--do", "2027-07-31", "--out", os.path.join(d, "skany"))
    run("staylyzer.analiza", "raport", "--dir", d, "--id", "t", "--od", "2027-06-01", "--do", "2027-07-31")
    for f in ["raport.html", "wynik.json", "podsumowanie.json", "klient.yml"]:
        assert os.path.exists(os.path.join(d, f)), f
    assert not os.path.exists(os.path.join(d, "_tmp"))
    html = open(os.path.join(d, "raport.html"), encoding="utf-8").read()
    assert "Obiekt testowy 1" in html and "mikroKlimat" not in html.split("<script")[0]
    s = json.load(open(os.path.join(d, "podsumowanie.json"), encoding="utf-8"))
    assert len(s["aktywni"]) == 3
    assert [m["miesiac"] for m in s["miesiace"]] == ["2027-06", "2027-07"]
    assert all(m["nocy"] > 0 and m["cena"] for m in s["miesiace"])
    assert all(m.get("os2") or m.get("os4") for m in s["miesiace"])     # pozycja: 2 albo 4 osoby
    assert s["zdania"] and all(z.startswith(("W ", "We ")) for z in s["zdania"])


def test_krotki_okres_kazdy_dzien_i_szczegoly(tmp_path):
    from datetime import date
    from staylyzer.analiza import zestaw
    assert zestaw(date(2027, 7, 1), date(2027, 7, 31), "auto", [3, 7], [2, 4]) == (1, {2: [2, 3, 7], 4: [3, 7]})
    assert zestaw(date(2027, 6, 1), date(2027, 9, 30), "auto", [3, 7], [2, 4]) == (2, {2: [3, 7], 4: [3, 7]})
    d = str(tmp_path)
    run("staylyzer.analiza", "obiekty", "--wlasny", "g815488-d1", "--konkurenci", "g815488-d2 g815488-d3 g815488-d5",
        "--out", d, "--github-output", os.path.join(d, "gho"))
    for k in ["d1", "d2", "d3", "d5"]:
        run("staylyzer.analiza", "skan", "--klucz", f"g815488-{k}", "--id", "t", "--od", "2027-07-05",
            "--do", "2027-07-18", "--co", "auto", "--out", os.path.join(d, "skany"))
    sk = json.load(open(os.path.join(d, "skany", "g815488-d1.json"), encoding="utf-8"))
    assert len(sk["rows"]) == 14 * (5 + 3) and len({r[1] for r in sk["rows"]}) == 14
    run("staylyzer.analiza", "raport", "--dir", d, "--id", "t", "--od", "2027-07-05", "--do", "2027-07-18")
    s = json.load(open(os.path.join(d, "podsumowanie.json"), encoding="utf-8"))
    sz = s["szczegoly"]
    assert sz["dni"] == 14 and sz["noce"] == [2, 3, 7] and sz["osoby"] == [2, 4]
    assert [o["klucz"] for o in sz["obiekty"]][0] == "g815488-d1" and sz["obiekty"][0]["wlasny"]
    c = sz["obiekty"][0]["ceny"]
    assert len(c["2"]["2"]) == 14 and set(c["4"]) == {"3", "7"}
    assert any(v for v in c["2"]["3"]) and all(v is None or v >= 0 for v in c["2"]["3"])
    assert s["miesiace"] and s["zdania"]
    w = sz["obiekty"][0]["wolne"]
    assert len(w) == 14 and all(x in (None, 0, 1, 2, 4, 8) for x in w) and max(x or 0 for x in w) == 8
    # bez oferty na 1 apartament (pobyt sondy) liczba wolnych jest nieznana, nie zero
    baza = sz["obiekty"][0]["ceny"]["2"]["3"]
    assert all((x is None) == (not baza[i]) for i, x in enumerate(w))


def test_zdania_podsumowania():
    from staylyzer.analiza import summary
    ob = {"wlasny": {"name": "X"}, "konkurenci": [{"key": "a", "name": "A"}]}
    n = lambda d, c, sig: {"date": d, "current_pln": c, "current_src": "booking", "closed": False,
                           "signals": [{"pct": sig}]}
    res = {"active": ["a", "b", "c"], "nights": [n("2027-09-01", 500, 0.1), n("2027-09-02", 500, 0.004)]}
    poz = {"miesiace": [{"miesiac": 9, "noce": 3, "os2": {"pozycja": 0.21, "ty_pln": 500, "rynek_pln": 413,
                                                           "dni": 5, "obiekty": 3}}]}
    s = summary(res, ob, "2027-09-01", "2027-09-30", poz=poz)
    z = s["zdania"][0]
    assert z.startswith("We wrześniu przy pobycie trzynocnym dla 2 osób masz o 21% drożej")
    assert "Proponujemy podnieść cenę w 1 nocy." in z           # 0,4% to tylko zaokrąglenie, nie zmiana


def test_limit_zapytan(tmp_path):
    with pytest.raises(subprocess.CalledProcessError):
        run("staylyzer.analiza", "skan", "--klucz", "g1-d1", "--od", "2027-01-01", "--do", "2027-12-31",
            "--co", "1", "--noce", "1,2,3,7", "--osoby", "2,4", "--out", str(tmp_path))


def test_dodaj_do_monitoringu(tmp_path):
    import shutil
    import yaml
    from staylyzer.monitoring import add
    p = tmp_path / "config.yml"
    shutil.copy(os.path.join(ROOT, "config.yml"), p)
    before = yaml.safe_load(p.read_text(encoding="utf-8"))
    n0 = len(before["properties"])
    known = before["properties"][0]["key"]
    assert add(str(p), [known, "g1-d99"], {"g1-d99": 'Willa "Żółw"'}, "demo-x") == ["g1-d99"]
    after = yaml.safe_load(p.read_text(encoding="utf-8"))
    assert len(after["properties"]) == n0 + 1
    assert after["properties"][-1] == {"name": "Willa 'Żółw'", "key": "g1-d99", "role": "competitor", "grupa": "demo-x"}
    assert after["profiles"] == before["profiles"]            # reszta pliku bez zmian
    assert add(str(p), ["g1-d99"]) == []                       # drugi raz nic nie dodaje
    with pytest.raises(SystemExit):
        add(str(p), [f"g1-d{i}" for i in range(100, 130)])     # limit obiektów chroni budżet zapytań

def test_wylacz_monitoring(tmp_path):
    import shutil
    import yaml
    from staylyzer.monitoring import add, remove
    p = tmp_path / "config.yml"
    shutil.copy(os.path.join(ROOT, "config.yml"), p)
    before = yaml.safe_load(p.read_text(encoding="utf-8"))
    known = before["properties"][0]["key"]
    add(str(p), [known, "g1-d97", "g1-d98"], grupa="analiza-x")
    add(str(p), ["g1-d99"], grupa="analiza-y")
    assert sorted(remove(str(p), "analiza-x")) == ["g1-d97", "g1-d98"]
    after = yaml.safe_load(p.read_text(encoding="utf-8"))
    keys = [x["key"] for x in after["properties"]]
    assert known in keys and "g1-d99" in keys and "g1-d97" not in keys    # obiekty spoza grupy zostają
    assert len(keys) == len(before["properties"]) + 1
    assert remove(str(p), "analiza-x") == []


def test_proba_kto_sprzedaje(tmp_path):
    from datetime import date
    from staylyzer.analiza import terminy_proby
    assert terminy_proby(date(2027, 7, 1), date(2027, 7, 31)) == [date(2027, 7, 1), date(2027, 7, 11),
                                                                  date(2027, 7, 21), date(2027, 7, 31)]
    assert terminy_proby(date(2027, 5, 1), date(2027, 5, 2)) == [date(2027, 5, 1), date(2027, 5, 2)]
    out = str(tmp_path / "p.json")
    run("staylyzer.analiza", "proba", "--klucze", "g815488-d1 g815488-d2 g815488-d6", "--od", "2027-07-01",
        "--do", "2027-07-31", "--out", out)
    p = json.load(open(out, encoding="utf-8"))
    assert list(p["obiekty"]) == ["g815488-d1", "g815488-d2", "g815488-d6"]
    assert all(v["terminy"] == 4 for v in p["obiekty"].values())
    assert p["obiekty"]["g815488-d2"]["cena"] > 0


def test_wlacz_wylacz_monitoring(tmp_path):
    import shutil
    import yaml
    from staylyzer.collector import aktywne
    from staylyzer.monitoring import add, lista, set_active
    p = tmp_path / "config.yml"
    shutil.copy(os.path.join(ROOT, "config.yml"), p)
    cfg = yaml.safe_load(p.read_text(encoding="utf-8"))
    own = next(x["key"] for x in cfg["properties"] if x["role"] == "own")
    comp = next(x["key"] for x in cfg["properties"] if x["role"] == "competitor")
    n = len(aktywne(cfg))
    assert set_active(str(p), {own, comp}, False) == [comp]          # własnego obiektu nie wyłączamy
    cfg2 = yaml.safe_load(p.read_text(encoding="utf-8"))
    assert len(cfg2["properties"]) == len(cfg["properties"]) and len(aktywne(cfg2)) == n - 1
    assert next(o for o in lista(str(p))["obiekty"] if o["klucz"] == comp)["aktywny"] is False
    assert add(str(p), [comp]) == [comp]                              # dodanie wyłączonego = włączenie
    assert len(aktywne(yaml.safe_load(p.read_text(encoding="utf-8")))) == n
    assert set_active(str(p), {comp}, True) == []                     # już włączony: bez zmian


def test_tylko_moj_obiekt(tmp_path):
    d = str(tmp_path)
    run("staylyzer.analiza", "obiekty", "--wlasny", "g815488-d1", "--konkurenci", "", "--auto", "0",
        "--out", d, "--github-output", os.path.join(d, "gho"))
    ob = json.load(open(os.path.join(d, "obiekty.json"), encoding="utf-8"))
    assert ob["konkurenci"] == []
    run("staylyzer.analiza", "skan", "--klucz", "g815488-d1", "--id", "t", "--od", "2027-07-05", "--do", "2027-07-11",
        "--co", "auto", "--tryb", "sam", "--out", os.path.join(d, "skany"))
    sk = json.load(open(os.path.join(d, "skany", "g815488-d1.json"), encoding="utf-8"))
    assert len(sk["rows"]) == 7 * (8 + 3)
    run("staylyzer.analiza", "raport", "--dir", d, "--id", "t", "--od", "2027-07-05", "--do", "2027-07-11")
    s = json.load(open(os.path.join(d, "podsumowanie.json"), encoding="utf-8"))
    assert s["tryb"] == "sam" and s["konkurenci"] == 0 and s["zdania"]
    assert s["szczegoly"]["noce"] == [1, 2, 3, 5, 7, 14] and "wolne" in s["szczegoly"]["obiekty"][0]
    assert not os.path.exists(os.path.join(d, "raport.html"))
    assert s["czas"]


def test_swieze_dane_i_indeks(tmp_path):
    """Druga analiza tego samego obiektu bierze świeże wyniki z pierwszej (bez zapytań), a stare pomija.
    Indeks analiz zapisuje obiekt, okres, tryb i czas danych."""
    an = tmp_path / "analizy"
    a1 = an / "a1"
    run("staylyzer.analiza", "obiekty", "--wlasny", "g815488-d1", "--konkurenci", "", "--auto", "0",
        "--out", str(a1), "--github-output", str(tmp_path / "gho"))
    run("staylyzer.analiza", "skan", "--klucz", "g815488-d1", "--id", "a1", "--od", "2027-07-05", "--do",
        "2027-07-11", "--co", "auto", "--tryb", "sam", "--out", str(a1 / "skany"))
    run("staylyzer.analiza", "raport", "--dir", str(a1), "--id", "a1", "--od", "2027-07-05", "--do", "2027-07-11")
    first = json.load(open(a1 / "skany" / "g815488-d1.json", encoding="utf-8"))
    assert first["z_pamieci"] == 0
    # druga analiza, dłuższy okres: 7 dni z pamięci, reszta pytana
    out = tmp_path / "s2"
    p = run("staylyzer.analiza", "skan", "--klucz", "g815488-d1", "--id", "a2", "--od", "2027-07-05", "--do",
            "2027-07-14", "--co", "auto", "--tryb", "sam", "--pamiec", str(an), "--swieze", "24", "--out", str(out))
    sk = json.load(open(out / "g815488-d1.json", encoding="utf-8"))
    assert sk["z_pamieci"] == 7 * 11 and "z danych z ostatnich 24 h" in p.stderr + p.stdout
    stare = {tuple(r[1:4]) + (r[8],): r for r in first["rows"]}
    for r in sk["rows"]:
        if r[1] <= "2027-07-11":
            assert r == stare[tuple(r[1:4]) + (r[8],)]
    # dane sprzed 2 dni: nieświeże
    first["czas"] = "2000-01-01T00:00:00Z"
    json.dump(first, open(a1 / "skany" / "g815488-d1.json", "w", encoding="utf-8"))
    run("staylyzer.analiza", "skan", "--klucz", "g815488-d1", "--od", "2027-07-05", "--do", "2027-07-11", "--co",
        "auto", "--tryb", "sam", "--pamiec", str(an), "--swieze", "24", "--out", str(out))
    assert json.load(open(out / "g815488-d1.json", encoding="utf-8"))["z_pamieci"] == 0
    run("staylyzer.analiza", "indeks", "--dir", str(an))
    ix = json.load(open(an / "indeks.json", encoding="utf-8"))
    assert ix[0]["id"] == "a1" and ix[0]["obiekt"] == "g815488-d1" and ix[0]["tryb"] == "sam"
    assert ix[0]["od"] == "2027-07-05" and ix[0]["konkurenci"] == [] and ix[0]["czas"].endswith("Z")


def test_skan_w_czesciach_daje_to_samo(tmp_path):
    """Skan jednego obiektu w 3 równoległych częściach po scaleniu ma te same wiersze co skan w całości."""
    cal, cz = tmp_path / "cal", tmp_path / "cz"
    wsp = ["--klucz", "g815488-d1", "--od", "2027-07-05", "--do", "2027-07-11", "--co", "auto", "--tryb", "sam"]
    run("staylyzer.analiza", "skan", *wsp, "--out", str(cal))
    for i in (1, 2, 3):
        run("staylyzer.analiza", "skan", *wsp, "--czesc", f"{i}/3", "--out", str(cz))
    assert len(list(cz.glob("*__*.json"))) == 3
    from staylyzer.analiza import scal_czesci
    scal_czesci(str(cz))
    a = json.load(open(cal / "g815488-d1.json", encoding="utf-8"))["rows"]
    b = json.load(open(cz / "g815488-d1.json", encoding="utf-8"))["rows"]
    klucz = lambda r: (r[1], r[2], r[3], r[8])
    assert sorted(map(klucz, a)) == sorted(map(klucz, b)) and not list(cz.glob("*__*.json"))
