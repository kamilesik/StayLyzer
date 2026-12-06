"""Stały zestaw testów, krok 1: „stan na dzień” (as_of), źródła danych, powtarzalność i pliki wzorcowe.

Niezmienniki 7 i 9 z planu testów: odczyty zebrane po dniu X nie zmieniają wyniku liczonego na dzień X,
a te same dane dają zawsze ten sam wynik. Uruchom: python -m pytest tests"""
import json
from datetime import date, datetime, timedelta

from portier import warehouse
from portier.pricing import build, latest, market_pace
from portier.testy import wzorzec

from tests.test_audyt import A, B, C, H, OWN, _row, _season_rows

REFS = "ref LIKE 'nowy-%'"


def _con(tmp_path, rows, origin="monthscan"):
    warehouse.write_origin("rate_obs", origin, [dict(r, origin=origin) for r in rows], data=str(tmp_path))
    return warehouse.connect(str(tmp_path))


def test_as_of_hides_later_observations(tmp_path):
    ci = date(2027, 6, 1)
    rows = [_row(A, ci, 7, "ok", "Booking.com=100", datetime(2026, 12, 1, 6)),
            _row(A, ci, 7, "ok", "Booking.com=130", datetime(2026, 12, 3, 6))]
    con = _con(tmp_path, rows)
    assert latest(con, REFS, daily=False, as_of=date(2026, 12, 2))[0][6] == 100.0
    assert latest(con, REFS, daily=False, as_of=date(2026, 12, 3))[0][6] == 130.0   # dzień włącznie
    assert latest(con, REFS, daily=False)[0][6] == 130.0                             # bez as_of jak dotąd


def test_as_of_measures_age_from_that_day(tmp_path):
    """Wiek odczytu liczony od najnowszego odczytu znanego na dzień X, nie od końca całych danych."""
    ci = date(2027, 6, 1)
    rows = [_row(A, ci, 4, "ok", "Booking.com=120", datetime(2026, 11, 20)),
            _row(A, ci, 7, "ok", "Booking.com=110", datetime(2026, 11, 25)),
            _row(B, ci, 7, "ok", "Booking.com=90", datetime(2026, 12, 30))]
    con = _con(tmp_path, rows)
    got = {(r[0], r[2]) for r in latest(con, REFS, daily=False, as_of=date(2026, 11, 26))}
    assert got == {(A, 4), (A, 7)}                  # na 26.11 odczyt z 20.11 ma 6 dni: zostaje
    got = {(r[0], r[2]) for r in latest(con, REFS, daily=False)}
    assert got == {(B, 7)}                           # na koniec danych oba odczyty A są za stare


def test_origins_select_other_sources(tmp_path):
    ci = date(2026, 9, 5)
    _con(tmp_path, [_row(A, ci, 2, "ok", "Booking.com=80", datetime(2026, 9, 1))], origin="sheet_ceny_dzienne")
    con = _con(tmp_path, [_row(B, ci, 2, "ok", "Booking.com=90", datetime(2026, 9, 1))])
    assert {r[0] for r in latest(con, REFS, origins=["sheet_ceny_dzienne"])} == {A}
    assert {r[0] for r in latest(con, REFS, daily=False)} == {B}


def test_market_pace_same_moment_duplicates_are_deterministic(tmp_path):
    """Dwa odczyty z tej samej chwili (oferta i brak) to jeden odczyt z ofertą, a nie „zniknięcie”."""
    t1, t2 = datetime(2026, 12, 3), datetime(2026, 12, 4)
    rows = []
    for i in range(5):
        ci = date(2027, 6, 1) + timedelta(days=i)
        rows += [_row(A, ci, 7, "ok", "Booking.com=100", t1, ref="nowy-1"),
                 _row(A, ci, 7, "empty", "", t1, ref="nowy-2"),
                 _row(A, ci, 7, "ok", "Booking.com=100", t2)]
    con = _con(tmp_path, rows)
    res = [market_pace(con, [A], REFS, daily=False) for _ in range(5)]
    assert all(r == res[0] for r in res)
    assert res[0] == {6: {"znikniete": 0, "pary": 5}}


