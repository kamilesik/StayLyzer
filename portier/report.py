"""Raport „Propozycja cen” (HTML, jeden plik) z silnika portier.pricing.

Przykład:
  python -m portier.report --data ../smartportier-dane --out ceny.html \
      --season 2027-04-15:2027-10-15 --fx 4.449 --refs "ref LIKE 'nowy-%'"

Strona nie ma zależności zewnętrznych: dane są wklejone do pliku jako JSON, a przełącznik
profilu przelicza ceny w przeglądarce tą samą formułą co apply_profile().
"""
import argparse
import json
from datetime import date
from pathlib import Path

import yaml

from . import warehouse
from .pricing import EVENTS_2027, PROFILES, build

ROOT = Path(__file__).resolve().parent
OWN = "g815488-d15847702"
BENCH = ["g815488-d617599", "g815488-d4508810"]


def names_from_config(path):
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {p["key"]: p["name"] for p in cfg.get("properties", []) if p.get("key")}


def notes(res, n_obs):
    active = len(res["active"])
    op = res.get("open")
    rel = res.get("own_rel_market")
    out = [
        ("Skąd jest cena obecna",
         "To cena mikroKlimatu na Booking.com dla 2 osób, za noc, z dnia skanu. Booking podaje cenę całego "
         "pobytu, więc cenę każdej nocy odtwarzamy z pobytów 7-nocnych. Gdy noc nie jest w sprzedaży, "
         "podajemy cenę na otwarcie: medianę rynku tej nocy razy typową relację mikroKlimatu do rynku"
         + (f" ({rel:.2f})." if rel else ".")),
        ("Jak liczymy propozycję",
         "Propozycja = cena obecna × (1 + suma sygnałów × siła profilu), z limitem największej zmiany "
         "i zaokrągleniem do 10 zł. Każdy sygnał ma swój procent i zdanie uzasadnienia (kliknij noc)."),
        ("Na czym to stoi", [
            f"{n_obs:,} odczytów cen z tego skanu".replace(",", " "),
            f"{active} obiektów konkurencji z cenami na co najmniej 20 nocy",
            (f"mikroKlimat ma dziś w sprzedaży noce {op[0]} – {op[1]}" if op else "mikroKlimat nie ma dziś nocy w sprzedaży"),
            "kurs EUR z NBP z dnia przygotowania raportu",
        ]),
        ("Czego jeszcze nie wiemy", [
            "„Brak oferty” u konkurenta nie znaczy „zajęte”: może mieć zamknięty kalendarz albo minimalny pobyt.",
            "Nie znamy jeszcze kalendarza wszystkich 9 apartamentów. Po podpięciu iCal sygnał „tempo” przejdzie na prawdziwe obłożenie.",
            "Ceny dotyczą Apartamentu 1 na Booking.com. Ceny innych typów (4, 5, 6 osób) przesuwamy tym samym procentem.",
            "Termin Salt Wave 2027 nie jest jeszcze ogłoszony; to założenie z poprzednich lat.",
            "Pogoda dojdzie w kwietniu (prognozy na sezon z wyprzedzeniem nie mają sensu).",
        ]),
    ]
    return out


def render(res, names, out, n_obs):
    tpl = (ROOT / "templates" / "ceny.html").read_text(encoding="utf-8")
    data = {
        "profiles": PROFILES,
        "nights": res["nights"],
        "names": names,
        "events": [{"from": s, "to": e, "pct": x, "name": n} for s, e, x, n in EVENTS_2027],
        "notes": notes(res, n_obs),
        "footer": f"SmartPortier · Doradca cen, prototyp · przygotowano {date.today().isoformat()}. "
                  "Propozycja jest wskazówką: ostateczną cenę ustala właściciel.",
        "scanned": res["scanned"],
        "fx": res["fx"],
    }
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    Path(out).write_text(tpl.replace("__DATA__", js), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.report")
    ap.add_argument("--data", required=True, help="folder magazynu (PORTIER_DATA)")
    ap.add_argument("--config", default=str(ROOT.parent / "config.yml"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--season", default="2027-04-15:2027-10-15")
    ap.add_argument("--fx", type=float, required=True, help="kurs EUR/PLN")
    ap.add_argument("--refs", default="ref LIKE 'nowy-%'")
    ap.add_argument("--json", help="zapisz też surowy wynik silnika")
    a = ap.parse_args(argv)
    names = names_from_config(a.config)
    comps = [k for k in names if k != OWN and k not in BENCH]
    con = warehouse.connect(a.data)
    s, e = (date.fromisoformat(x) for x in a.season.split(":"))
    res = build(con, OWN, comps, BENCH, (s, e), a.fx, refs_like=a.refs)
    n_obs = con.execute(f"SELECT count(*) FROM rate_obs WHERE origin='monthscan' AND ({a.refs})").fetchone()[0]
    render(res, names, a.out, n_obs)
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"zapisano {a.out}: {len(res['nights'])} nocy, aktywnych konkurentów {len(res['active'])}")


if __name__ == "__main__":
    main()
