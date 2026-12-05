"""Miesięczna kontrola ręczna ceny rynku (strategia cen 2026-12-05).

Losuje 5 nocy x 3 konkurentów z najnowszych danych (Booking.com, 1 lokal) i zapisuje listę do sprawdzenia:
dla każdej pozycji link do obiektu na Booking.com (z karty klienta), daty, liczba osób i cena z naszego
systemu. Osoba sprawdzająca wpisuje cenę widoczną na Booking.com. Różnica ponad 5% oznacza błąd do
wyjaśnienia, zanim silnik zmieni kolejne ceny.

  python -m portier.kontrola --data ../smartportier-dane --client ../smartportier-dane/clients/mikroklimat.yml \
      --fx 4.25 --out ../smartportier-dane/kontrola/2027-01.md
"""
import argparse
import random
from datetime import date, timedelta
from pathlib import Path

import yaml

from . import warehouse
from .pricing import latest

MIES = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września",
        "października", "listopada", "grudnia"]


def pl(d):
    return f"{d.day} {MIES[d.month - 1]} {d.year}"


def probka(rows, comps, nights=5, per_night=3, seed=None, today=None):
    """rows z pricing.latest. Noce z ofertą co najmniej 3 konkurentów, przyjazd w przyszłości."""
    rnd = random.Random(seed)
    today = today or date.today()
    by = {}
    for hk, ci, L, ad, rm, st, p, *_ in rows:
        if hk in comps and rm == 1 and st == "ok" and p and ci > today:
            by.setdefault((ci, L, ad), []).append((hk, p))
    keys = [k for k, v in by.items() if len(v) >= 3]
    out = []
    for k in rnd.sample(sorted(keys), min(nights, len(keys))):
        for hk, p in rnd.sample(sorted(by[k]), per_night):
            out.append({"klucz": hk, "przyjazd": k[0], "noce": k[1], "osoby": k[2], "cena_eur": p})
    return out


def render(items, names, links, fx, when):
    lines = [f"# Kontrola ceny rynku, {pl(when)}", "",
             "Dla każdego wiersza otwórz obiekt na Booking.com, wpisz te same daty i liczbę osób, a w kolumnie "
             "„Booking.com” wpisz najniższą cenę całego pobytu podzieloną przez liczbę nocy. Różnica ponad 5% "
             "oznacza błąd do wyjaśnienia.", "",
             "| Obiekt | Przyjazd | Noce | Osoby | Nasz system (zł za noc) | Booking.com (zł za noc) | Różnica |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for it in items:
        name = names.get(it["klucz"], it["klucz"])
        link = links.get(it["klucz"])
        nm = f"[{name}]({link})" if link else name
        lines.append(f"| {nm} | {pl(it['przyjazd'])} | {it['noce']} | {it['osoby']} | {round(it['cena_eur'] * fx)} |  |  |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.kontrola")
    ap.add_argument("--data", required=True)
    ap.add_argument("--client", required=True)
    ap.add_argument("--config", default=str(Path(__file__).resolve().parents[1] / "config.yml"))
    ap.add_argument("--fx", type=float, required=True)
    ap.add_argument("--refs", default="ref LIKE 'nowy-%'")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    client = yaml.safe_load(Path(a.client).read_text(encoding="utf-8"))
    cs = client.get("compset", {})
    props = yaml.safe_load(Path(a.config).read_text(encoding="utf-8")).get("properties", [])
    names = {p["key"]: p["name"] for p in props if p.get("key")}
    bench = set(cs.get("benchmark", []))
    comps = {k for k in names if k != cs.get("own") and k not in bench and k not in set(cs.get("wyklucz", []))}
    rows = latest(warehouse.connect(a.data), a.refs)
    items = probka(rows, comps)
    links = cs.get("linki_booking", {}) or {}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(render(items, names, links, a.fx, date.today()), encoding="utf-8")
    print(f"zapisano {a.out}: {len(items)} pozycji")


if __name__ == "__main__":
    main()
