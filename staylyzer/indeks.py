#!/usr/bin/env python3
"""Indeks obiektów noclegowych w Polsce do wyszukiwarki „wpisz nazwę obiektu” (dane publiczne z Xotelo).

Xotelo nie ma bezpłatnej wyszukiwarki po nazwie (tylko w RapidAPI), ale ma bezpłatną listę obiektów
miejscowości (/list). Dlatego:
  1. z listy całej Polski (do 3000 obiektów na sortowanie, dwa sortowania) zbieramy kody miejscowości,
  2. dla każdej miejscowości pobieramy pełną listę obiektów,
  3. zapisujemy jeden plik docs/indeks/obiekty.json, który strona przeszukuje w przeglądarce.

Plik ma tylko dane publiczne: nazwa, klucz, miejscowość, typ, ocena i liczba opinii, położenie.
Uruchomienie: python -m staylyzer.indeks [--out docs/indeks] [--max-miejscowosci N]
Workflow: .github/workflows/indeks.yml (raz w miesiącu i ręcznie).
"""
import argparse
import json
import math
import os
import re
import time
import unicodedata

from staylyzer.collector import MOCK, ROOT, Limiter, http_json, load_config, log
from staylyzer.analiza import town_list

POLSKA = "g274723"
PROVINCES = ["Lesser_Poland", "Greater_Poland", "Lower_Silesia", "Western_Pomerania", "Pomerania", "Mazovia",
             "Silesia", "Lodz", "Lublin", "Podlaskie", "Subcarpathian", "Warmia_Masuria", "Kuyavia_Pomerania",
             "Opole", "Lubusz", "Swietokrzyskie"]
PROV_PL = {"Lesser_Poland": "małopolskie", "Greater_Poland": "wielkopolskie", "Lower_Silesia": "dolnośląskie",
           "Western_Pomerania": "zachodniopomorskie", "Pomerania": "pomorskie", "Mazovia": "mazowieckie",
           "Silesia": "śląskie", "Lodz": "łódzkie", "Lublin": "lubelskie", "Podlaskie": "podlaskie",
           "Subcarpathian": "podkarpackie", "Warmia_Masuria": "warmińsko-mazurskie",
           "Kuyavia_Pomerania": "kujawsko-pomorskie", "Opole": "opolskie", "Lubusz": "lubuskie",
           "Swietokrzyskie": "świętokrzyskie"}
