"""Kalendarz dni wolnych: parsowanie OpenHolidays, długie weekendy 2027, sygnał dla nocy."""
import json
import os
import unittest
from datetime import date, datetime, timedelta

from portier.sygnaly import kalendarz as k
from portier.sygnaly import miejsce

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "sygnaly")
NOW = datetime(2026, 12, 5)


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


def fake_get(url, params, headers=None):
    y = params["validFrom"][:4]
    c = params["countryIsoCode"]
    if y != "2027":
        return []
    if c == "PL" and url.endswith("PublicHolidays"):
        return load("openholidays_pl_public_2027.json")
    if c == "DE" and url.endswith("SchoolHolidays"):
        return load("openholidays_de_school_2027.json")
    return []


def nights(a, b):
    d, out = a, []
    while d <= b:
        out.append(d)
        d += timedelta(days=1)
    return out


class Calendar(unittest.TestCase):
    def setUp(self):
        self.town = miejsce.load("jastarnia")
        (_, _, self.rows, key), = k.collect(self.town, None, date(2027, 1, 10), get=fake_get)
        self.assertIsNone(key)
        self.lw = sorted(r["day"] for r in self.rows if r["kind"] == "long_weekend" and r["country"] == "PL")

    def test_long_weekends_2027(self):
        # majówka: sob 1, nd 2, pon 3 maja; Boże Ciało: czw 27 + piątek pomostowy + weekend
        self.assertIn(date(2027, 5, 1), self.lw)
        self.assertIn(date(2027, 5, 3), self.lw)
        self.assertEqual([d for d in self.lw if d.month == 5 and d.day > 20],
                         [date(2027, 5, 27), date(2027, 5, 28), date(2027, 5, 29), date(2027, 5, 30)])
        # 15 sierpnia 2027 to niedziela: sobota + niedziela to zwykły weekend
        self.assertFalse([d for d in self.lw if d.month == 8])
        # Nowy Rok 2027 (piątek) + weekend = 3 dni
        self.assertIn(date(2027, 1, 1), self.lw)

    def test_regional_school_holidays_weighted_by_population(self):
        de = {r["day"]: r for r in self.rows if r["country"] == "DE" and r["kind"] == "school"}
        be_bb = (3.76 + 2.57) / sum(k.POPULATION["DE"].values())
        self.assertAlmostEqual(de[date(2027, 7, 10)]["share"], round(be_bb, 4))
        self.assertGreater(de[date(2027, 8, 1)]["share"], de[date(2027, 7, 10)]["share"])   # + Bawaria
        self.assertEqual(de[date(2027, 8, 1)]["regions"], "BB,BE,BY")

    def test_manual_summer_holidays_fill_gap(self):
        pl = {r["day"] for r in self.rows if r["country"] == "PL" and r["kind"] == "school"}
        self.assertIn(date(2027, 6, 26), pl)
        self.assertNotIn(date(2027, 6, 25), pl)

    def test_signals_for_season_nights(self):
        sig = k.signals(self.town, self.rows, nights(date(2027, 4, 15), date(2027, 10, 15)))
        keys = lambda d: [(s[0], s[2]) for s in sig.get(d, [])]
        # majówka: noce 30.04-2.05, wyższa dopłata dla Święta Pracy
        for d in (date(2027, 4, 30), date(2027, 5, 1), date(2027, 5, 2)):
            self.assertIn(("dni_wolne", 0.15), keys(d))
        self.assertNotIn(date(2027, 5, 3), sig)
        # Boże Ciało: noce 26-29 maja
        self.assertEqual([d.day for d in sig if d.month == 5 and d.day > 20], [26, 27, 28, 29])
        # koniec roku szkolnego: noc 25 czerwca (dzień po niej wakacje), nie 24
        self.assertTrue(any(s[0] == "dni_wolne" for s in sig[date(2027, 6, 25)]))
        self.assertNotIn(date(2027, 6, 24), sig)
        # lipiec i sierpień: wszyscy mają wakacje, brak dopłaty względem miesiąca
        self.assertFalse([d for d in sig if d.month == 7 and any(s[0] == "dni_wolne" for s in sig[d])])
        # DE ma wagę 0: niemieckie wakacje nie dają sygnału
        self.assertFalse([s for v in sig.values() for s in v if "Sommerferien" in s[1]])
        # wydarzenie z pliku miejscowości
        self.assertIn(("wydarzenie", 0.08), keys(date(2027, 7, 30)))

    def test_events_list_for_price_list(self):
        sig = k.signals(self.town, self.rows, nights(date(2027, 4, 15), date(2027, 10, 15)))
        ev = k.events_list(self.town, sig)
        self.assertIn(("2027-05-26", "2027-05-29", 0.1, "Boże Ciało"), ev)
        self.assertIn(("2027-04-30", "2027-05-02", 0.15, "Majówka"), ev)
        self.assertIn(("2027-07-30", "2027-07-31", 0.08, "Salt Wave Festival"), ev)


if __name__ == "__main__":
    unittest.main()


class Engine(unittest.TestCase):
    def test_demand_replaces_events_list_in_engine(self):
        import tempfile
        from portier import warehouse
        from portier.sygnaly import popyt
        town = miejsce.load("jastarnia")
        (t, o, rows, _), = k.collect(town, None, date(2027, 1, 10), get=fake_get)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(popyt.demand(warehouse.connect(d), town, [date(2027, 5, 1)], date(2027, 1, 10)),
                             (None, None))          # brak kalendarza: silnik zostaje przy EVENTS_2027
            warehouse.write_origin(t, o, rows, d)
            con = warehouse.connect(d)
            dem, ev = popyt.demand(con, town, nights(date(2027, 4, 15), date(2027, 10, 15)), date(2027, 1, 10))
            self.assertEqual(dem["2027-05-01"][0][1], "Długi weekend: Majówka")
            off, _ = popyt.demand(con, town, nights(date(2027, 4, 15), date(2027, 10, 15)), date(2027, 1, 10),
                                  {"events": False})
            self.assertEqual(off, {})
