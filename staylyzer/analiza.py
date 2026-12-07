#!/usr/bin/env python3
"""Analiza na żądanie: dowolny obiekt + wskazana konkurencja → skan sezonu → raport i propozycja cen.

Trzy kroki, każdy osobnym poleceniem (workflow „Analiza na żądanie” w prywatnym repozytorium danych
uruchamia skan każdego obiektu w osobnym zadaniu, żeby całość trwała kilka minut, a nie kilkanaście):

  python -m staylyzer.analiza obiekty --wlasny LINK_LUB_KLUCZ --konkurenci "LINK, LINK, ..." --out DIR
      Rozpoznaje klucze z linków Tripadvisora (g123-d456), pobiera listę obiektów miejscowości z Xotelo
      (nazwa, typ, ocena, położenie) i zapisuje DIR/obiekty.json z odległością od Twojego obiektu.

  python -m staylyzer.analiza skan --klucz KLUCZ --od 2027-06-01 --do 2027-09-30 --out DIR/skany
      Skan jednego obiektu: co `--co` dni przyjazdu, pobyty `--noce` i osoby `--osoby` (Booking.com).

  python -m staylyzer.analiza raport --dir DIR --od ... --do ...
      Buduje tymczasowy magazyn tylko z tych skanów i uruchamia ten sam silnik cen co codzienna propozycja
      (portier.report): DIR/raport.html, DIR/wynik.json, DIR/podsumowanie.json, DIR/klient.yml.

Lista obiektów okolicy do wyboru konkurencji: `obiekty --lista` zapisuje też wszystkie obiekty miejscowości.
Test bez internetu: STAYLYZER_MOCK=1.
"""
import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from urllib import parse

import yaml

from staylyzer.collector import MOCK, ROOT, Limiter, fetch_rates, http_json, load_config, log

KEY_RE = re.compile(r"g(\d+)-d(\d+)")
MAX_QUERIES = 2500          # twardy limit zapytań na jeden obiekt w analizie


def keys_from_text(text):
    """Klucze Xotelo z linków Tripadvisora albo wpisanych kluczy, w kolejności, bez powtórzeń."""
    out = []
    for g, d in KEY_RE.findall(text or ""):
        k = f"g{g}-d{d}"
        if k not in out:
            out.append(k)
    return out


def _norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", (s or "").replace("ł", "l").replace("Ł", "L"))
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).lower().split())


def find_by_name(text, index_path=None):
    """Klucz obiektu po nazwie (z opcjonalną miejscowością) w indeksie docs/indeks/obiekty.json."""
    p = index_path or os.path.join(ROOT, "docs", "indeks", "obiekty.json")
    if not os.path.exists(p) or not (text or "").strip():
        return None
    idx = json.load(open(p, encoding="utf-8"))
    towns = idx["miejscowosci"]
    q = _norm(text).split()
    best = None
    for o in idx["obiekty"]:
        hay = _norm(o[0] + " " + towns[o[2]][1])
        if all(w in hay for w in q):
            score = (_norm(o[0]) == _norm(text), o[5] or 0)
            if best is None or score > best[0]:
                best = (score, o[1])
    return best[1] if best else None


def resolve(text, index_path=None):
    """Klucze z tekstu: linki i klucze, a pozostałe pozycje (oddzielone ; albo nową linią) jako nazwy."""
    keys = []
    for part in re.split(r"[;\n]", text or ""):
        ks = keys_from_text(part)
        if not ks and part.strip():
            k = find_by_name(part, index_path)
            ks = [k] if k else []
            if not k:
                log(f"nie znaleziono obiektu: {part.strip()}")
        keys += [k for k in ks if k not in keys]
    return keys


def haversine_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def town_list(cfg, location, limiter=None, page=100, max_items=3000):
    """Wszystkie obiekty miejscowości z Xotelo /list (bezpłatne; wyszukiwarka po nazwie jest tylko w RapidAPI)."""
    if MOCK:
        return [{"key": f"{location}-d{i}", "name": f"Obiekt testowy {i}", "accommodation_type": "Hotel",
                 "review_summary": {"rating": 4.5, "count": 10 * i},
                 "geo": {"latitude": 54.70 + i / 1000, "longitude": 18.68}} for i in range(1, 9)]
    out, off = [], 0
    while off < max_items:
        # sort=popularity: stronicowanie stabilne; przy best_value strony się powtarzają (169 obiektów → 100 różnych)
        q = parse.urlencode({"location_key": location, "limit": page, "offset": off, "sort": "popularity"})
        j = http_json(f"{cfg['api']}/list?{q}", limiter)
        res = j.get("result") or {}
        lst = res.get("list") or []
        seen = {o.get("key") for o in out}
        out += [o for o in lst if o.get("key") not in seen]
        off += page
        if not lst or off >= int(res.get("total_count") or 0):
            break
    return out


def _item(o, own_geo=None):
    geo = o.get("geo") or {}
    pos = (geo.get("latitude"), geo.get("longitude"))
    rs = o.get("review_summary") or {}
    it = {"key": o["key"], "name": o.get("name") or o["key"], "typ": o.get("accommodation_type"),
          "ocena": rs.get("rating"), "opinie": rs.get("count"), "lat": pos[0], "lon": pos[1],
          "url": o.get("url")}
    if own_geo and None not in pos and None not in own_geo:
        it["km"] = round(haversine_km(own_geo, pos), 2)
    return it