# Tripadvisor podaje nazwy miejscowości bez polskich znaków; najczęstsze poprawiamy (wyszukiwarka i tak
# ignoruje polskie znaki, to tylko ładniejsze wyświetlanie).
NAZWY = {
    "Krakow": "Kraków", "Gdansk": "Gdańsk", "Wroclaw": "Wrocław", "Poznan": "Poznań", "Lodz": "Łódź",
    "Warsaw": "Warszawa", "Swinoujscie": "Świnoujście", "Miedzyzdroje": "Międzyzdroje", "Kolobrzeg": "Kołobrzeg",
    "Leba": "Łeba", "Wladyslawowo": "Władysławowo", "Jastrzebia Gora": "Jastrzębia Góra", "Chalupy": "Chałupy",
    "Kuznica": "Kuźnica", "Darlowo": "Darłowo", "Darlowko": "Darłówko", "Dziwnow": "Dziwnów",
    "Dziwnowek": "Dziwnówek", "Rewal": "Rewal", "Niechorze": "Niechorze", "Pobierowo": "Pobierowo",
    "Ustronie Morskie": "Ustronie Morskie", "Szklarska Poreba": "Szklarska Poręba", "Swieradow Zdroj": "Świeradów-Zdrój",
    "Bialka Tatrzanska": "Białka Tatrzańska", "Bukowina Tatrzanska": "Bukowina Tatrzańska", "Wisla": "Wisła",
    "Szczyrk": "Szczyrk", "Mikolajki": "Mikołajki", "Gizycko": "Giżycko", "Augustow": "Augustów",
    "Krynica Zdroj": "Krynica-Zdrój", "Torun": "Toruń", "Oswiecim": "Oświęcim",
    "Jozefow": "Józefów", "Arlamow": "Arłamów", "Dzwirzyno": "Dźwirzyno", "Bielsko Biala": "Bielsko-Biała",
    "Jelenia Gora": "Jelenia Góra", "Katy Rybackie": "Kąty Rybackie", "Grudziadz": "Grudziądz",
    "Dabrowa Gornicza": "Dąbrowa Górnicza", "Gorzow Wielkopolski": "Gorzów Wielkopolski", "Swinoujscie": "Świnoujście",
    "Wladyslawowo": "Władysławowo", "Jastarnia": "Jastarnia", "Kuznica": "Kuźnica", "Mikolajki": "Mikołajki", "Szczawnica": "Szczawnica", "Polanica Zdroj": "Polanica-Zdrój",
    "Ladek Zdroj": "Lądek-Zdrój", "Kudowa Zdroj": "Kudowa-Zdrój", "Duszniki Zdroj": "Duszniki-Zdrój", "Torun": "Toruń", "Bialystok": "Białystok",
    "Gdynia": "Gdynia", "Krynica Morska": "Krynica Morska", "Sarbinowo": "Sarbinowo", "Mielno": "Mielno",
    "Rowy": "Rowy", "Debki": "Dębki", "Karwia": "Karwia", "Puck": "Puck", "Hel": "Hel", "Jurata": "Jurata",
    "Katowice": "Katowice", "Lublin": "Lublin", "Szczecin": "Szczecin", "Rzeszow": "Rzeszów", "Olsztyn": "Olsztyn",
    "Zielona Gora": "Zielona Góra", "Kielce": "Kielce", "Opole": "Opole", "Ustrzyki Dolne": "Ustrzyki Dolne",
    "Wetlina": "Wetlina", "Solina": "Solina", "Polanczyk": "Polańczyk", "Sandomierz": "Sandomierz",
    "Kazimierz Dolny": "Kazimierz Dolny", "Zakopane": "Zakopane", "Karpacz": "Karpacz", "Sopot": "Sopot",
    "Ustka": "Ustka", "Jastarnia": "Jastarnia",
}
# Link: Hotel_Review-g123-d456-Reviews-Nazwa_obiektu-Miejscowosc_Wojewodztwo_Province_Region_Poland.html
# (koniec bywa ucięty, np. „..._Western_Pomerania_Prov.html”, albo bez województwa: „..._Southern_Poland.html”)
_TAIL = re.compile(r"(?:_(?P<prov>" + "|".join(PROVINCES) + r")(?:_P[a-z]*)?(?:_[SNCWE][a-z]*)?(?:_P[a-z]*)?$)"
                   r"|(?:_(?:Southern|Northern|Central|Western|Eastern)_Poland)?(?:_P[a-z]*)?$")
# Uwaga: linki bywają ucięte („…_Lower_Silesia_Province_Sou”), stąd dowolny przedrostek nazwy regionu.


def _slug(url):
    """(fragment „Nazwa_obiektu-Miejscowosc”, województwo) z linku obiektu."""
    m = re.search(r"-Reviews-(.*?)\.html", url or "")
    if not m:
        return None, None
    s = m.group(1)
    t = _TAIL.search(s)
    prov = t.group("prov") if t else None
    return (s[:t.start()] if t else s), PROV_PL.get(prov)


def town_of(url):
    """(kod miejscowości, None, województwo) z linku obiektu."""
    g = re.search(r"Hotel_Review-(g\d+)", url or "")
    return (g.group(1) if g else None), None, _slug(url)[1]


def norm(s):
    s = unicodedata.normalize("NFKD", (s or "").replace("ł", "l").replace("Ł", "L"))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def discover(cfg, limiter):
    """Kody miejscowości z list całej Polski. Zwraca {kod: (nazwa_z_linku, województwo, liczba)}."""
    towns = {}
    for sort in ("best_value", "popularity"):
        off = 0
        while off < 3000:
            try:
                j = http_json(f"{cfg['api']}/list?location_key={POLSKA}&limit=100&offset={off}&sort={sort}", limiter)
            except RuntimeError as e:
                log(f"lista Polski ({sort}, {off}): {e}")
                break
            lst = (j.get("result") or {}).get("list") or []
            for o in lst:
                g, _, prov = town_of(o.get("url"))
                if g:
                    t = towns.setdefault(g, {"prov": prov, "n": 0, "urls": []})
                    t["n"] += 1
                    if len(t["urls"]) < 3:
                        t["urls"].append(o.get("url"))
            off += 100
            if not lst:
                break
    return towns


WORDS = {"Zdroj": "Zdrój", "Gora": "Góra", "Gory": "Góry", "Slaski": "Śląski", "Slaska": "Śląska",
         "Slaskie": "Śląskie", "Wies": "Wieś", "Wielka": "Wielka", "Zrodla": "Źródła", "Jezioro": "Jezioro"}


