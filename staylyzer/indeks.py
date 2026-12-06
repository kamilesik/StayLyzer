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
             "Silesia", "Lodz", "Lublin", "Podlaskie", "Subcarpathian", "Warmian-Masuria", "Kuyavian-Pomeranian",
             "Opole", "Lubusz", "Holy_Cross"]
PROV_PL = {"Lesser_Poland": "małopolskie", "Greater_Poland": "wielkopolskie", "Lower_Silesia": "dolnośląskie",
           "Western_Pomerania": "zachodniopomorskie", "Pomerania": "pomorskie", "Mazovia": "mazowieckie",
           "Silesia": "śląskie", "Lodz": "łódzkie", "Lublin": "lubelskie", "Podlaskie": "podlaskie",
           "Subcarpathian": "podkarpackie", "Warmian-Masuria": "warmińsko-mazurskie",
           "Kuyavian-Pomeranian": "kujawsko-pomorskie", "Opole": "opolskie", "Lubusz": "lubuskie",
           "Holy_Cross": "świętokrzyskie"}
# Tripadvisor podaje nazwy miejscowości bez polskich znaków; najczęstsze poprawiamy (wyszukiwarka i tak
# ignoruje polskie znaki, to tylko ładniejsze wyświetlanie).
NAZWY = {
    "Krakow": "Kraków", "Gdansk": "Gdańsk", "Wroclaw": "Wrocław", "Poznan": "Poznań", "Lodz": "Łódź",
    "Warsaw": "Warszawa", "Swinoujscie": "Świnoujście", "Miedzyzdroje": "Międzyzdroje", "Kolobrzeg": "Kołobrzeg",
    "Leba": "Łeba", "Wladyslawowo": "Władysławowo", "Jastrzebia Gora": "Jastrzębia Góra", "Chalupy": "Chałupy",
    "Kuznica": "Kuźnica", "Darlowo": "Darłowo", "Darlowko": "Darłówko", "Dziwnow": "Dziwnów",
    "Dziwnowek": "Dziwnówek", "Rewal": "Rewal", "Niechorze": "Niechorze", "Pobierowo": "Pobierowo",
    "Ustronie Morskie": "Ustronie Morskie", "Szklarska Poreba": "Szklarska Poręba", "Swieradow-Zdroj": "Świeradów-Zdrój",
    "Bialka Tatrzanska": "Białka Tatrzańska", "Bukowina Tatrzanska": "Bukowina Tatrzańska", "Wisla": "Wisła",
    "Szczyrk": "Szczyrk", "Mikolajki": "Mikołajki", "Gizycko": "Giżycko", "Augustow": "Augustów",
    "Krynica-Zdroj": "Krynica-Zdrój", "Szczawnica": "Szczawnica", "Polanica-Zdroj": "Polanica-Zdrój",
    "Ladek-Zdroj": "Lądek-Zdrój", "Kudowa-Zdroj": "Kudowa-Zdrój", "Torun": "Toruń", "Bialystok": "Białystok",
    "Gdynia": "Gdynia", "Krynica Morska": "Krynica Morska", "Sarbinowo": "Sarbinowo", "Mielno": "Mielno",
    "Rowy": "Rowy", "Debki": "Dębki", "Karwia": "Karwia", "Puck": "Puck", "Hel": "Hel", "Jurata": "Jurata",
    "Katowice": "Katowice", "Lublin": "Lublin", "Szczecin": "Szczecin", "Rzeszow": "Rzeszów", "Olsztyn": "Olsztyn",
    "Zielona Gora": "Zielona Góra", "Kielce": "Kielce", "Opole": "Opole", "Ustrzyki Dolne": "Ustrzyki Dolne",
    "Wetlina": "Wetlina", "Solina": "Solina", "Polanczyk": "Polańczyk", "Sandomierz": "Sandomierz",
    "Kazimierz Dolny": "Kazimierz Dolny", "Zakopane": "Zakopane", "Karpacz": "Karpacz", "Sopot": "Sopot",
    "Ustka": "Ustka", "Jastarnia": "Jastarnia",
}
SLUG_RE = re.compile(r"Hotel_Review-(g\d+)-d(\d+)-Reviews-.*?-([^-]*?)_(" + "|".join(PROVINCES) + r")_Province")


def town_of(url):
    """(kod miejscowości, nazwa, województwo) z linku obiektu w serwisie Tripadvisor."""
    m = SLUG_RE.search(url or "")
    if not m:
        g = re.search(r"Hotel_Review-(g\d+)", url or "")
        return (g.group(1), None, None) if g else (None, None, None)
    slug = m.group(3)
    # nazwa obiektu i miejscowość są w jednym fragmencie: bierzemy końcówkę po ostatnim słowie nazwy obiektu
    name = slug.replace("_", " ")
    return m.group(1), name, PROV_PL.get(m.group(4))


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


def town_name(urls, names=None):
    """Nazwa miejscowości: najdłuższa końcówka „-Miejscowosc” wspólna dla większości linków obiektów
    (link ma postać Reviews-Nazwa_obiektu-Miejscowosc_Wojewodztwo_Province; nazwy z łącznikiem, np.
    Krynica-Zdroj, też działają)."""
    segs = []
    for u in urls:
        m = re.search(r"-Reviews-(.*?)_(" + "|".join(PROVINCES) + r")_Province", u or "")
        if m:
            segs.append(m.group(1))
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
    return NAZWY.get(best, best)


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
    tlist, objs = [], []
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
            key = o["key"]
            if not key.startswith(g + "-"):
                key = g + "-" + key.split("-", 1)[-1]
            objs.append([o.get("name") or key, key, ti, o.get("accommodation_type") or "",
                         rs.get("rating"), rs.get("count") or 0,
                         round(geo["latitude"], 5) if geo.get("latitude") is not None else None,
                         round(geo["longitude"], 5) if geo.get("longitude") is not None else None])
        if i % 25 == 0:
            log(f"  {i}/{len(order)} miejscowości, {len(objs)} obiektów")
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