def cmd_obiekty(a):
    cfg = load_config()
    own = resolve(a.wlasny)
    if not own:
        raise SystemExit("Nie rozpoznano obiektu: wpisz nazwę z miejscowością albo link z Tripadvisora.")
    own = own[0]
    comps = [k for k in resolve(a.konkurenci) if k != own]
    location = own.split("-")[0]
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))
    lst = town_list(cfg, location, limiter)
    by = {o["key"]: o for o in lst}
    og = by.get(own, {}).get("geo") or {}
    own_geo = (og.get("latitude"), og.get("longitude"))
    names = {}
    for line in (a.nazwy or "").splitlines():          # ręczne nazwy: "klucz=Nazwa"
        if "=" in line:
            k, v = line.split("=", 1)
            names[k.strip()] = v.strip()

    def item(k, role):
        it = _item(by[k], own_geo) if k in by else {"key": k, "name": k}
        it["name"] = names.get(k) or it["name"]
        it["rola"] = role
        it["na_liscie"] = k in by
        return it

    out = {"miejscowosc": location, "wlasny": item(own, "own"),
           "konkurenci": [item(k, "competitor") for k in comps],
           "pobrano": date.today().isoformat()}
    if not comps and a.auto:
        # bez wskazanej konkurencji: najbliższe obiekty tego samego typu z opiniami (propozycja do potwierdzenia)
        typ = out["wlasny"].get("typ")
        cand = [_item(o, own_geo) for o in lst if o["key"] != own]
        cand = [c for c in cand if c.get("km") is not None and (not typ or c.get("typ") == typ)]
        cand.sort(key=lambda c: c["km"])
        out["konkurenci"] = [dict(c, rola="competitor", na_liscie=True, auto=True) for c in cand[:a.auto]]
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, "obiekty.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.lista:
        near = sorted((_item(o, own_geo) for o in lst), key=lambda c: (c.get("km") is None, c.get("km") or 0))
        json.dump(near, open(os.path.join(a.out, "okolica.json"), "w", encoding="utf-8"), ensure_ascii=False)
    log(f"{out['wlasny']['name']} ({own}), konkurenci: {len(out['konkurenci'])}, obiektów w miejscowości: {len(lst)}")
    if a.github_output:
        keys = [own] + [c["key"] for c in out["konkurenci"]]
        with open(a.github_output, "a", encoding="utf-8") as f:
            f.write(f"klucze={json.dumps(keys)}\n")
    if len(out["konkurenci"]) < 3:
        log("UWAGA: silnik cen potrzebuje co najmniej 3 konkurentów z ofertami; dodaj więcej obiektów.")


def plan(od, do, co, noce, osoby):
    d, out = od, []
    while d <= do:
        out += [(d, n, ad) for n in noce for ad in osoby]
        d += timedelta(days=co)
    return out


KROTKI_OKRES = 62           # do tylu dni przyjazdu skanujemy każdy dzień i więcej długości pobytu
ZESTAW_KROTKI = {2: [2, 3, 7], 4: [3, 7]}   # osoby: długości pobytu (szczegółowy raport dzień po dniu)
ZESTAW_SAM = {2: [1, 2, 3, 5, 7, 14], 4: [3, 7]}   # tryb „tylko mój obiekt”: jeden obiekt, więc więcej długości pobytu
WOLNE_POKOJE = [2, 4, 8]    # krótki okres: ile jednostek naraz (po 2 osoby, 3 noce) → ile apartamentów jest wolnych
WOLNE_NOCE = 3


def zestaw(od, do, co, noce, osoby, sam=False):
    """(co ile dni, {osoby: [noce]}). co="auto": krótki okres = każdy dzień i ZESTAW_KROTKI,
    długi (sezon) = co 2 dni, noce × osoby z parametrów."""
    if str(co) == "auto":
        if (do - od).days + 1 <= KROTKI_OKRES:
            return 1, {k: list(v) for k, v in (ZESTAW_SAM if sam else ZESTAW_KROTKI).items()}
        co = 2
    return int(co), {ad: list(noce) for ad in osoby}


SWIEZE_GODZIN = 24           # wyniki zapytań młodsze niż tyle godzin używamy ponownie (zamiast pytać Xotelo)


def teraz():
    return datetime.now(timezone.utc).replace(microsecond=0)


def czas_pliku(j):
    """Kiedy zebrano dane pliku skanu: pole czas (ISO, UTC) albo sama data skanu (północ UTC)."""
    try:
        if j.get("czas"):
            return datetime.fromisoformat(j["czas"].replace("Z", "+00:00"))
        return datetime.combine(date.fromisoformat(j["scanned"]), datetime.min.time(), timezone.utc)
    except (KeyError, TypeError, ValueError):
        return None