def pretty(name):
    if name in NAZWY:
        return NAZWY[name]
    w = [WORDS.get(x, x) for x in name.split(" ")]
    out = " ".join(w)
    out = re.sub(r" (Zdrój)$", r"-\1", out)          # Polanica Zdroj → Polanica-Zdrój
    return NAZWY.get(out.replace("-Zdrój", "-Zdroj"), out)


def town_name(urls, names=None):
    """Nazwa miejscowości: najdłuższa końcówka „-Miejscowosc” wspólna dla większości linków obiektów."""
    segs = [s for s in (_slug(u)[0] for u in urls) if s]
    if not segs:
        return None
    from collections import Counter
    c = Counter()
    for s in segs:
        parts = s.split("-")
        c.update({"-".join(parts[i:]) for i in range(1, len(parts))} or {s})
    need = max(1, math.ceil(0.6 * len(segs)))
    ok = [x for x, n in c.items() if n >= need] or [c.most_common(1)[0][0]]
    best = max(ok, key=len).replace("_", " ")
    return pretty(best)


def build(out, max_towns=None, only=None):
    cfg = load_config()
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))
    t0 = time.time()
    if only:
        towns = {g: {"prov": None, "n": 0, "urls": []} for g in only}
    elif MOCK:
        towns = {"g815488": {"prov": "pomorskie", "n": 1, "urls": []}}
    else:
        towns = discover(cfg, limiter)
    log(f"miejscowości: {len(towns)} ({time.time() - t0:.0f} s)")
    order = sorted(towns, key=lambda g: -towns[g]["n"])[:max_towns] if max_towns else list(towns)
    tlist, objs, seen_d = [], [], set()
    for i, g in enumerate(order, 1):
        try:
            lst = town_list(cfg, g, limiter)
        except RuntimeError as e:
            log(f"{g}: {e}")
            continue
        if not lst:
            continue
        urls = [o.get("url") for o in lst[:15]]
        name = town_name(urls) or g
        prov = towns[g]["prov"] or town_of(urls[0])[2]
        ti = len(tlist)
        tlist.append([g, name, prov, len(lst)])
        for o in lst:
            geo = o.get("geo") or {}
            rs = o.get("review_summary") or {}
            # prawdziwy kod miejscowości obiektu jest w linku; lista miejscowości zawiera też obiekty z okolicy
            d = o["key"].split("-", 1)[-1]
            if d in seen_d:
                continue
            seen_d.add(d)
            key = f"{town_of(o.get('url'))[0] or g}-{d}"
            objs.append([o.get("name") or key, key, ti, o.get("accommodation_type") or "",
                         rs.get("rating"), rs.get("count") or 0,
                         round(geo["latitude"], 5) if geo.get("latitude") is not None else None,
                         round(geo["longitude"], 5) if geo.get("longitude") is not None else None])
        if i % 25 == 0:
            log(f"  {i}/{len(order)} miejscowości, {len(objs)} obiektów")
    # obiekt przypisany do swojej miejscowości (z linku), jeśli jest w indeksie
    tix = {t[0]: i for i, t in enumerate(tlist)}
    for o in objs:
        o[2] = tix.get(o[1].split("-")[0], o[2])
    for i, t in enumerate(tlist):
        t[3] = sum(1 for o in objs if o[2] == i)
    os.makedirs(out, exist_ok=True)
    data = {"zrodlo": "Xotelo (dane publiczne z serwisu Tripadvisor)", "pobrano": time.strftime("%Y-%m-%d"),
            "pola_miejscowosci": ["kod", "nazwa", "wojewodztwo", "obiektow"],
            "pola_obiektow": ["nazwa", "klucz", "miejscowosc", "typ", "ocena", "opinie", "lat", "lon"],
            "miejscowosci": tlist, "obiekty": objs}
    p = os.path.join(out, "obiekty.json")
    json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log(f"zapisano {p}: {len(tlist)} miejscowości, {len(objs)} obiektów, {os.path.getsize(p) // 1024} KB, "
        f"{time.time() - t0:.0f} s")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m staylyzer.indeks")
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "indeks"))
    ap.add_argument("--max-miejscowosci", type=int)
    ap.add_argument("--tylko", help="kody miejscowości po przecinku (test)")
    a = ap.parse_args(argv)
    build(a.out, a.max_miejscowosci, [x.strip() for x in a.tylko.split(",")] if a.tylko else None)


if __name__ == "__main__":
    main()
