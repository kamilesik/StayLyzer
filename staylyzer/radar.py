#!/usr/bin/env python3
"""Radar nowych ofert (strategia cen 2026-12-05, etap 1).

Raz w tygodniu sprawdza kandydatów z katalogu miejscowości, których jeszcze nie monitorujemy: jedno zapytanie
na obiekt (pobyt i liczba osób z sekcji radar w config.yml). Gdy kandydat zaczyna sprzedawać sezon na
Booking.com, trafia do listy „nowe” z ceną; to sygnał, żeby rozważyć dodanie go do konkurencji.

Kandydat: ten sam typ obiektu co klient (lista typów Tripadvisor w config.yml), w promieniu od obiektu
klienta, nie hotel, nie kemping. Brak oferty to nie rezerwacja: obiekt mógł jeszcze nie otworzyć sprzedaży.

Wynik: data/radar/<data>.json + data/radar/najnowszy.md (lista do przeczytania).
Uruchomienie: python -m staylyzer.radar [--limit N]
"""
import argparse
import json
import math
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from staylyzer.collector import DATA, Limiter, fetch_rates, load_config, log

OUT = os.path.join(DATA, "radar")


def dist_m(a, b):
    la = math.radians(a["latitude"])
    return 6371000 * math.hypot(math.radians(b["latitude"] - a["latitude"]),
                                math.radians(b["longitude"] - a["longitude"]) * math.cos(la))


def candidates(cfg, katalog):
    rc = cfg["radar"]
    known = {p.get("key") for p in cfg["properties"]} | set(rc.get("pomin", [])) | {rc["own"]}
    own = next((x for x in katalog if x["key"] == rc["own"]), None)
    if not own or not own.get("geo"):
        raise SystemExit(f"Brak obiektu klienta {rc['own']} z położeniem w katalogu")
    typy = set(rc["typy"])
    out = []
    for x in katalog:
        if x["key"] in known or not x.get("geo") or (x.get("accommodation_type") or "") not in typy:
            continue
        d = dist_m(own["geo"], x["geo"])
        if d <= rc.get("promien_m", 2500):
            out.append({"key": x["key"], "name": x["name"], "typ": x.get("accommodation_type"), "odleglosc_m": round(d)})
    return sorted(out, key=lambda c: c["odleglosc_m"])


def previous(today):
    """Ostatni wcześniejszy wynik (ponowny przebieg tego samego dnia porównujemy z poprzednim tygodniem)."""
    if not os.path.isdir(OUT):
        return {}
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".json") and f < f"{today.isoformat()}.json")
    if not files:
        return {}
    prev = json.load(open(os.path.join(OUT, files[-1]), encoding="utf-8"))
    return {c["key"]: c for c in prev.get("kandydaci", [])}


MIES = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września",
        "października", "listopada", "grudnia"]


def pl_date(iso):
    d = date.fromisoformat(iso)
    return f"{d.day} {MIES[d.month - 1]} {d.year}"


def render_md(res):
    sprzed = [c for c in res["kandydaci"] if c.get("cena_eur")]
    nowe = [c for c in sprzed if c.get("nowy")]
    lines = [f"# Radar nowych ofert, {pl_date(res['data'])}", "",
             f"Sprawdzono {len(res['kandydaci'])} obiektów (pobyt {res['noce']} nocy od {pl_date(res['przyjazd'])}, "
             f"{res['osoby']} osoby, Booking.com). Ofertę ma {len(sprzed)}, w tym nowych od ostatniego sprawdzenia: {len(nowe)}.", ""]
    if sprzed:
        lines += ["| Obiekt | Typ | Odległość | Cena za noc (EUR) | Nowy |", "| --- | --- | --- | --- | --- |"]
        lines += [f"| {c['name']} | {c['typ']} | {c['odleglosc_m']} m | {round(c['cena_eur'])} | {'tak' if c.get('nowy') else ''} |"
                  for c in sprzed]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m staylyzer.radar")
    ap.add_argument("--limit", type=int, default=0, help="najwyżej tylu kandydatów (0 = wszyscy)")
    a = ap.parse_args(argv)
    cfg = load_config()
    rc = cfg["radar"]
    katalog = json.load(open(rc["katalog"], encoding="utf-8"))["list"]
    cands = candidates(cfg, katalog)
    if a.limit:
        cands = cands[:a.limit]
    log(f"radar: {len(cands)} kandydatów")
    lim = Limiter(cfg.get("rate_limit_sec", 0.35))
    ci = date.fromisoformat(str(rc["przyjazd"]))

    def one(c):
        r = fetch_rates(cfg, lim, c["key"], ci, rc["noce"], rc["osoby"])
        c = dict(c, status=r["status"], cena_eur=r["best_eur"] if r["status"] == "ok" else None, oferty=r["offers"])
        return c

    with ThreadPoolExecutor(cfg.get("workers", 6)) as ex:
        res = list(ex.map(one, cands))
    prev = previous(date.today())
    for c in res:
        c["nowy"] = bool(c["cena_eur"]) and not (prev.get(c["key"]) or {}).get("cena_eur")
    out = {"data": date.today().isoformat(), "przyjazd": ci.isoformat(), "noce": rc["noce"], "osoby": rc["osoby"],
           "zapytania": len(res), "bledy": sum(c["status"] == "error" for c in res), "kandydaci": res}
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, f"{out['data']}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(OUT, "najnowszy.md"), "w", encoding="utf-8").write(render_md(out))
    log(f"radar: {out['zapytania']} zapytań, błędów {out['bledy']}, z ofertą {sum(bool(c['cena_eur']) for c in res)}, "
        f"nowych {sum(c['nowy'] for c in res)}")


if __name__ == "__main__":
    main()