def _build(con, **kw):
    return build(con, OWN, [A, B, C], [H], (date(2027, 6, 1), date(2027, 6, 30)), 4.4, **kw)


def test_build_as_of_ignores_future_data(tmp_path):
    """Niezmiennik 7: dopisanie późniejszych odczytów nie zmienia wyniku liczonego na dzień X."""
    ts = datetime(2026, 12, 5)
    past = _season_rows(ts)
    later = [dict(r, observed_at=ts + timedelta(days=3), offers=r["offers"].replace("=", "=1"))
             for r in _season_rows(ts) if r["hotel_key"] in (A, B)]       # konkurenci A i B mocno drożeją
    only_past = _build(_con(tmp_path / "a", past), as_of=date(2026, 12, 5))
    with_future = _build(_con(tmp_path / "b", past + later), as_of=date(2026, 12, 5))
    assert json.dumps(only_past, sort_keys=True) == json.dumps(with_future, sort_keys=True)
    assert _build(_con(tmp_path / "c", past + later))["scanned"] == "2026-12-08"   # bez as_of widzi wszystko


def test_build_same_data_same_result(tmp_path):
    """Niezmiennik 9: ten sam zestaw danych daje zawsze identyczny wynik."""
    con = _con(tmp_path, _season_rows(datetime(2026, 12, 5)))
    runs = [json.dumps(_build(con, as_of=date(2026, 12, 5)), sort_keys=True) for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]


def test_build_events_and_peak_parameters(tmp_path):
    con = _con(tmp_path, _season_rows(datetime(2026, 12, 5)))
    ev = [("2027-06-10", "2027-06-11", 0.07, "Test")]
    res = _build(con, today=date(2026, 12, 5), events=ev, peak_range=(date(2027, 6, 20), date(2027, 6, 30)))
    by = {n["date"]: n for n in res["nights"]}
    assert any(s["label"] == "Test" for s in by["2027-06-10"]["signals"])
    assert not any(s["key"] == "wydarzenie" for s in by["2027-06-12"]["signals"])
    assert by["2027-06-21"]["peak"] and not by["2027-06-19"]["peak"]


def test_wzorzec_reports_changed_recommendations(tmp_path):
    con = _con(tmp_path, _season_rows(datetime(2026, 12, 5)))
    a = _build(con, today=date(2026, 12, 5))
    b = json.loads(json.dumps(a))
    assert not wzorzec.jest_roznica(wzorzec.porownaj(a, b))
    assert "Brak różnic" in wzorzec.raport_md(wzorzec.porownaj(a, b))
    n = b["nights"][5]
    n["signals"].append({"key": "rynek", "label": "Rynek drożeje", "pct": 0.1, "text": "test"})
    r = wzorzec.porownaj(a, b)
    assert [x["data"] for x in r["rekomendacje"]] == [n["date"]]
    assert r["sygnaly"][0]["dodane"] == ["rynek:Rynek drożeje"]
    md = wzorzec.raport_md(r)
    assert n["date"] in md and "+rynek:Rynek drożeje" in md


def test_wzorzec_cli_exit_codes(tmp_path):
    con = _con(tmp_path, _season_rows(datetime(2026, 12, 5)))
    a = _build(con, today=date(2026, 12, 5))
    p1, p2 = tmp_path / "w.json", tmp_path / "n.json"
    p1.write_text(json.dumps(a), encoding="utf-8")
    p2.write_text(json.dumps(a), encoding="utf-8")
    assert wzorzec.main(["porownaj", str(p1), str(p2)]) == 0
    a["nights"] = a["nights"][1:]
    p2.write_text(json.dumps(a), encoding="utf-8")
    assert wzorzec.main(["porownaj", str(p1), str(p2), "--md", str(tmp_path / "r.md")]) == 1
    assert "usunięte: 0 / 1" in (tmp_path / "r.md").read_text(encoding="utf-8")
    assert wzorzec.main(["porownaj", str(p1), str(tmp_path / "brak.json")]) == 2


