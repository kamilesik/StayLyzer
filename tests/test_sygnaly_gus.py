"""GUS BDL: wyszukanie jednostek i zmiennych, zapis wartości, r/r, sprawdzenie Trends wobec GUS."""
import tempfile
import unittest
from datetime import date, timedelta

from portier import warehouse
from portier.sygnaly import gus, miejsce, sprawdz, trends

MONTHS = gus.MONTHS


def nights_value(y, m):
    season = [0.3, 0.3, 0.4, 0.6, 1.0, 1.6, 3.0, 3.2, 1.4, 0.7, 0.4, 0.5][m - 1]
    growth = {2021: 0.8, 2022: 1.0, 2023: 1.05, 2024: 1.2, 2025: 1.1, 2026: 1.3}[y]
    return round(1_000_000 * season * growth)


def fake_get(url, params, headers=None):
    path = url.split("/api/v1")[1]
    if path == "/units/search":
        lvl = params["level"]
        if lvl == 3:   # wyszukiwanie po fragmencie zwraca też ZACHODNIOPOMORSKIE i KUJAWSKO-POMORSKIE
            res = [{"id": "Z", "name": "REGION ZACHODNIOPOMORSKIE"}, {"id": "U3", "name": "REGION POMORSKIE"},
                   {"id": "K", "name": "REGION KUJAWSKO-POMORSKIE"}]
            return {"results": res, "totalRecords": 3}
        name = {6: "Jastarnia", 5: "Powiat pucki"}.get(lvl)
        return {"results": [{"id": f"U{lvl}", "name": name, "level": lvl}] if name else [], "totalRecords": 1}
    if path == "/subjects":
        pid = params["parent-id"]
        if pid == "K18":
            return {"results": [{"id": "G1"}]}
        return {"results": [{"id": "P9", "name": "Turystyczne obiekty noclegowe wg rodzajów", "levels": [3, 5, 6]},
                            {"id": "P8", "name": "Placówki gastronomiczne", "levels": [3]}]}
    if path == "/variables":
        if params["subject-id"] == gus.MONTHLY_SUBJECT:
            vs = [{"id": 100 + i, "n1": "noclegi udzielone", "n2": m, "measureUnitName": "-"} for i, m in enumerate(MONTHS)]
            vs.append({"id": 999, "n1": "temperatura", "n2": "styczeń"})          # nie turystyka: pomijana
            return {"results": vs, "totalRecords": len(vs)}
        return {"results": [{"id": 500, "n1": "korzystający z noclegów", "measureUnitName": "osoba"},
                            {"id": 501, "n1": "udzielone noclegi ogółem", "n2": "styczeń-grudzień"},
                            {"id": 502, "n1": "miejsca noclegowe", "n2": "lipiec"}]}
    if path.startswith("/data/by-unit/"):
        ids = params["var-id"]
        out = []
        for vid in map(int, ids):
            if 100 <= vid < 112:
                vals = [{"year": y, "val": nights_value(y, vid - 99)} for y in range(2021, 2027)]
            else:
                vals = [{"year": y, "val": 99_000_000} for y in range(1995, 2026)]
            out.append({"id": vid, "values": vals})
        return {"results": out, "totalRecords": len(out)}
    raise AssertionError(path)


class Gus(unittest.TestCase):
    def setUp(self):
        self.town = miejsce.load("jastarnia")
        (_, _, self.rows, _), = gus.collect(self.town, None, date(2026, 12, 5), get=fake_get, pause=0)

    def test_monthly_region_and_annual_gmina(self):
        reg = [r for r in self.rows if r["scope"] == "region" and r["month_no"]]
        self.assertEqual(len(reg), 12 * 6)
        self.assertEqual({r["unit_id"] for r in reg}, {"U3"})
        self.assertEqual({r["scope"] for r in self.rows if r["var_id"] == "500"}, {"region", "powiat", "gmina"})
        self.assertFalse([r for r in self.rows if r["var_id"] == "999"])
        # dane roczne z miesiącem w nazwie nie są danymi miesięcznymi
        self.assertFalse([r for r in self.rows if r["var_id"] in ("501", "502") and r["month_no"]])
        self.assertEqual(gus.monthly_nights(self.rows)[(2024, 7)], nights_value(2024, 7))

    def test_signal_from_latest_months(self):
        with tempfile.TemporaryDirectory() as d:
            warehouse.write_origin("gus", "bdl", self.rows, d)
            today = date(2026, 12, 5)
            sig = gus.engine_signals(warehouse.connect(d), self.town, [today + timedelta(days=10)], today)
            s = sig[today + timedelta(days=10)][0]
            self.assertEqual(s[2], 0.03)        # 2026 / 2025 = +18% -> 0,25 x 18% -> limit 3%
            self.assertIn("grudzień 2026", s[3])


class Check(unittest.TestCase):
    def test_trends_leading_gus_by_one_month_is_found(self):
        town = miejsce.load("jastarnia")
        (_, _, grows, _), = gus.collect(town, None, date(2026, 12, 5), get=fake_get, pause=0)
        # Trends: ten sam wzrost r/r co GUS, ale miesiąc wcześniej, plus szum sezonowy
        trows = []
        d = date(2021, 1, 4)
        while d < date(2026, 12, 1):
            nxt = d + timedelta(days=31)
            y, m = nxt.year, nxt.month
            val = nights_value(y, m) / 50_000
            for term in ("Jastarnia", "Jastarnia noclegi"):
                trows.append({"origin": "x", "observed_at": None, "town": "jastarnia", "fetch_date": date(2026, 12, 1),
                              "request_id": "nocleg-1", "grp": "nocleg", "geo": "PL", "timeframe": trends.WEEKLY,
                              "period_start": d, "term": term, "anchor": "Jastarnia", "value": val, "partial": 0})
            d += timedelta(weeks=1)
        with tempfile.TemporaryDirectory() as dd:
            warehouse.write_origin("gus", "bdl", grows, dd)
            warehouse.write_origin("trends_raw", "x", trows, dd)
            best, lines = sprawdz.check(warehouse.connect(dd), town)
            self.assertIsNotNone(best, lines)
            self.assertEqual(best[0], 1)
            self.assertGreater(best[1], 0.9)


if __name__ == "__main__":
    unittest.main()
