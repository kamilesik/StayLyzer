"""Wynik podobieństwa obiektów do obiektu klienta i klasy konkurencji.

  python -m portier.profil.ocena --miejscowosc jastarnia --data ../smartportier-dane \
      --client ../smartportier-dane/clients/mikroklimat.yml --fx 4.25 \
      --out ../smartportier-dane/profil/mikroklimat.json --html ../smartportier-dane/raporty/konkurencja.html

Wynik 0–100 = średnia ważona podobieństwa w grupach cech (wagi z cechy.yml), liczona tylko z grup,
które mają dane. Pewność = jaka część katalogu (ważona) była dostępna dla obu obiektów.
Zachowanie cenowe (poziom cen, zgodność sezonowości) pokazujemy obok wyniku jako kontrolę,
ale nie wchodzi do wyniku: inaczej wybieralibyśmy konkurencję po cenie, którą chcemy ustalić.
"""
import argparse
import json
import math
import statistics
from datetime import date
from pathlib import Path

import yaml

from . import katalog, miejscowosc

ROOT = Path(__file__).resolve().parents[2]


# ---------- geometria ----------

def _xy(lat, lon, lat0):
    """Metry w lokalnym układzie (x na wschód, y na północ); wystarczająco dokładne na kilka km."""
    return (lon * 111320.0 * math.cos(math.radians(lat0)), lat * 110540.0)