def pamiec(klucz, katalogi, godzin, now=None):
    """Świeże wyniki zapytań dla obiektu: z wcześniejszych analiz (katalog/*/skany/*.json) i z codziennego
    zbierania cen (data/obs/*.csv, tylko dzisiejsze). Zwraca {(check_in, noce, osoby, pokoje): (wiersz, czas)}.
    Błędy zapytań nie wchodzą do pamięci; nowszy wynik wygrywa."""
    now = now or teraz()
    granica = now - timedelta(hours=godzin)
    out = {}

    def dodaj(k, row, t):
        if t is None or t < granica or row[4] not in ("ok", "empty"):
            return
        if k not in out or out[k][1] < t:
            out[k] = (row, t)

    for kat in katalogi:
        for p in glob.glob(os.path.join(kat, "*", "skany", klucz + ".json")):
            try:
                j = json.load(open(p, encoding="utf-8"))
            except (OSError, ValueError):
                continue
            t = czas_pliku(j)
            for r in j.get("rows", []):
                r = list(r) + [1] * (9 - len(r))
                dodaj((r[1], int(r[2]), int(r[3]), int(r[8] or 1)), r, t)
    import csv
    dzis = now.date().isoformat()
    for p in glob.glob(os.path.join(ROOT, "data", "obs", "*.csv")):
        with open(p, encoding="utf-8") as f:
            for o in csv.DictReader(f):
                if o["hotel_key"] != klucz or o["obs_date"] != dzis:
                    continue
                r = [klucz, o["check_in"], int(o["nights"]), int(o["adults"]), o["status"],
                     float(o["best_eur"]) if o["best_eur"] else None, o["offers"], o["err"], 1]
                # codzienne zbieranie ma tylko datę: liczymy je jako zebrane o 6:00 czasu polskiego (5:00 UTC)
                dodaj((r[1], r[2], r[3], 1), r, datetime.fromisoformat(dzis + "T05:00:00+00:00"))
    return out


def cmd_skan(a):
    cfg = load_config()
    od, do = date.fromisoformat(a.od), date.fromisoformat(a.do)
    if do < od:
        raise SystemExit("Koniec okresu jest przed początkiem.")
    noce = sorted({int(x) for x in a.noce.split(",")})
    osoby = sorted({int(x) for x in a.osoby.split(",")})
    co, zs = zestaw(od, do, a.co, noce, osoby, sam=a.tryb == "sam")
    jobs = [j + (1,) for ad, nn in sorted(zs.items()) for j in plan(od, do, co, nn, [ad])]
    if str(a.co) == "auto" and co == 1:            # krótki okres: sonda wolnych apartamentów
        jobs += [(d, WOLNE_NOCE, 2 * r, r) for (d, _, _) in plan(od, do, 1, [WOLNE_NOCE], [2]) for r in WOLNE_POKOJE]
    jobs.sort()
    czesc, czesci = (int(x) for x in (a.czesc or "1/1").split("/"))
    if not 1 <= czesc <= czesci:
        raise SystemExit("--czesc ma postać i/n, np. 2/4")
    if len(jobs) > MAX_QUERIES:
        raise SystemExit(f"{len(jobs)} zapytań dla jednego obiektu to za dużo (limit {MAX_QUERIES}): skróć zakres "
                         "albo zwiększ odstęp dni")
    if czesci > 1:                           # równoległe części jednego obiektu: co n-te zapytanie (równe obciążenie)
        jobs = jobs[czesc - 1::czesci]
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))
    log(f"{a.klucz}{f' (część {czesc}/{czesci})' if czesci > 1 else ''}: {len(jobs)} zapytań ({od} – {do}, co {co} dni, osoby: noce {zs}"
        + (f", wolne apartamenty: {WOLNE_POKOJE})" if any(j[3] > 1 for j in jobs) else ")"))
    from concurrent.futures import ThreadPoolExecutor

    now = teraz()
    pam = pamiec(a.klucz, [x for x in (a.pamiec or "").split(",") if x], a.swieze, now) if a.swieze > 0 else {}
    stary = [now]

    def one(j):
        hit = pam.get((str(j[0]), j[1], j[2], j[3]))
        if hit:
            stary.append(hit[1])
            return list(hit[0][:8]) + [j[3]]
        r = fetch_rates(cfg, limiter, a.klucz, j[0], j[1], j[2], j[3])
        return [a.klucz, str(j[0]), j[1], j[2], r["status"], r["best_eur"], r["offers"], r["err"], j[3]]

    with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 6))) as ex:
        rows = list(ex.map(one, jobs))
    if len(stary) > 1:
        log(f"{a.klucz}: {len(stary) - 1} z {len(jobs)} wyników wzięte z danych z ostatnich {a.swieze:g} h")
    ok = sum(1 for r in rows if r[4] == "ok")
    err = sum(1 for r in rows if r[4] == "error")
    log(f"{a.klucz}: z ofertą {ok}, bez oferty {len(rows) - ok - err}, błędów {err}")
    os.makedirs(a.out, exist_ok=True)
    rid = f"demo-{a.id}-{a.klucz}" if a.id else f"demo-{a.klucz}"
    czas = min(stary)                       # najstarsze dane w pliku (ważne, gdy część wzięto z pamięci)
    json.dump({"id": rid, "from": a.od, "to": a.do, "scanned": str(date.today()),
               "czas": czas.isoformat().replace("+00:00", "Z"), "z_pamieci": len(stary) - 1,
               "fields": ["key", "check_in", "nights", "adults", "status", "best_eur", "offers", "err", "rooms"],
               "names": {}, "skipped": [], "rows": rows},
              open(os.path.join(a.out, a.klucz + (f"__{czesc}" if czesci > 1 else "") + ".json"), "w", encoding="utf-8"),
              ensure_ascii=False,
              separators=(",", ":"))
    if rows and err == len(rows):
        raise SystemExit(f"{a.klucz}: wszystkie zapytania nieudane")


