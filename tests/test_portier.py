"""Testy etapu 0: import do wspólnego schematu. Uruchom: python -m unittest discover tests"""
import os
import tempfile
import unittest

from portier import warehouse
from portier.__main__ import main
from portier.ingest import sheet

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIX = os.path.join(HERE, "fixtures", "arkusz")


class SheetImport(unittest.TestCase):
    def setUp(self):
        self.tabs = sheet.load_tabs(FIX)
        self.rows = sheet.rate_rows(self.tabs, "test")

    def by(self, origin):
        return [r for r in self.rows if r["origin"] == origin]

    def test_offers_per_portal_merge_into_one_query(self):
        r = [x for x in self.by("sheet_ceny_dzienne") if x["status"] == "ok"]
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["price_eur"], 137.0)          # najlepsza z dwóch portali
        self.assertEqual(r[0]["n_offers"], 2)
        self.assertEqual(r[0]["nights"], 2)
        self.assertEqual(r[0]["adults"], 4)
        self.assertAlmostEqual(r[0]["fx_eur_pln"], 4.29)    # przecinek dziesiętny

    def test_no_offer_is_empty_not_booked(self):
        r = [x for x in self.by("sheet_ceny_dzienne") if x["status"] != "ok"]
        self.assertEqual([x["status"] for x in r], ["empty"])
        self.assertIsNone(r[0]["price_eur"])

    def test_example_rows_skipped(self):
        self.assertEqual(len(self.by("sheet_ceny_dzienne")), 2)

    def test_capacity_probe_keeps_rooms(self):
        r = self.by("sheet_wolne_pokoje")
        self.assertEqual([(x["rooms"], x["adults"], x["status"]) for x in r], [(1, 4, "ok"), (2, 8, "empty")])

    def test_los_uses_declared_nights(self):
        r = self.by("sheet_ceny_los")
        self.assertEqual((r[0]["nights"], r[0]["price_eur"], r[0]["ref"]), (7, 118.0, "LOS-A1"))

    def test_properties_and_weather(self):
        props = sheet.property_rows(self.tabs, "test")
        self.assertEqual([p["role"] for p in props], ["own", "competitor", "market"])   # duplikat pominięty
        self.assertEqual(props[0]["capacity_units"], 9)
        w = sheet.weather_rows(self.tabs, "test")
        self.assertEqual((w[0]["temp_max_c"], w[0]["precip_mm"]), (21.1, 0.0))


class XlsxImport(unittest.TestCase):
    def test_xlsx_same_as_csv(self):
        from openpyxl import Workbook
        tabs = sheet.load_tabs(FIX)
        wb = Workbook()
        wb.remove(wb.active)
        for name, rows in tabs.items():
            ws = wb.create_sheet(name)
            head = list(rows[0].keys())
            ws.append(head)
            for r in rows:
                ws.append([r[h] for h in head])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "arkusz.xlsx")
            wb.save(path)
            self.assertEqual(sheet.rate_rows(sheet.load_tabs(path), "t"), sheet.rate_rows(tabs, "t"))


class Warehouse(unittest.TestCase):
    def test_build_is_idempotent_and_queryable(self):
        with tempfile.TemporaryDirectory() as d:
            args = ["build", "--data", d, "--staylyzer", ROOT, "--sheet", FIX, "--client", "test"]
            main(args)
            con = warehouse.connect(d)
            n1 = con.execute("SELECT count(*) FROM rate_obs").fetchone()[0]
            main(args)                                        # drugi import tego samego
            con = warehouse.connect(d)
            n2 = con.execute("SELECT count(*) FROM rate_obs").fetchone()[0]
            self.assertEqual(n1, n2)
            got = con.execute("""SELECT price_eur FROM rate_obs WHERE origin='sheet_ceny_dzienne'
                                 AND status='ok'""").fetchall()
            self.assertEqual(got, [(137.0,)])
            self.assertEqual(con.execute("SELECT count(*) FROM weather").fetchone()[0], 1)

    def test_empty_folder_gives_empty_views(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(warehouse.connect(d).execute("SELECT count(*) FROM rate_obs").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()


def test_nightly_from_stays_recovers_flat_price():
    from datetime import date, timedelta
    from portier.pricing import nightly_from_stays
    nights = [date(2027, 5, 1) + timedelta(days=i) for i in range(20)]
    stays = {"L": 7, "p": {d: 100.0 for d in nights[:14]}}
    got = nightly_from_stays(stays, nights)
    assert got and all(abs(v - 100) < 1 for d, v in got.items() if v is not None)


def test_apply_profile_clamps_and_rounds():
    from portier.pricing import apply_profile
    n = {"current_pln": 500, "signals": [{"pct": 0.5}]}
    new, total, alert = apply_profile(n, "zrownowazony")
    assert total == 0.20 and new == 600 and alert
    new, total, alert = apply_profile({"current_pln": 500, "signals": [{"pct": 0.01}]}, "lagodny")
    assert new == 500 and not alert


def _night(d, cur, pct, dow=0, month=6):
    return {"date": d, "dow": dow, "month": month, "current_pln": cur, "closed": False, "sold": False,
            "min_stay": 7, "signals": [{"key": "rynek", "label": "Rynek", "pct": pct, "text": ""}]}


def test_price_list_scales_types_and_splits_weekend():
    from portier.cennik import price_list
    res = {"nights": [_night("2027-06-07", 500, 0.0, dow=0), _night("2027-06-11", 500, 0.1, dow=4)]}
    client = {"compset": {"own_unit_type": "b"},
              "unit_types": [{"id": "a", "name": "A", "base_price_pln": 400},
                             {"id": "b", "name": "B", "base_price_pln": 500}]}
    rows = price_list(res, client, "zrownowazony")["rows"]
    assert len(rows) == 1 and rows[0]["min_stay"] == 3
    a, b = rows[0]["types"]
    assert (b["weekday"], b["weekend"]) == (500, 550)
    assert (a["weekday"], a["weekend"]) == (400, 440)


def test_alerts_baseline_then_only_real_changes(tmp_path):
    import json
    from portier.cennik import alerts
    st = tmp_path / "stan.json"
    res = {"scanned": "2026-12-05", "nights": [_night("2027-06-07", 500, 0.1)]}
    ch, state = alerts(res, "zrownowazony", st)
    assert ch == [] and state["sent"]["2027-06-07"]["price"] == 550
    st.write_text(json.dumps(state))
    assert alerts(res, "zrownowazony", st)[0] == []          # ta sama propozycja: cisza
    res["nights"][0]["signals"][0]["pct"] = -0.1
    ch, _ = alerts(res, "zrownowazony", st)
    assert len(ch) == 1 and ch[0]["new"] == 450