def haversine(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    return 2 * R * math.asin(math.sqrt(math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2))


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


class Mapa:
    """Linie z OSM w metrach + przypisanie brzegu do akwenu (morze, zatoka...)."""

    def __init__(self, osm, akweny, lat0):
        self.lat0 = lat0
        self.linie = {"tory": [], "droga": []}
        self.brzeg = {a["id"]: [] for a in akweny}
        refs = {a["id"]: _xy(a["punkt"][0], a["punkt"][1], lat0) for a in akweny}
        for el in osm.get("elements", []):
            pts = [_xy(p["lat"], p["lon"], lat0) for p in el.get("geometry", [])]
            segs = list(zip(pts, pts[1:]))
            t = el.get("tags", {})
            if t.get("natural") == "coastline":
                for a, b in segs:
                    # brzeg w OSM: ląd po lewej, woda po prawej stronie kierunku linii
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    L = math.hypot(dx, dy) or 1.0
                    nx, ny = dy / L, -dx / L
                    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                    best, bv = None, -2.0
                    for k, (rx, ry) in refs.items():
                        vx, vy = rx - mx, ry - my
                        v = (nx * vx + ny * vy) / (math.hypot(vx, vy) or 1.0)
                        if v > bv:
                            best, bv = k, v
                    self.brzeg[best].append((a, b))
            elif t.get("railway") == "rail":
                self.linie["tory"] += segs
            elif t.get("highway"):
                self.linie["droga"] += segs

    def odl(self, lat, lon, segs):
        if not segs:
            return None
        p = _xy(lat, lon, self.lat0)
        return round(min(_seg_dist(p, a, b) for a, b in segs))


# ---------- cechy ----------

def typ_obiektu(name, ta_type, kat):
    n = (name or "").lower()
    for frag, t in kat["typy"]["nazwa"]:
        if frag in n:
            return t, "z nazwy"
    t = kat["typy"]["tripadvisor"].get(ta_type or "")
    return (t, "typ z Tripadvisora") if t else (None, None)


def cechy_cen(con, keys, season, refs, fx):
    """Cechy z monitoringu cen dla każdego klucza (2 osoby, 1 jednostka, najnowsze obserwacje)."""
    from portier.pricing import daterange, latest, nightly_from_stays
    rows = latest(con, refs)
    nights = list(daterange(*season))
    out = {}
    for hk in keys:
        rr = [r for r in rows if r[0] == hk and r[4] == 1]
        if not rr:
            continue
        two = [r for r in rr if r[3] == 2]
        sale = {r[1] for r in two if r[5] == "ok"}
        if not sale:
            out[hk] = {"dni_sprzedazy": set(), "oferta_4_os": None, "min_pobyt": None, "noce": {},
                       "mediana_pln": None, "brak_sprzedazy": True}
            continue
        ms = {}
        for r in two:
            if r[5] == "ok" and r[1].month in (5, 6, 9):
                ms[r[1]] = min(ms.get(r[1], 99), r[2])
        Ls = sorted({r[2] for r in two if r[2] >= 3})
        n = nightly_from_stays([{"L": L, "p": {r[1]: (r[6] if r[5] == "ok" else None) for r in two if r[2] == L}}
                                for L in Ls], nights)
        out[hk] = {
            "dni_sprzedazy": sale,
            "oferta_4_os": any(r[3] == 4 and r[5] == "ok" for r in rr) if any(r[3] == 4 for r in rr) else None,
            "min_pobyt": statistics.median(ms.values()) if ms else None,
            "noce": n,
            "mediana_pln": round(statistics.median(n.values()) * fx) if len(n) >= 20 else None,
            "brak_sprzedazy": False,
        }
    return out


def _rangi(v):
    s = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]:
            j += 1
        for k in range(i, j + 1):
            r[s[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 20:
        return None
    ra, rb = _rangi(a), _rangi(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return round(num / den, 2) if den else None


# ---------- podobieństwo ----------

def podobienstwo(c, own, obj, kat):
    """Podobieństwo 0–1 jednej cechy albo None, gdy brak danych po którejś stronie."""
    k = c["id"]
    if c["typ"] == "odleglosc_wlasna":
        d = obj.get(k)
        return None if d is None else max(0.0, 1 - d / c["skala"])
    if c["typ"] == "udzial_wlasny":
        return obj.get(k)
    a, b = own.get(k), obj.get(k)
    if a is None or b is None:
        return None
    if c["typ"] == "liczba":
        return max(0.0, 1 - abs(a - b) / c["skala"])
    if a == b:
        return 1.0
    if k == "typ" and sorted([a, b]) in [sorted(p) for p in kat["typy"]["sasiednie"]]:
        return 0.5
    if k == "blizej_do" and "posrodku" in (a, b):
        return 0.5
    return 0.0


def wynik(own, obj, kat):
    grupy = kat["grupy"]
    cechy = kat["cechy"]
    per_g, pewnosc = {}, 0.0
    szczegoly = {}
    for g, gd in grupy.items():
        cs = [c for c in cechy if c["grupa"] == g]
        vals = []
        for c in cs:
            s = podobienstwo(c, own, obj, kat)
            if s is not None:
                vals.append(s)
                szczegoly[c["id"]] = round(s, 2)
        if vals:
            per_g[g] = statistics.mean(vals)
            pewnosc += gd["waga"] * len(vals) / len(cs)
    wsum = sum(grupy[g]["waga"] for g in per_g)
    score = round(100 * sum(grupy[g]["waga"] * v for g, v in per_g.items()) / wsum) if wsum else None
    return score, {g: round(100 * v) for g, v in per_g.items()}, round(pewnosc / sum(g["waga"] for g in grupy.values()), 2), szczegoly


def _m(v):
    return f"{v} m" if v < 1000 else f"{v / 1000:.1f} km".replace(".", ",")


def opis_cechy(cid, obj, own):
    v, o = obj.get(cid), own.get(cid)
    akw = {"morze": "morza", "zatoka": "zatoki"}
    if cid == "odl_od_obiektu":
        return f"{_m(v)} od Ciebie"
    if cid == "odl_morze":
        return f"brzeg morza {_m(v)} (Ty {_m(o)})"
    if cid == "odl_zatoka":
        return f"brzeg zatoki {_m(v)} (Ty {_m(o)})"
    if cid == "blizej_do":
        akw["posrodku"] = "obu brzegów podobnie"
        return f"bliżej do {akw.get(v, v)}" + ("" if v == o else f" (Ty: do {akw.get(o, o)})")
    if cid == "odl_tory":
        return f"tory {_m(v)} (Ty {_m(o)})"
    if cid == "odl_droga":
        return f"główna droga {_m(v)} (Ty {_m(o)})"
    if cid == "typ":
        return f"typ: {v}" + ("" if v == o else f" (Ty: {o})")
    if cid == "oferta_4_os":
        return "ma oferty dla 4 osób" if v else "brak ofert dla 4 osób"
    if cid == "ocena_tripadvisor":
        return f"ocena w serwisie Tripadvisor {str(v).replace('.', ',')}"
    if cid == "min_pobyt":
        return f"minimalny pobyt {v:g} nocy (Ty {o:g})"
    if cid == "wspolne_dni":
        return f"sprzedaje w {round(100 * v)}% Twoich dni sprzedaży"
    return cid


def klasyfikuj(obj, own, score, pewnosc, kat, cs):
    pr = kat["progi"]
    key = obj["key"]
    if key in (cs.get("wyklucz") or []):
        return "nieporownywalny", "wykluczony ręcznie"
    if key in (cs.get("przypnij") or []):
        return "bezposrednia", "dodany ręcznie"
    if key in (cs.get("benchmark") or []):
        return "punkt_odniesienia", "duży hotel: punkt odniesienia"
    if obj.get("typ") == "hotel":
        return "punkt_odniesienia", "hotel: punkt odniesienia"
    if obj.get("typ") in kat["typy"]["inny_segment"] and own.get("typ") not in kat["typy"]["inny_segment"]:
        return "nieporownywalny", f"inny segment ({obj['typ']})"
    if obj.get("odl_od_obiektu") is not None and obj["odl_od_obiektu"] > pr["max_odleglosc_m"]:
        return "nieporownywalny", "poza obszarem"
    if score is None or "geo" not in obj or pewnosc < kat["progi"]["min_pewnosc"]:
        return "brak_danych", "za mało danych do oceny" + ("" if "geo" in obj else " (brak współrzędnych)")
    if score >= pr["bezposrednia"]:
        return "bezposrednia", None
    if score >= pr["posrednia"]:
        return "posrednia", None
    return "nieporownywalny", "niski wynik podobieństwa"


def wczytaj_karty(folder):
    """Karty konkurentów wypełnione ręcznie z Booking.com (strategia cen 2026-12-05): <klucz>.yml z polami
    o identyfikatorach cech z cechy.yml (auto: false), np. metraz: 38, kuchnia: true, ocena_booking: 9.1.
    Karta własnego obiektu ma nazwę klucza obiektu klienta. Brak folderu = brak kart."""
    out = {}
    if folder and Path(folder).is_dir():
        for f in sorted(Path(folder).glob("*.yml")):
            d = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            out[f.stem] = {k: v for k, v in d.items() if v is not None and v != ""}
    return out


def kompletnosc(o, kat):
    """Jaka część cech ręcznych (auto: false) jest wypełniona w karcie obiektu."""
    reczne = [c["id"] for c in kat["cechy"] if not c["auto"]]
    return round(sum(1 for k in reczne if o.get(k) is not None) / len(reczne), 2) if reczne else 1.0


def profil(m, zrodla, client, kat, config_props, ceny=None, karty=None):
    """Zwraca słownik z obiektami (monitorowanymi i kandydatami), wynikami i wagami dla silnika."""
    karty = karty or {}
    reczne = {c["id"] for c in kat["cechy"] if not c["auto"]}
    xo = json.loads((zrodla / "xotelo.json").read_text(encoding="utf-8"))
    osm = json.loads((zrodla / "osm.json").read_text(encoding="utf-8"))
    lista = {h["key"]: h for h in xo["list"]}
    cs = client.get("compset", {})
    own_key = cs["own"]
    monit = {p["key"]: p["name"] for p in config_props if p.get("key")}
    lat0 = (m["bbox"][0] + m["bbox"][2]) / 2
    mapa = Mapa(osm, m["akweny"], lat0)
    ceny = ceny or {}

    def cechy(key):
        h = lista.get(key, {})
        name = monit.get(key) or h.get("name") or key
        o = {"key": key, "name": name, "monitorowany": key in monit, "zrodla": {}}
        t, tz = typ_obiektu(h.get("name") or name, h.get("accommodation_type"), kat)
        if t:
            o["typ"], o["zrodla"]["typ"] = t, tz
        g = h.get("geo") or {}
        if g.get("latitude"):
            o["geo"] = [g["latitude"], g["longitude"]]
            for a in m["akweny"]:
                o[f"odl_{a['id']}"] = mapa.odl(*o["geo"], mapa.brzeg[a["id"]])
            ak = {a["id"]: o.get(f"odl_{a['id']}") for a in m["akweny"] if o.get(f"odl_{a['id']}") is not None}
            if ak:
                # różnica poniżej 100 m to szum (szerokość plaży, dokładność punktu): „pośrodku”
                srt = sorted(ak, key=ak.get)
                o["blizej_do"] = srt[0] if len(srt) == 1 or ak[srt[1]] - ak[srt[0]] >= 100 else "posrodku"
            o["odl_tory"] = mapa.odl(*o["geo"], mapa.linie["tory"])
            o["odl_droga"] = mapa.odl(*o["geo"], mapa.linie["droga"])
        rs = h.get("review_summary") or {}
        o["opinie_tripadvisor"] = rs.get("count") or 0
        if (rs.get("count") or 0) >= kat["progi"]["min_opinii_tripadvisor"]:
            o["ocena_tripadvisor"] = rs.get("rating")
        c = ceny.get(key)
        if c and c["brak_sprzedazy"]:
            o["brak_sprzedazy"] = True
        elif c:
            if c["oferta_4_os"] is not None:
                o["oferta_4_os"] = c["oferta_4_os"]
            if c["min_pobyt"] is not None:
                o["min_pobyt"] = c["min_pobyt"]
            o["mediana_pln"] = c["mediana_pln"]
            o["dni_sprzedazy"] = len(c["dni_sprzedazy"])
        for k, v in karty.get(key, {}).items():
            if k in reczne:
                o[k] = v
                o["zrodla"][k] = "karta (Booking.com, ręcznie)"
        o["karta"] = kompletnosc(o, kat)
        return o

    own = cechy(own_key)
    if "geo" not in own:
        raise SystemExit("Brak współrzędnych obiektu klienta w danych Xotelo.")
    oc = ceny.get(own_key)
    objs = []
    keys = list(monit) + [k for k, h in lista.items() if k not in monit and (h.get("geo") or {}).get("latitude")
                          and haversine(own["geo"], [h["geo"]["latitude"], h["geo"]["longitude"]]) <= 1000]
    for key in keys:
        if key == own_key:
            continue
        o = cechy(key)
        if "geo" in o:
            o["odl_od_obiektu"] = round(haversine(own["geo"], o["geo"]))
        c = ceny.get(key)
        if c and not c["brak_sprzedazy"] and oc and oc["dni_sprzedazy"]:
            o["wspolne_dni"] = round(len(c["dni_sprzedazy"] & oc["dni_sprzedazy"]) / len(oc["dni_sprzedazy"]), 2)
            common = sorted(set(c["noce"]) & set(oc["noce"]))
            o["zgodnosc_cen"] = spearman([oc["noce"][d] for d in common], [c["noce"][d] for d in common])
            o["wspolne_noce"] = len(common)
            if o.get("mediana_pln") and own.get("mediana_pln"):
                o["wzgledem_ciebie"] = round(o["mediana_pln"] / own["mediana_pln"] - 1, 3)
        score, grupy, pewnosc, szcz = wynik(own, o, kat)
        klasa, powod = klasyfikuj(o, own, score, pewnosc, kat, cs)
        if o.get("typ") == "hotel" and not o["monitorowany"]:
            continue  # hotele spoza monitoringu nie są kandydatami do dodania
        if not o["monitorowany"] and klasa not in ("bezposrednia", "posrednia"):
            continue
        podobne = [opis_cechy(k, o, own) for k, s in sorted(szcz.items(), key=lambda x: -x[1]) if s >= 0.8][:4]
        rozne = [opis_cechy(k, o, own) for k, s in sorted(szcz.items(), key=lambda x: x[1]) if s <= 0.4][:3]
        o.update({"wynik": score, "grupy": grupy, "pewnosc": pewnosc, "klasa": klasa, "powod": powod,
                  "wstepna": o["karta"] < 0.8 or own["karta"] < 0.8,
                  "podobne": podobne, "rozne": rozne,
                  "waga_silnika": kat["wagi_silnika"][klasa] if o["monitorowany"] else None})
        objs.append(o)
    kl = {"bezposrednia": 0, "posrednia": 1, "brak_danych": 2, "punkt_odniesienia": 3, "nieporownywalny": 4}
    objs.sort(key=lambda o: (not o["monitorowany"], kl[o["klasa"]], -(o["wynik"] or 0)))
    return {
        "miejscowosc": m["nazwa"], "katalog_wersja": kat["wersja"], "przygotowano": date.today().isoformat(),
        "dane": {"xotelo": xo.get("pobrano"), "osm": osm.get("pobrano")},
        "own": {k: v for k, v in own.items() if k != "zrodla"},
        "grupy": {g: d["nazwa"] for g, d in kat["grupy"].items()},
        "cechy_auto": [c["nazwa"] for c in kat["cechy"] if c["auto"]],
        "cechy_reczne": [c["nazwa"] for c in kat["cechy"] if not c["auto"]],
        "obiekty": objs,
        "karta_wlasna": own.get("karta"),
        "wagi": {o["key"]: o["waga_silnika"] for o in objs if o["monitorowany"]},
        "punkty_odniesienia": [o["key"] for o in objs if o["monitorowany"] and o["klasa"] == "punkt_odniesienia"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.profil.ocena")
    ap.add_argument("--miejscowosc", help="domyślnie compset.miejscowosc z pliku klienta")
    ap.add_argument("--zrodla", help="folder z xotelo.json i osm.json (domyślnie data/profil/<miejscowość>)")
    ap.add_argument("--client", required=True)
    ap.add_argument("--config", default=str(ROOT / "config.yml"))
    ap.add_argument("--data", help="magazyn danych (PORTIER_DATA); bez niego pomijamy cechy z monitoringu cen")
    ap.add_argument("--season", default="2027-04-15:2027-10-15")
    ap.add_argument("--refs", default="ref LIKE 'nowy-%'")
    ap.add_argument("--fx", type=float, default=4.25)
    ap.add_argument("--out", required=True)
    ap.add_argument("--html")
    ap.add_argument("--karty", help="folder z kartami konkurentów (<klucz>.yml); domyślnie profil/karty obok "
                                    "folderu clients/ w repozytorium danych")
    a = ap.parse_args(argv)
    client = yaml.safe_load(Path(a.client).read_text(encoding="utf-8"))
    m = miejscowosc(a.miejscowosc or client.get("compset", {}).get("miejscowosc") or "jastarnia")
    zr = Path(a.zrodla) if a.zrodla else ROOT / "data" / "profil" / m["slug"]
    props = yaml.safe_load(Path(a.config).read_text(encoding="utf-8")).get("properties", [])
    kat = katalog()
    ceny = None
    if a.data:
        from portier import warehouse
        s, e = (date.fromisoformat(x) for x in a.season.split(":"))
        ceny = cechy_cen(warehouse.connect(a.data), [p["key"] for p in props if p.get("key")], (s, e), a.refs, a.fx)
    karty_dir = a.karty or Path(a.client).resolve().parent.parent / "profil" / "karty"
    karty = wczytaj_karty(karty_dir)
    res = profil(m, zr, client, kat, props, ceny, karty)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if a.html:
        from .raport import render
        render(res, a.html)
    for o in res["obiekty"]:
        print(f"{o['klasa']:18s} {str(o['wynik']):>4s}  pewność {o['pewnosc']:.2f}  {o['name']}"
              + ("" if o["monitorowany"] else "  [kandydat]") + (f"  ({o['powod']})" if o["powod"] else ""))


if __name__ == "__main__":
    main()