def test_wzorzec_manifest_zapisz_i_sprawdz(tmp_path):
    """Pełna ścieżka bramki: zapis wzorca z manifestu, sprawdzenie bez zmian (0), zmiana danych (1)."""
    import yaml
    data = tmp_path / "dane"
    rows = _season_rows(datetime(2026, 12, 5))
    _con(data, rows)
    (data / "clients").mkdir()
    (data / "clients" / "k.yml").write_text(yaml.safe_dump({
        "season": {"from": "2027-06-01", "to": "2027-06-30"},
        "compset": {"own": OWN, "benchmark": [H]}}), encoding="utf-8")
    (data / "config.yml").write_text(yaml.safe_dump({"properties": [
        {"key": k, "name": k} for k in (OWN, A, B, C, H)]}), encoding="utf-8")
    man = data / "wzorce.yml"
    man.write_text(yaml.safe_dump({"wzorce": [{"nazwa": "k", "klient": "clients/k.yml", "config": "config.yml",
                                               "as_of": "2026-12-05", "fx": 4.4, "plik": "testy/k.json"}]}),
                   encoding="utf-8")
    assert wzorzec.sprawdz(man, data) == 1                       # brak pliku wzorca
    assert wzorzec.zapisz(man, data) == 0 and (data / "testy" / "k.json").exists()
    assert wzorzec.sprawdz(man, data, md=tmp_path / "r.md") == 0
    # nowy odczyt z tego samego dnia: konkurencja drożeje o 50% na 10 nocy -> różnica w rekomendacjach
    late = [dict(r, observed_at=datetime(2026, 12, 5, 12), offers=f"Booking.com={int(r['price_eur'] * 1.5)}",
                 price_eur=r["price_eur"] * 1.5)
            for r in rows if r["hotel_key"] in (A, B, C) and r["check_in"] < date(2027, 6, 11)]
    warehouse.write_origin("rate_obs", "monthscan", [dict(r, origin="monthscan") for r in rows + late],
                           data=str(data))
    assert wzorzec.sprawdz(man, data, md=tmp_path / "r.md") == 1
    assert "Noce ze zmianą rekomendowanej ceny" in (tmp_path / "r.md").read_text(encoding="utf-8")


def test_apply_profile_granice_wlasciciela():
    from portier.pricing import apply_profile, limits
    n = {"current_pln": 600, "signals": [{"pct": -0.10}]}
    assert apply_profile(n, "agresywny")[0] < 600
    new, total, alert = apply_profile(n, "agresywny", min_pln=600)
    assert new == 600 and not alert and total < 0
    up = {"current_pln": 880, "signals": [{"pct": 0.10}]}
    assert apply_profile(up, "agresywny", max_pln=900)[0] == 900
    # cena obecna poniżej minimum: propozycja wraca do minimum
    low = {"current_pln": 500, "signals": []}
    assert apply_profile(low, "zrownowazony", min_pln=600)[0] == 600
    client = {"compset": {"own_unit_type": "b"},
              "unit_types": [{"id": "a", "min_price_pln": 1}, {"id": "b", "min_price_pln": 450, "max_price_pln": 1200}]}
    assert limits(client) == (450, 1200)
    assert limits({}) == (None, None)


def test_closures_rozroznia_zamkniecie_od_rezerwacji():
    from datetime import date, timedelta
    from portier.pricing import closures
    d0, gone = date(2027, 7, 1), {}
    for k in range(20):   # 20 kolejnych dni znika w jednym odczycie: zamknięcie
        gone[("a", d0 + timedelta(days=k))] = date(2026, 12, 3)
    for k in range(20):   # 20 dni znika w różne dni: rezerwacje
        gone[("b", d0 + timedelta(days=k))] = date(2026, 12, 1) + timedelta(days=k % 5)
    for k in range(5):    # 5 dni naraz: za mało na zamknięcie
        gone[("c", d0 + timedelta(days=k))] = date(2026, 12, 3)
    z = closures(gone)
    assert {hk for hk, _ in z} == {"a"} and len(z) == 20
