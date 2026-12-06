"""Testy kroku 3 audytu: odświeżanie szczytu, okresy cennika wg wakacji, tempo rynku."""
from datetime import date, datetime

from tests.test_audyt import _con, _row


def test_focus_months_refreshed_more_often():
    from staylyzer.collector import interval_for
    cfg = {"zones": [{"max_days": 9999, "every": 7}], "focus": {"from": "2027-01-01", "months": [7, 8], "every": 3}}
    assert interval_for(cfg, date(2027, 7, 10), date(2026, 12, 20), set()) == 7
    assert interval_for(cfg, date(2027, 7, 10), date(2027, 1, 5), set()) == 3
    assert interval_for(cfg, date(2027, 5, 10), date(2027, 1, 5), set()) == 7


def test_price_list_splits_month_at_holidays():
    from portier.cennik import price_list

    def n(d, peak):
        return {"date": d, "dow": 0, "month": 6, "current_pln": 600, "closed": False, "sold": False, "min_stay": 7,
                "peak": peak, "signals": []}
    res = {"nights": [n("2027-06-24", False), n("2027-06-25", False), n("2027-06-26", True), n("2027-06-27", True)]}
    client = {"unit_types": [{"id": "a", "name": "A", "base_price_pln": 400}], "compset": {"own_unit_type": "a"}}
    rows = price_list(res, client, "zrownowazony", events=[])["rows"]
    assert [(r["from"], r["to"], r["min_stay"]) for r in rows] == [("2027-06-24", "2027-06-25", 3),
                                                                   ("2027-06-26", "2027-06-27", 7)]


def test_market_pace_counts_disappeared_offer(tmp_path):
    from portier.pricing import market_pace
    t1, t2 = datetime(2026, 12, 4), datetime(2026, 12, 11)
    rows = [_row("a", date(2027, 7, 10), 7, "ok", "Booking.com=100", t1),
            _row("a", date(2027, 7, 10), 7, "empty", "", t2),
            _row("a", date(2027, 7, 11), 7, "ok", "Booking.com=100", t1),
            _row("a", date(2027, 7, 11), 7, "ok", "Booking.com=100", t2)]
    got = market_pace(_con(tmp_path, rows), ["a"], "ref LIKE 'nowy-%'", daily=False)
    assert got[7] == {"znikniete": 1, "pary": 2}


def test_struktura_unique_id_does_not_overwrite(tmp_path):
    from staylyzer.struktura import unique_id
    assert unique_id("struktura-x", tmp_path) == "struktura-x"
    (tmp_path / "struktura-x.json").write_text("{}")
    (tmp_path / "struktura-x-2.json").write_text("{}")
    assert unique_id("struktura-x", tmp_path) == "struktura-x-3"
