"""Testy narzędzi stałego zestawu: kontrakt danych, test wsteczny (na zmyślonych danych arkusza),
uruchamianie folderu scenariuszy, dodawanie wzorca nowego klienta."""
from datetime import date, datetime, timedelta

import yaml

from portier import warehouse
from portier.testy import kontrakt, scenariusze, wstecz, wzorzec

from tests.test_audyt import _row


def test_kontrakt_wykrywa_bledy_i_ostrzezenia(tmp_path):
    ts = datetime(2026, 12, 5)
    ci = date(2027, 6, 1)
    rows = [_row("a", ci, 7, "ok", "Booking.com=100", ts),
            _row("a", ci, 7, "ok", "Booking.com=100", ts),                    # W1 duplikat
            _row("b", ci, 7, "ok", "Booking.com=5", ts),                      # K5 cena poza zakresem
            _row("c", ci, 7, "dziwny", "", ts),                               # K2 status
            _row("d", ci, 0, "empty", "", ts),                                # K3 noce
            _row("e", date(2026, 11, 1), 7, "ok", "Booking.com=100", ts),     # K6 przyjazd minął
            dict(_row("f", ci, 7, "ok", "", ts), offers="Booking.com: 100")]  # K4 format
    warehouse.write_origin("rate_obs", "monthscan", rows, data=str(tmp_path))
    r = kontrakt.sprawdz(warehouse.connect(str(tmp_path)))
    kody = {b["kod"] for b in r["bledy"]}
    assert {"K2", "K3", "K4", "K5", "K6"} <= kody and "K1" not in kody
    assert any(o["kod"] == "W1" for o in r["ostrzezenia"])
    assert "Błąd K5" in kontrakt.raport_md(r)
    assert kontrakt.main(["--data", str(tmp_path)]) == 1


def test_kontrakt_czyste_dane(tmp_path):
    rows = [_row("a", date(2027, 6, 1) + timedelta(days=i), 7, "ok", "Booking.com=100", datetime(2026, 12, 5))
            for i in range(5)]
    warehouse.write_origin("rate_obs", "monthscan", rows, data=str(tmp_path))
    assert kontrakt.main(["--data", str(tmp_path)]) == 0


def test_sprzedane_wymaga_trwalego_znikniecia():
    d = date(2026, 9, 1)
    ci = date(2026, 9, 10)
    seq = [(d, True, 100), (d + timedelta(days=2), False, None), (d + timedelta(days=4), True, 100)]
    assert wstecz.sprzedane(seq, d, ci) is False          # zniknęła i wróciła: nie sprzedane
    seq2 = [(d, True, 100), (d + timedelta(days=2), False, None), (d + timedelta(days=4), False, None)]
    assert wstecz.sprzedane(seq2, d, ci) is True
    assert wstecz.sprzedane(seq2, d + timedelta(days=3), ci) is None   # w dniu X nie było oferty
    assert wstecz.sprzedane([(d, True, 100)], d, ci) is None           # brak późniejszych odczytów


def _arkusz(tmp_path):
    """Zmyślone dane w formacie arkusza: 5 obiektów, 4 osoby, pobyty 2 noce, sonda 1–3 lokali, 20 dni odczytów."""
    rows, probe = [], []
    for day in range(20):
        obs = datetime(2026, 9, 1, 9) + timedelta(days=day)
        for i, hk in enumerate(["o1", "o2", "o3", "o4", "o5"]):
            for lead in range(0, 30):
                ci = obs.date() + timedelta(days=lead)
                sold = hk == "o2" and ci.day % 3 == 0 and day > 5
                st = "empty" if sold else "ok"
                rows.append(dict(_row(hk, ci, 2, st, "" if sold else f"Agoda.com=50|Booking.com={100 + 10 * i}", obs,
                                      adults=4), origin="sheet_ceny_dzienne"))
                for rm in (2, 3):
                    probe.append(dict(_row(hk, ci, 2, "empty" if sold or rm > 2 else "ok", "", obs, adults=4 * rm,
                                           rooms=rm), origin="sheet_wolne_pokoje", offers=None, price_eur=None))
    warehouse.write_origin("rate_obs", "sheet_ceny_dzienne", rows, data=str(tmp_path))
    warehouse.write_origin("rate_obs", "sheet_wolne_pokoje", probe, data=str(tmp_path))


def test_wstecz_na_zmyslonym_arkuszu(tmp_path):
    _arkusz(tmp_path / "src")
    _, con = wstecz.przygotuj(str(tmp_path / "src"), str(tmp_path / "w"))
    keys = ["o1", "o2", "o3", "o4", "o5"]
    recs = wstecz.uruchom(con, ["o2"], keys, date(2026, 9, 3), date(2026, 9, 10), krok=1)
    assert recs and all(r["own"] == "o2" for r in recs)
    m = wstecz.miary(recs, wstecz.prawda(con), keys)
    assert m["rekordow"] == len(recs) and 0 <= m["M6_pokrycie_min_3_obiekty"] <= 1
    assert "M3_rekomendacja_a_sprzedaz_wlasna" in m
    assert wstecz.bez_podgladania(str(tmp_path / "src"), con, "o2", keys, date(2026, 9, 8))
    md = wstecz.raport_md(dict(m, M7_bez_podgladania=True), {"od": "a", "do": "b", "krok": 1, "wlasciciele": 1})
    assert "M1 Podaż" in md and "Zgodne" in md


def test_uruchom_katalog_scenariuszy(tmp_path):
    src = sorted((__import__("pathlib").Path(__file__).parent / "scenariusze").glob("S0[12]-*.yml"))
    for p in src:
        (tmp_path / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
    assert scenariusze.uruchom_katalog(tmp_path, md=tmp_path / "r.md") == 0
    spec = yaml.safe_load((tmp_path / src[0].name).read_text(encoding="utf-8"))
    spec["oczekiwane"] = [{"sygnal": {"klucz": "rynek", "noce": ["2027-06-01", "2027-06-03"]}}]
    (tmp_path / src[0].name).write_text(yaml.safe_dump(spec, allow_unicode=True), encoding="utf-8")
    assert scenariusze.uruchom_katalog(tmp_path) == 1


def test_dodaj_wzorzec_nowego_klienta(tmp_path):
    from tests.test_audyt import A, B, C, H, OWN, _season_rows
    data = tmp_path / "dane"
    warehouse.write_origin("rate_obs", "monthscan", _season_rows(datetime(2026, 12, 5)), data=str(data))
    (data / "clients").mkdir()
    (data / "clients" / "k.yml").write_text(yaml.safe_dump({
        "season": {"from": "2027-06-01", "to": "2027-06-30"}, "compset": {"own": OWN, "benchmark": [H]}}),
        encoding="utf-8")
    cfg = tmp_path / "config.yml"
    cfg.write_text(yaml.safe_dump({"properties": [{"key": k, "name": k} for k in (OWN, A, B, C, H)]}),
                   encoding="utf-8")
    man = data / "testy" / "wzorce.yml"
    assert wzorzec.main(["dodaj", "--manifest", str(man), "--data", str(data), "--nazwa", "k-2026-12-05",
                         "--klient", "clients/k.yml", "--as-of", "2026-12-05", "--fx", "4.4",
                         "--config", str(cfg)]) == 0
    assert (data / "testy" / "wzorce" / "k-2026-12-05.json").exists()
    assert (data / "testy" / "wzorce" / "config-k-2026-12-05.yml").exists()
    assert wzorzec.sprawdz(man, data) == 0
