"""Zbiera publiczne dane do profilu konkurencji i zapisuje je w data/profil/<miejscowość>/.

  python -m portier.profil.zbierz --miejscowosc jastarnia [--out data/profil]

Pliki (publiczne dane o publicznych obiektach, bez danych klienta):
  xotelo.json  lista obiektów miejscowości z Xotelo (typ, współrzędne, ocena i liczba opinii)
  osm.json     brzeg morza (coastline), tory i główne drogi z OpenStreetMap (licencja ODbL)
Wystarczy uruchamiać raz w miesiącu: te dane zmieniają się powoli.
"""
import argparse
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import miejscowosc

UA = "SmartPortier-profil/1.0 (+https://github.com/kamilesik/staylyzer)"
OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]


def _get(url, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def xotelo_list(location, api="https://data.xotelo.com/api", pause=0.5):
    """Wszystkie obiekty miejscowości. API zwraca najwyżej 100 na stronę, a kolejność przy stronicowaniu
    bywa niestabilna, więc pobieramy przy dwóch sortowaniach i łączymy po kluczu."""
    out, total = {}, None
    for sort in ("best_value", "popularity"):
        off = 0
        while True:
            q = urllib.parse.urlencode({"location_key": location, "limit": 100, "offset": off, "sort": sort})
            d = json.loads(_get(f"{api}/list?{q}"))
            if d.get("error"):
                raise RuntimeError(f"Xotelo: {d['error']}")
            res = d.get("result") or {}
            total = res.get("total_count", total)
            items = res.get("list") or []
            for h in items:
                out[h["key"]] = {k: h.get(k) for k in ("key", "name", "accommodation_type", "review_summary", "geo", "url")}
            off += 100
            time.sleep(pause)
            if not items or off >= (total or 0):
                break
    return {"total_count": total, "list": sorted(out.values(), key=lambda h: h["key"])}


def osm(bbox):
    s, w, n, e = bbox
    b = f"({s},{w},{n},{e})"
    q = (f'[out:json][timeout:60];(way["natural"="coastline"]{b};way["railway"="rail"]{b};'
         f'way["highway"~"^(motorway|trunk|primary|secondary)$"]{b};);out geom;')
    last = None
    for url in OVERPASS:
        try:
            t = _get(url + "?data=" + urllib.parse.quote(q), timeout=120)
            if t.lstrip().startswith("{"):
                d = json.loads(t)
                return {"elements": [{"id": el["id"],
                                      "tags": {k: el["tags"][k] for k in ("natural", "railway", "highway", "ref", "name")
                                               if k in el.get("tags", {})},
                                      "geometry": [{"lat": round(p["lat"], 6), "lon": round(p["lon"], 6)}
                                                   for p in el.get("geometry", [])]}
                                     for el in d.get("elements", [])], "zrodlo": url}
            last = t[:120]
        except Exception as ex:  # serwery Overpass bywają przeciążone: próbujemy kolejnego
            last = str(ex)
        time.sleep(3)
    raise RuntimeError(f"Overpass niedostępny: {last}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.profil.zbierz")
    ap.add_argument("--miejscowosc", required=True)
    ap.add_argument("--out", default="data/profil")
    ap.add_argument("--tylko", choices=["xotelo", "osm"], help="pobierz tylko jedno źródło")
    a = ap.parse_args(argv)
    m = miejscowosc(a.miejscowosc)
    d = Path(a.out) / m["slug"]
    d.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.tylko in (None, "xotelo"):
        x = xotelo_list(m["xotelo_location"])
        x["pobrano"] = now
        (d / "xotelo.json").write_text(json.dumps(x, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"xotelo: {len(x['list'])} z {x['total_count']} obiektów")
    if a.tylko in (None, "osm"):
        o = osm(m["bbox"])
        o["pobrano"] = now
        (d / "osm.json").write_text(json.dumps(o, separators=(",", ":")), encoding="utf-8")
        print(f"osm: {len(o['elements'])} linii ({o['zrodlo']})")


if __name__ == "__main__":
    main()