PROBA_TERMINY = 4            # ile dni przyjazdu sprawdzamy w szybkiej próbie (rozłożone w okresie)
PROBA_NOCE = 3
PROBA_MAX = 25               # najwięcej obiektów w jednej próbie


def terminy_proby(od, do, n=PROBA_TERMINY):
    """n dni przyjazdu rozłożonych równo w okresie (przy krótkim okresie mniej)."""
    dni = (do - od).days + 1
    n = max(1, min(n, dni))
    return sorted({od + timedelta(days=round(i * (dni - 1) / max(1, n - 1))) for i in range(n)})


def cmd_proba(a):
    """Szybka próba przed analizą: którzy kandydaci mają już oferty na Booking.com w tym okresie i za ile.

    Wynik (JSON): {obiekty: {klucz: {terminy, ofert, cena}}}; cena = mediana ceny za noc (zł, 2 osoby, PROBA_NOCE nocy).
    Zapytań: liczba obiektów × PROBA_TERMINY (25 × 4 = 100)."""
    cfg = load_config()
    od, do = date.fromisoformat(a.od), date.fromisoformat(a.do)
    keys = list(dict.fromkeys(keys_from_text(a.klucze)))[:PROBA_MAX]
    if not keys:
        raise SystemExit("Brak obiektów do próby.")
    dates = terminy_proby(od, do)
    fx = a.fx
    if not fx:
        last = open(os.path.join(ROOT, "data", "fx.csv"), encoding="utf-8").read().strip().splitlines()[-1]
        fx = float(last.split(",")[1])
    limiter = Limiter(float(cfg.get("rate_limit_sec", 0.35)))
    jobs = [(k, d) for k in keys for d in dates]
    log(f"próba: {len(keys)} obiektów × {len(dates)} terminów = {len(jobs)} zapytań")
    from concurrent.futures import ThreadPoolExecutor

    def one(j):
        r = fetch_rates(cfg, limiter, j[0], j[1], PROBA_NOCE, 2, 1)
        ok = r["status"] == "ok" and r["best_eur"] and "Booking.com=" in (r["offers"] or "")
        return j[0], r["status"], float(r["best_eur"]) * fx if ok else None   # Xotelo podaje cenę za noc

    with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 6))) as ex:
        rows = list(ex.map(one, jobs))
    out = {}
    for k in keys:
        rr = [r for r in rows if r[0] == k]
        ceny = [r[2] for r in rr if r[2]]
        out[k] = {"terminy": sum(1 for r in rr if r[1] != "error"), "ofert": len(ceny),
                  "cena": round(_med(ceny)) if ceny else None}
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump({"od": a.od, "do": a.do, "noce": PROBA_NOCE, "osoby": 2, "dni": [str(d) for d in dates],
               "obiekty": out}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log(f"próba: z ofertami {sum(1 for v in out.values() if v['ofert'])} z {len(out)} obiektów")


def szczegoly(skany, ob, od, do, fx):
    """Ceny za noc (zł, Booking.com) dzień po dniu dla szczegółowego raportu na stronie.

    ceny[osoby][noce] = lista po dniach przyjazdu od `od`: liczba = cena za noc, 0 = zapytano i brak oferty,
    None = nie pytano. Xotelo podaje już cenę za noc (średnią z pobytu), więc nie dzielimy jej przez noce."""
    od_d, do_d = date.fromisoformat(od), date.fromisoformat(do)
    n = (do_d - od_d).days + 1
    names = {ob["wlasny"]["key"]: ob["wlasny"]["name"], **{c["key"]: c["name"] for c in ob["konkurenci"]}}
    order = [ob["wlasny"]["key"]] + [c["key"] for c in ob["konkurenci"]]
    by, sonda = {}, set()
    noce, osoby = set(), set()
    for p in skany:
        j = json.load(open(p, encoding="utf-8"))
        f = {k: i for i, k in enumerate(j["fields"])}
        for r in j["rows"]:
            k, ci, nn, ad = r[f["key"]], date.fromisoformat(r[f["check_in"]]), int(r[f["nights"]]), int(r[f["adults"]])
            rm = int(r[f["rooms"]] or 1) if "rooms" in f else 1
            i = (ci - od_d).days
            if not 0 <= i < n or r[f["status"]] == "error":
                continue
            jest = r[f["status"]] == "ok" and bool(r[f["best_eur"]]) and "Booking.com=" in (r[f["offers"]] or "")
            if rm > 1 or (nn == WOLNE_NOCE and ad == 2):
                # wolne apartamenty: najwięcej jednostek naraz z ofertą (0 = brak, 1 = jedna, 8 = 8 lub więcej)
                w = by.setdefault(k, {}).setdefault("_wolne", [None] * n)
                w[i] = max(w[i] or 0, rm if jest else 0)
            if rm > 1:
                sonda.add(k)
                continue
            noce.add(nn)
            osoby.add(ad)
            v = 0
            if r[f["status"]] == "ok" and r[f["best_eur"]] and "Booking.com=" in (r[f["offers"]] or ""):
                v = round(float(r[f["best_eur"]]) * fx)          # Xotelo podaje cenę za noc (nie za cały pobyt)
            by.setdefault(k, {}).setdefault(str(ad), {}).setdefault(str(nn), [None] * n)[i] = v
    obiekty = []
    for k in order:
        if k in by:
            ceny = {a: v for a, v in by[k].items() if a != "_wolne"}
            o = {"klucz": k, "nazwa": names.get(k, k), "wlasny": k == order[0], "ceny": ceny}
            if k in sonda:                       # wolne apartamenty tylko, gdy pytaliśmy o kilka jednostek naraz
                # sonda działa na pobycie WOLNE_NOCE: gdy tego dnia nie ma oferty nawet na 1 apartament (np. minimalny
                # pobyt 7 nocy), liczba wolnych jest nieznana, a nie zero
                baza = ceny.get("2", {}).get(str(WOLNE_NOCE)) or [None] * n
                w = [x if baza[i] else None for i, x in enumerate(by[k]["_wolne"])]
                if any(x is not None for x in w):
                    o["wolne"] = w
            obiekty.append(o)
    return {"od": od, "do": do, "dni": n, "noce": sorted(noce), "osoby": sorted(osoby), "obiekty": obiekty}


def podsumowanie_sam(ob, od, do, sz):
    """Podsumowanie analizy bez konkurencji: najważniejsze liczby o własnym obiekcie (2 osoby)."""
    o = sz["obiekty"][0] if sz["obiekty"] else {"ceny": {}}
    c2 = o["ceny"].get("2", {})
    n = sz["dni"]
    zdania, z_oferta = [], 0
    for nn in sorted(int(x) for x in c2):
        v = [x for x in c2[str(nn)] if x]
        z_oferta = max(z_oferta, len(v))
    minp = next((int(nn) for nn in sorted(c2, key=int) if sum(1 for x in c2[nn] if x) >= 3), None)
    # pobyt do podsumowania: 2 noce (najczęstszy krótki pobyt), a gdy na 2 noce prawie nie ma ofert, najkrótszy z ofertą
    nn = 2 if sum(1 for x in c2.get("2", []) if x) >= 3 else minp
    ref = c2.get(str(nn)) if nn else None
    if ref:
        v = sorted(x for x in ref if x)
        if v:
            d0 = date.fromisoformat(sz["od"])
            mies = {}                        # mediana osobno w każdym miesiącu (zasada: przełom miesięcy liczymy osobno)
            for i, x in enumerate(ref):
                if x:
                    mies.setdefault((d0 + timedelta(days=i)).month, []).append(x)
            typ = [(m, round(sum(xs) / len(xs))) for m, xs in sorted(mies.items(), key=lambda t: (t[0] < d0.month, t[0]))]
            txt = f"{typ[0][1]} zł" if len(typ) == 1 else ", ".join(f"w {MLOC[m - 1]} {c} zł" for m, c in typ)
            zdania.append(f"Przy pobycie {POBYT.get(nn, f'{nn}-nocnym')} dla 2 osób średnia cena za noc to {txt} "
                          f"(od {v[0]} do {v[-1]} zł, oferta w {len(v)} z {n} dni).")
    if minp:
        zdania.append(f"Najkrótszy pobyt, który da się zarezerwować na Booking.com: {minp} "
                      f"{_ile(minp, 'noc', 'noce', 'nocy')}.")
    if not z_oferta:
        zdania.append("W tym okresie nie widać ofert obiektu na Booking.com. Najczęściej sprzedaż nie jest jeszcze otwarta "
                      "albo terminy są zamknięte.")
    return {"tryb": "sam", "obiekt": ob["wlasny"]["name"], "od": od, "do": do, "skan": str(date.today()),
            "konkurenci": 0, "aktywni": [], "miesiace": [], "zdania": zdania, "szczegoly": sz}


def town_file(ob, path, kalendarz=True):
    """Plik miejscowości dla sygnałów popytu: gotowy z portier/miejsca, gdy jest, inaczej ogólny dla Polski."""
    from portier.sygnaly import miejsce
    loc = ob["miejscowosc"]
    for p in glob.glob(os.path.join(ROOT, "portier", "miejsca", "*.yml")):
        t = yaml.safe_load(open(p, encoding="utf-8"))
        if loc in (t.get("xotelo_location"), ) or t.get("id") == "jastarnia" and loc == "g815488":
            return p
    w = ob["wlasny"]
    if w.get("lat") is None or not kalendarz:
        return None
    base = miejsce.load("jastarnia")
    town = {"id": f"demo-{loc}", "name": w.get("name"), "country": "PL", "timezone": "Europe/Warsaw",
            "lat": w["lat"], "lon": w["lon"], "guests": {"PL": 1.0},
            "calendar": {k: v for k, v in base.get("calendar", {}).items()}, "events": []}
    yaml.safe_dump(town, open(path, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
    return path


MLOC = ["styczniu", "lutym", "marcu", "kwietniu", "maju", "czerwcu", "lipcu", "sierpniu", "wrześniu",
        "październiku", "listopadzie", "grudniu"]
MIES = ["styczeń", "luty", "marzec", "kwiecień", "maj", "czerwiec", "lipiec", "sierpień", "wrzesień",
        "październik", "listopad", "grudzień"]


POBYT = {1: "jednonocnym", 2: "dwunocnym", 3: "trzynocnym", 7: "tygodniowym", 14: "dwutygodniowym"}


def _med(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def _w(loc):
    return ("We " if loc.startswith(("wrz", "wt")) else "W ") + loc


def _ile(n, one, few, many):
    return one if n == 1 else few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many


def summary(res, ob, od, do, profile="zrownowazony", poz=None):
    """Najważniejsze liczby i zdania do strony wyniku (bez otwierania pełnego raportu).

    Pozycja cenowa (portier.pozycja, strategia 2026-12-05): ten sam dzień przyjazdu, długość pobytu jak
    minimalny pobyt obiektu, osobno 2 i 4 osoby, mediana z co najmniej 3 konkurentów, miesiąc tylko przy
    n >= 3 dniach. Do zdania bierzemy 4 osoby, gdy są: cena apartamentu zwykle nie zależy od liczby osób,
    a konkurencja dla 2 osób pokazuje mniejsze lokale. Propozycja cen: noce w sprzedaży z silnika."""
    from portier.pricing import apply_profile
    names = {c["key"]: c["name"] for c in ob["konkurenci"]}
    out = {"obiekt": ob["wlasny"]["name"], "od": od, "do": do, "skan": res.get("scanned"), "profil": profile,
           "konkurenci": len(ob["konkurenci"]), "aktywni": [names.get(k, k) for k in res.get("active", [])],
           "sprzedaz": res.get("open"), "miesiace": [], "zdania": []}
    rec = {}
    for n in res.get("nights", []):
        if n.get("closed") or not n.get("current_pln") or n.get("current_src") != "booking":
            continue
        new, _, _ = apply_profile(n, profile)
        rec.setdefault(n["date"][:7], []).append((n["current_pln"], new))
    pm = {f"{od[:4]}-{r['miesiac']:02d}": r for r in (poz or {}).get("miesiace", [])}
    for m in sorted(set(rec) | set(pm)):
        rows, p = rec.get(m, []), pm.get(m, {})
        mi = int(m[5:]) - 1
        x = {"miesiac": m, "nazwa": MIES[mi], "w_miesiacu": MLOC[mi], "nocy": len(rows),
             "cena": round(_med([r[0] for r in rows])) if rows else None,
             "propozycja": round(_med([r[1] for r in rows])) if rows else None,
             # zmiana liczy się od 3% (samo zaokrąglenie do 10 zł to nie propozycja zmiany)
             "w_gore": sum(1 for r in rows if r[1] >= r[0] * 1.03), "w_dol": sum(1 for r in rows if r[1] <= r[0] * 0.97),
             "noce_pobytu": p.get("noce")}
        for ad in (2, 4):
            q = p.get(f"os{ad}")
            if q:
                x[f"os{ad}"] = {"ty": q["ty_pln"], "rynek": q["rynek_pln"], "pozycja_proc": round(100 * q["pozycja"]),
                                "dni": q["dni"], "obiekty": q["obiekty"]}
        out["miesiace"].append(x)
    for x in out["miesiace"]:
        q, ad = (x.get("os4"), 4) if x.get("os4") else (x.get("os2"), 2)
        parts = []
        if q:
            pp = q["pozycja_proc"]
            nn = x["noce_pobytu"]
            kto = f"przy pobycie {POBYT.get(nn, f'{nn}-nocnym')} dla {ad} osób"
            if abs(pp) < 5:
                parts.append(f"{_w(x['w_miesiacu'])} {kto} Twoja cena jest na poziomie konkurencji")
            else:
                parts.append(f"{_w(x['w_miesiacu'])} {kto} masz o {abs(pp)}% {'drożej' if pp > 0 else 'taniej'} "
                             "niż typowa konkurencja")
            parts[-1] += f" ({q['ty']} zł wobec {q['rynek']} zł za noc, porównanie z {q['dni']} dni)."
        up, dn = x["w_gore"], x["w_dol"]
        if up or dn:
            r = []
            if up:
                r.append(f"podnieść cenę w {up} {_ile(up, 'nocy', 'nocach', 'nocach')}")
            if dn:
                r.append(f"obniżyć w {dn} {_ile(dn, 'nocy', 'nocach', 'nocach')}" if up else
                         f"obniżyć cenę w {dn} {_ile(dn, 'nocy', 'nocach', 'nocach')}")
            t = "Proponujemy " + " i ".join(r) + "."
            parts.append(t if parts else f"{_w(x['w_miesiacu'])}: {t[0].lower()}{t[1:]}")
        if parts:
            out["zdania"].append(" ".join(parts))
    if len(res.get("active", [])) < 3:
        out["zdania"].append("Za mało konkurencji z cenami na ten okres (potrzebne są co najmniej 3 obiekty), "
                             "dlatego propozycja cen jest niepełna. Warto dodać więcej obiektów z okolicy.")
    return out


def scal_czesci(folder):
    """Pliki części skanu (<klucz>__<i>.json) łączy w jeden plik obiektu (<klucz>.json)."""
    grupy = {}
    for p in sorted(glob.glob(os.path.join(folder, "*__*.json"))):
        grupy.setdefault(os.path.basename(p).split("__")[0], []).append(p)
    for klucz, pliki in grupy.items():
        js = [json.load(open(p, encoding="utf-8")) for p in pliki]
        out = dict(js[0])
        out["rows"] = sorted((r for j in js for r in j["rows"]), key=lambda r: (r[1], r[3], r[2], r[8] if len(r) > 8 else 1))
        czasy = [j["czas"] for j in js if j.get("czas")]
        if czasy:
            out["czas"] = min(czasy)
        out["z_pamieci"] = sum(j.get("z_pamieci", 0) for j in js)
        json.dump(out, open(os.path.join(folder, klucz + ".json"), "w", encoding="utf-8"), ensure_ascii=False,
                  separators=(",", ":"))
        for p in pliki:
            os.remove(p)


def cmd_raport(a):
    d = os.path.abspath(a.dir)
    ob = json.load(open(os.path.join(d, "obiekty.json"), encoding="utf-8"))
    tmp = os.path.join(d, "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    root, data = os.path.join(tmp, "root"), os.path.join(tmp, "dane")
    os.makedirs(os.path.join(root, "data", "monthscan"))
    scal_czesci(a.skany or os.path.join(d, "skany"))
    skany = sorted(glob.glob(os.path.join(a.skany or os.path.join(d, "skany"), "*.json")))
    if not skany:
        raise SystemExit("Brak plików skanu.")
    czasy = [t for t in (czas_pliku(json.load(open(p, encoding="utf-8"))) for p in skany) if t]
    czas = min(czasy).isoformat().replace("+00:00", "Z") if czasy else None
    if not ob["konkurenci"]:                 # tryb „tylko mój obiekt”: bez silnika cen, tylko dane obiektu
        fx = a.fx or float(open(os.path.join(ROOT, "data", "fx.csv"), encoding="utf-8").read().strip().splitlines()[-1].split(",")[1])
        sz = szczegoly(skany, ob, a.od, a.do, fx)
        json.dump(dict(podsumowanie_sam(ob, a.od, a.do, sz), czas=czas), open(os.path.join(d, "podsumowanie.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))
        shutil.rmtree(tmp, ignore_errors=True)
        log("gotowe (tylko własny obiekt)")
        return
    for p in skany:
        shutil.copy(p, os.path.join(root, "data", "monthscan", os.path.basename(p)))
    shutil.copy(os.path.join(ROOT, "data", "fx.csv"), os.path.join(root, "data", "fx.csv"))
    props = [{"name": ob["wlasny"]["name"], "key": ob["wlasny"]["key"], "role": "own"}] + \
            [{"name": c["name"], "key": c["key"], "role": "competitor"} for c in ob["konkurenci"]]
    cfg_path = os.path.join(root, "config.yml")
    yaml.safe_dump({"properties": props}, open(cfg_path, "w", encoding="utf-8"), allow_unicode=True)
    cid = a.id or "demo"
    py = sys.executable
    env = dict(os.environ, PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""))
    subprocess.run([py, "-m", "portier", "build", "--staylyzer", root, "--data", data, "--client", cid],
                   check=True, cwd=ROOT, env=env)
    # kalendarz dni wolnych (wspólny dla Polski) z magazynu danych, jeśli jest
    kal = os.path.join(a.magazyn, "warehouse", "kalendarz") if a.magazyn else None
    if kal and os.path.isdir(kal):
        shutil.copytree(kal, os.path.join(data, "warehouse", "kalendarz"))
    town = town_file(ob, os.path.join(tmp, "miejsce.yml"), kalendarz=bool(kal and os.path.isdir(kal)))
    w = ob["wlasny"]
    client = {"client_id": cid, "demo": True, "name": w["name"], "name_short": w["name"],
              "season": {"from": a.od, "to": a.do},
              "compset": {"own": w["key"], "benchmark": keys_from_text(a.odniesienie or ""),
                          "konkurencja_wlasciciela": [c["key"] for c in ob["konkurenci"]]},
              "pricing": {"profile": a.profil}}
    if town:
        client["town"] = town
    kpath = os.path.join(d, "klient.yml")
    yaml.safe_dump(client, open(kpath, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
    fx = a.fx
    if not fx:
        last = open(os.path.join(ROOT, "data", "fx.csv"), encoding="utf-8").read().strip().splitlines()[-1]
        fx = float(last.split(",")[1])
    cmd = [py, "-m", "portier.report", "--data", data, "--config", cfg_path, "--client", kpath,
           "--refs", "ref LIKE 'demo-%'", "--fx", str(fx), "--out", os.path.join(d, "raport.html"),
           "--json", os.path.join(d, "wynik.json")]
    subprocess.run(cmd, check=True, cwd=ROOT, env=env)
    res = json.load(open(os.path.join(d, "wynik.json"), encoding="utf-8"))
    if town and town.startswith(tmp):
        client.pop("town", None)          # tymczasowy plik miejscowości nie zostaje w wyniku
        yaml.safe_dump(client, open(kpath, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
    from portier import warehouse
    from portier.pozycja import pozycja
    from portier.pricing import latest
    con = warehouse.connect(data)
    rows = latest(con, "ref LIKE 'demo-%'")
    comp_keys = [c["key"] for c in ob["konkurenci"] if c["key"] not in client["compset"]["benchmark"]]
    poz = pozycja(rows, w["key"], comp_keys, None, fx)
    con.close()
    out = summary(res, ob, a.od, a.do, a.profil, poz)
    out["szczegoly"] = szczegoly(skany, ob, a.od, a.do, fx)
    out["czas"] = czas
    json.dump(out, open(os.path.join(d, "podsumowanie.json"), "w", encoding="utf-8"), ensure_ascii=False,
              separators=(",", ":"))
    if not a.zostaw:
        shutil.rmtree(tmp, ignore_errors=True)
    log(f"gotowe: {os.path.join(d, 'raport.html')}")


def cmd_indeks(a):
    """analizy/indeks.json: lista gotowych analiz (obiekt, konkurencja, okres, tryb, czas danych), najnowsze
    pierwsze. Pośrednik szuka w niej świeżego wyniku, żeby pokazać go od razu zamiast skanować od nowa."""
    out = []
    for p in glob.glob(os.path.join(a.dir, "*", "podsumowanie.json")):
        d = os.path.dirname(p)
        try:
            pods = json.load(open(p, encoding="utf-8"))
            ob = json.load(open(os.path.join(d, "obiekty.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        czas = pods.get("czas")
        if not czas:
            ts = [t for t in (czas_pliku(json.load(open(f, encoding="utf-8")))
                              for f in glob.glob(os.path.join(d, "skany", "*.json"))) if t]
            czas = min(ts).isoformat().replace("+00:00", "Z") if ts else None
        if not czas:
            continue
        out.append({"id": os.path.basename(d), "obiekt": ob["wlasny"]["key"],
                    "konkurenci": sorted(c["key"] for c in ob.get("konkurenci", [])),
                    "od": pods.get("od"), "do": pods.get("do"), "tryb": pods.get("tryb") or "", "czas": czas})
    out.sort(key=lambda x: x["czas"], reverse=True)
    json.dump(out, open(os.path.join(a.dir, "indeks.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    log(f"indeks analiz: {len(out)}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m staylyzer.analiza")
    sub = ap.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("obiekty")
    o.add_argument("--wlasny", required=True, help="nazwa z miejscowością, link z Tripadvisora albo klucz g…-d…")
    o.add_argument("--konkurenci", default="", help="linki, klucze albo nazwy (nazwy oddzielone ; lub nową linią)")
    o.add_argument("--nazwy", default="", help="opcjonalnie linie klucz=Nazwa")
    o.add_argument("--auto", type=int, default=0, help="bez konkurencji: weź N najbliższych obiektów tego typu")
    o.add_argument("--lista", action="store_true", help="zapisz też okolica.json (wszystkie obiekty miejscowości)")
    o.add_argument("--out", required=True)
    o.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    s = sub.add_parser("skan")
    s.add_argument("--klucz", required=True)
    s.add_argument("--id", default="")
    r = sub.add_parser("raport")
    r.add_argument("--dir", required=True)
    r.add_argument("--skany", help="folder plików skanu (domyślnie DIR/skany)")
    r.add_argument("--id", default="")
    r.add_argument("--magazyn", help="folder danych z tabelą kalendarz (np. ../dane)")
    r.add_argument("--odniesienie", default="", help="klucze hoteli: tylko punkt odniesienia, poza medianą rynku")
    r.add_argument("--profil", default="zrownowazony", choices=["lagodny", "zrownowazony", "agresywny"])
    r.add_argument("--fx", type=float)
    r.add_argument("--zostaw", action="store_true", help="nie usuwaj folderu tymczasowego (diagnostyka)")
    for x in (s, r):
        x.add_argument("--od", required=True)
        x.add_argument("--do", required=True)
    s.add_argument("--co", default="2", help="co ile dni przyjazdu (1 = każdy dzień); auto = każdy dzień "
                   f"i więcej długości pobytu do {KROTKI_OKRES} dni, dłużej co 2 dni")
    s.add_argument("--noce", default="3,7")
    s.add_argument("--osoby", default="2,4")
    s.add_argument("--tryb", default="", help="sam = analiza tylko własnego obiektu (więcej długości pobytu)")
    s.add_argument("--out", required=True)
    s.add_argument("--czesc", default="1/1", help="i/n: tylko i-ta z n równoległych części zapytań (szybciej)")
    s.add_argument("--pamiec", default="", help="foldery wcześniejszych analiz (np. ../dane/analizy), po przecinku")
    s.add_argument("--swieze", type=float, default=0,
                   help=f"użyj wyników zapytań młodszych niż tyle godzin (0 = pytaj o wszystko; zwykle {SWIEZE_GODZIN})")
    ix = sub.add_parser("indeks")
    ix.add_argument("--dir", required=True, help="folder analiz (np. ../dane/analizy)")
    pr = sub.add_parser("proba")
    pr.add_argument("--klucze", required=True, help="klucze albo linki (pierwszy = własny obiekt)")
    pr.add_argument("--od", required=True)
    pr.add_argument("--do", required=True)
    pr.add_argument("--fx", type=float)
    pr.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    {"obiekty": cmd_obiekty, "skan": cmd_skan, "raport": cmd_raport, "proba": cmd_proba,
     "indeks": cmd_indeks}[a.cmd](a)


if __name__ == "__main__":
    main()
