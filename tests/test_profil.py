"""Testy profilu konkurencji (portier.profil) i wag w silniku cen. Uruchom: python -m unittest discover tests"""
import json
import statistics
import tempfile
import unittest
from pathlib import Path

from portier.pricing import wmedian
from portier.profil import katalog
from portier.profil.ocena import Mapa, profil, typ_obiektu

AKWENY = [{"id": "morze", "punkt": [54.75, 18.70]}, {"id": "zatoka", "punkt": [54.65, 18.70]}]
# dwa brzegi półwyspu: północny (woda na północy) i południowy (woda na południu);
# w OSM ląd jest po lewej stronie kierunku linii
OSM = {"elements": [
    {"id": 1, "tags": {"natural": "coastline"}, "geometry": [{"lat": 54.705, "lon": 18.80}, {"lat": 54.705, "lon": 18.60}]},
    {"id": 2, "tags": {"natural": "coastline"}, "geometry": [{"lat": 54.695, "lon": 18.60}, {"lat": 54.695, "lon": 18.80}]},
    {"id": 3, "tags": {"railway": "rail"}, "geometry": [{"lat": 54.700, "lon": 18.60}, {"lat": 54.700, "lon": 18.80}]},
]}


def obj(key, name, typ, lat, lon, n=0, r=0):
    return {"key": key, "name": name, "accommodation_type": typ, "geo": {"latitude": lat, "longitude": lon},
            "review_summary": {"rating": r, "count": n}}


class Pomocnicze(unittest.TestCase):
    def test_wmedian_equal_weights_is_median(self):
        for v in ([3, 1, 2], [4, 1, 3, 2], [5]):
            self.assertEqual(wmedian([(x, 1.0) for x in v]), statistics.median(v))

    def test_wmedian_weights_and_zero(self):
        self.assertEqual(wmedian([(100, 1.0), (200, 0.5), (300, 0.5), (999, 0.0)]), 150)
        self.assertIsNone(wmedian([(1, 0.0)]))

    def test_type_from_name_before_tripadvisor(self):
        kat = katalog()
        self.assertEqual(typ_obiektu("Wydma & Las Apartamenty", "Specialty B&B", kat)[0], "apartamenty")
        self.assertEqual(typ_obiektu("Surf Przyczepy", "Limited Service Property", kat)[0], "kemping")
        self.assertEqual(typ_obiektu("Hotel X", "Hotel", kat)[0], "hotel")

    def test_coast_side_assignment(self):
        m = Mapa(OSM, AKWENY, 54.70)
        near_sea = m.odl(54.704, 18.70, m.brzeg["morze"])
        self.assertTrue(100 < near_sea < 120, near_sea)
        self.assertTrue(980 < m.odl(54.704, 18.70, m.brzeg["zatoka"]) < 1010)
        self.assertTrue(400 < m.odl(54.704, 18.70, m.linie["tory"]) < 470)


class Profil(unittest.TestCase):
    def run_profil(self, compset_extra=None):
        d = Path(tempfile.mkdtemp())
        xo = {"list": [obj("own", "Mój Apartament", "Limited Service Property", 54.704, 18.700),
                       obj("a1", "Apartamenty Obok", "Condominium", 54.7042, 18.702),
                       obj("a2", "Apartamenty Zatoka", "Condominium", 54.696, 18.704),
                       obj("h1", "Hotel Duży", "Hotel", 54.703, 18.699, 300, 4.3),
                       obj("k1", "Kemping Plaża", "Cabin/Campground", 54.7041, 18.701),
                       obj("far", "Apartamenty Daleko", "Condominium", 54.704, 18.75)]}
        (d / "xotelo.json").write_text(json.dumps(xo))
        (d / "osm.json").write_text(json.dumps(OSM))
        m = {"slug": "test", "nazwa": "Test", "bbox": [54.69, 18.6, 54.71, 18.8], "akweny": AKWENY}
        client = {"compset": {"own": "own", **(compset_extra or {})}}
        props = [{"key": k, "name": k} for k in ("own", "a1", "a2", "h1", "k1", "far")]
        res = profil(m, d, client, katalog(), props)
        return {o["key"]: o for o in res["obiekty"]}, res

    def test_classes(self):
        o, res = self.run_profil()
        self.assertEqual(o["a1"]["klasa"], "bezposrednia")
        self.assertEqual(o["h1"]["klasa"], "punkt_odniesienia")
        self.assertEqual(o["k1"]["klasa"], "nieporownywalny")
        self.assertEqual(o["far"]["klasa"], "nieporownywalny")   # ponad 2 km
        self.assertGreater(o["a1"]["wynik"], o["a2"]["wynik"])   # a2 po stronie zatoki
        self.assertEqual(res["wagi"]["a1"], 1.0)
        self.assertEqual(res["wagi"]["h1"], 0.0)
        self.assertIn("h1", res["punkty_odniesienia"])
        self.assertLess(o["a1"]["pewnosc"], 0.5)                 # bez danych ręcznych pewność jest niska

    def test_manual_overrides_win(self):
        o, res = self.run_profil({"przypnij": ["k1"], "wyklucz": ["a1"]})
        self.assertEqual(o["k1"]["klasa"], "bezposrednia")
        self.assertEqual(o["a1"]["klasa"], "nieporownywalny")
        self.assertEqual(res["wagi"]["a1"], 0.0)


if __name__ == "__main__":
    unittest.main()
