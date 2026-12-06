"""Raport „Propozycja cen” (HTML, jeden plik) z silnika portier.pricing.

Przykład:
  python -m portier.report --data ../smartportier-dane --out ceny.html \
      --season 2027-04-15:2027-10-15 --fx 4.449 --refs "ref LIKE 'nowy-%'"

Strona nie ma zależności zewnętrznych: dane są wklejone do pliku jako JSON. Propozycję każdej nocy dla każdego
poziomu liczy Python (portier.ustawienia.wycena, ze składnikami z pliku klienta), a przełącznik poziomu
w przeglądarce tylko wybiera gotowy wynik.
"""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import yaml

from . import ustawienia as ust_mod
from . import warehouse
import statistics

from .cennik import alerts, digest_md, price_list
from .pozycja import pozycja
from .pricing import EVENTS_2027, PROFILES, build, daterange, latest, limits, nightly_from_stays

ROOT = Path(__file__).resolve().parent
OWN = "g815488-d15847702"
BENCH = ["g815488-d617599", "g815488-d4508810"]


def names_from_config(path):
    cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return {p["key"]: p["name"] for p in cfg.get("properties", []) if p.get("key")}

MN = ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"]
MNF = ["Styczeń", "Luty", "Marzec", "Kwiecień", "Maj", "Czerwiec", "Lipiec", "Sierpień", "Wrzesień",
       "Październik", "Listopad", "Grudzień"]
MLOC = ["styczniu", "lutym", "marcu", "kwietniu", "maju", "czerwcu", "lipcu", "sierpniu", "wrześniu",
        "październiku", "listopadzie", "grudniu"]
MG = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września",
      "października", "listopada", "grudnia"]


def dl(d):
    return f"{d.day} {MG[d.month - 1]}"


def analysis(con, refs, season, fx, names, own, res, as_of=None):
    """Tabela „Ty na tle rynku” i najważniejsze fakty z tego samego skanu (2 osoby, Booking.com)."""
    rows = latest(con, refs, as_of=as_of)
    nights = list(daterange(*season))
    months = sorted({d.month for d in nights})
    out, silent = [], []
    for hk, name in names.items():
        rr = [r for r in rows if r[0] == hk and r[3] == 2 and r[4] == 1]
        if not rr:
            continue
        Ls = sorted({r[2] for r in rr})
        n = nightly_from_stays([{"L": L, "p": {r[1]: (r[6] if r[5] == "ok" else None) for r in rr if r[2] == L}}
                                for L in Ls], nights)
        ms = {}
        for r in rr:
            if r[5] == "ok":
                ms[r[1]] = min(ms.get(r[1], 99), r[2])
        if not n:
            silent.append(name)
            continue
        prices = {}
        for d, v in n.items():
            prices.setdefault(d.month, []).append(v * fx)
        msm = {}
        for d, v in ms.items():
            msm.setdefault(d.month, []).append(v)
        lo, hi = (min(min(v) for v in msm.values()), max(min(v) for v in msm.values())) if msm else (None, None)
        out.append({"name": name, "own": hk == own,
                    "prices": {m: round(statistics.median(v)) for m, v in prices.items()},
                    "open": f"{dl(min(n))} – {dl(max(n))}",
                    "min_stay": "–" if lo is None else (f"{lo}" if lo == hi else f"{lo}–{hi}"),
                    "msm": {m: min(v) for m, v in msm.items()}})
    out.sort(key=lambda r: (not r["own"], r["name"]))
    me = next((r for r in out if r["own"]), None)
    others = [r for r in out if not r["own"]]
    facts = []
    if me:
        # 1. pozycja wobec rynku (strategia 2026-12-05): długość pobytu właściciela w danym miesiącu,
        #    2 i 4 osoby, ten sam dzień przyjazdu, mediana ważona podobieństwem z co najmniej 3 konkurentów,
        #    miesiąc ukryty przy n < 3. Cennika nie zmieniamy, tylko pokazujemy rozbieżności.
        comp_keys = [hk for hk in names if hk != own and hk not in res.get("benchmarks", [])]
        poz = pozycja(rows, own, comp_keys, res.get("weights"), fx, months)
        facts.extend(poz["zalecenia"])
        # 2. minimalny pobyt w miesiącach poza szczytem
        long_ms = [m for m in months if me["msm"].get(m, 0) >= 5 and m in (5, 6, 9)]
        if long_ms:
            comp_ms = [r["msm"][m] for r in others for m in long_ms if r["msm"].get(m)]
            facts.append(("Minimalny pobyt to Twoja największa bariera poza szczytem",
                          f"W {' i '.join(MLOC[m - 1] for m in long_ms)} przyjmujesz pobyty od "
                          f"{max(me['msm'][m] for m in long_ms)} nocy, a konkurencja zwykle od "
                          f"{statistics.median(comp_ms):.0f} nocy. Krótsze pobyty (3 noce) pomogą zapełnić luki."))
        # 3. okres sprzedaży
        op = res.get("open")
        early = [r["name"] for r in others if r["prices"].get(season[0].month)]
        if op and early:
            facts.append(("Sezon sprzedajesz krócej niż konkurencja",
                          f"Booking.com ma Twoje noce od {dl(date.fromisoformat(op[0]))} do {dl(date.fromisoformat(op[1]))}. "
                          f"{len(early)} z {len(others)} konkurentów sprzedaje już od połowy kwietnia do połowy października. "
                          "Jeśli apartamenty mogą działać wcześniej i dłużej, w raporcie są dla tych nocy ceny na otwarcie."))
        full = [r["name"] for r in others if all(not r["prices"].get(m) for m in (7, 8))
                and any(r["prices"].get(m) for m in months)]
        if full:
            facts.append(("Część rynku nie ma ofert na lipiec i sierpień",
                          f"{', '.join(full)}: na Booking.com brak ofert w lipcu i sierpniu, choć inne miesiące są w sprzedaży. "
                          "To może być sprzedaż zamknięta na tym portalu albo wyprzedanie; brak oferty nie oznacza rezerwacji, "
                          "więc nie podnosimy z tego powodu cen."))
    sold = [n for n in res["nights"] if n.get("sold")]
    if sold:
        facts.append((f"{len(sold)} nocy w szczycie już niedostępnych",
                      f"Od {dl(date.fromisoformat(sold[0]['date']))} do {dl(date.fromisoformat(sold[-1]['date']))} "
                      "Booking.com nie ma żadnego pobytu. Najpewniej to rezerwacje albo blokada; potwierdzi to kalendarz iCal."))
    if silent:
        facts.append((f"{len(silent)} mniejszych konkurentów jeszcze nie sprzedaje sezonu 2027",
                      ", ".join(silent) + ". Monitoring codziennie sprawdza, kiedy otworzą sprzedaż."))
    return {"months": months, "rows": [{k: v for k, v in r.items() if k != "msm"} for r in out], "facts": facts,
            "pozycja": poz if me else None}


def waga_txt(res):
    w = res["weights"]
    full = sum(1 for v in w.values() if v >= 1)
    half = sum(1 for v in w.values() if 0 < v < 1)
    zero = sum(1 for v in w.values() if v == 0)
    return (f"cena rynku ważona profilem konkurencji: {full} obiektów z pełną wagą, {half} z połową, "
            f"{zero} poza medianą (hotele jako punkt odniesienia i obiekty nieporównywalne)"
            + (f"; w {res['weights_fallback_nights']} nocach sprzedawało mniej niż 3 obiekty z wagą, więc tam "
               "liczymy wszystkich po równo" if res.get("weights_fallback_nights") else ""))


def notes(res, n_obs, own_name="mikroKlimat", generic=False):
    active = len(res["active"])
    op = res.get("open")
    rel = res.get("own_rel_market")
    out = [
        ("Skąd jest cena obecna",
         f"To cena obiektu {own_name} na Booking.com dla 2 osób, za noc, z dnia skanu. Wszystkie ceny (Twoje i konkurencji) "
         "pochodzą tylko z Booking.com; inne portale pomijamy. Booking podaje cenę całego pobytu, więc cenę każdej "
         "nocy odtwarzamy z pobytów od 1 do 14 nocy, sprowadzonych do ceny przy pobycie tygodniowym (opłata za pobyt "
         "i rabaty za długość są liczone osobno dla każdego obiektu). Gdy noc nie jest w sprzedaży, podajemy cenę na otwarcie: "
         f"medianę rynku tej nocy razy relację obiektu {own_name} do rynku z najbliższego miesiąca"
         + (f" (w całym sezonie {rel:.2f})." if rel else ".")),
        ("Jak liczymy propozycję",
         "Propozycja = cena obecna × (1 + suma sygnałów × siła profilu), z limitem największej zmiany "
         "i zaokrągleniem do 10 zł. Każdy sygnał ma swój procent i zdanie uzasadnienia (kliknij noc)."),
        ("Na czym to stoi", [
            f"{n_obs:,} odczytów cen z tego skanu".replace(",", " "),
            f"{active} obiektów konkurencji z cenami na co najmniej 20 nocy (hotele tylko jako punkt odniesienia, "
            "poza medianą rynku)",
            f"najstarszy użyty odczyt: {res.get('oldest_obs', '–')} (starsze niż 14 dni pomijamy)",
            (f"{own_name} ma dziś w sprzedaży noce {op[0]} – {op[1]}" if op else f"{own_name} nie ma dziś nocy w sprzedaży"),
            "kurs EUR z NBP z dnia przygotowania raportu",
        ] + ([waga_txt(res)] if res.get("weights") else [])),
        ("Czego jeszcze nie wiemy", [
            "„Brak oferty” u konkurenta nie znaczy „zajęte”: może mieć zamknięty kalendarz albo minimalny pobyt.",
            "Ceny rynku są „jak przy pobycie tygodniowym”: obiekt z opłatą za sprzątanie albo rabatem za długi pobyt "
            "jest przeliczony na tę samą miarę.",
        ] + ([
            "Nie znamy jeszcze Twojego kalendarza rezerwacji. Po podpięciu iCal sygnał „tempo” przejdzie na prawdziwe obłożenie.",
            "Ceny dotyczą najtańszej oferty obiektu na Booking.com dla 2 osób. Innym typom lokali przesuwamy cenę tym samym procentem.",
        ] if generic else [
            "Nie znamy jeszcze kalendarza wszystkich 9 apartamentów. Po podpięciu iCal sygnał „tempo” przejdzie na prawdziwe obłożenie.",
            "Ceny dotyczą Apartamentu 1 na Booking.com. Ceny innych typów (4, 5, 6 osób) przesuwamy tym samym procentem.",
            "Termin Salt Wave 2027 nie jest jeszcze ogłoszony; to założenie z poprzednich lat.",
        ]) + [
            "Pogoda dojdzie w kwietniu (prognozy na sezon z wyprzedzeniem nie mają sensu).",
            "Najtańsza oferta hotelu może być bez zwrotu albo ze śniadaniem; Booking.com tego nie podaje w danych, "
            "dlatego hotele są tylko punktem odniesienia (raz na kwartał warto sprawdzić to ręcznie).",
        ]),
    ]
    return out


def wyceny(res, ust=None):
    """Noce z gotową wyceną dla każdego poziomu (przełącznik w raporcie): {poziom: cena, suma, alert, wkład}."""
    lim = res.get("limits") or {}
    out = []
    for n in res["nights"]:
        w = {}
        for p in PROFILES:
            x = ust_mod.wycena(n, ust, p, min_pln=lim.get("min_pln"), max_pln=lim.get("max_pln"))
            w[p] = {"nw": x["cena"], "t": round(x["suma"], 4), "alert": x["alert"], "granica": x["granica"],
                    "limit": x["limit_zmiany"], "rozbicie": x["rozbicie"],
                    "korekta": (x["korekta"] or {}).get("rodzaj"),
                    "wklad": [{k: (round(v, 4) if k == "pct" else v) for k, v in it.items()} for it in x["wklad"]]}
        out.append({**n, "w": w})
    return out


def render(res, names, out, n_obs, ana=None, plist=None, events=None, today=None, own_name="mikroKlimat",
           title="mikroKlimat, Jastarnia", generic=False, ust=None, poziom=None):
    tpl = (ROOT / "templates" / "ceny.html").read_text(encoding="utf-8")
    ust = ust or ust_mod.z_klienta({})
    data = {
        "profiles": dict(PROFILES),
        "poziom": poziom or ust["poziom"],
        "skladniki": ust_mod.opis(ust),
        "nights": wyceny(res, ust),
        "names": names,
        "events": [{"from": s, "to": e, "pct": x, "name": n} for s, e, x, n in (events or EVENTS_2027)],
        "notes": notes(res, n_obs, own_name, generic),
        "footer": f"SmartPortier · Doradca cen, prototyp · przygotowano {(today or date.today()).isoformat()}. "
                  "Propozycja jest wskazówką: ostateczną cenę ustala właściciel.",
        "scanned": res["scanned"],
        "fx": res["fx"],
        "analysis": ana,
        "pricelist": plist,
        "limits": res.get("limits") or {},
        "osoby": res.get("osoby"),
    }
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    from html import escape
    tpl = tpl.replace("__OBIEKT__", escape(title))
    Path(out).write_text(tpl.replace("__DATA__", js), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.report")
    ap.add_argument("--data", required=True, help="folder magazynu (PORTIER_DATA)")
    ap.add_argument("--config", default=str(ROOT.parent / "config.yml"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--season", help="od:do; domyślnie sezon z pliku klienta, a bez niego 2027-04-15:2027-10-15")
    ap.add_argument("--fx", type=float, required=True, help="kurs EUR/PLN")
    ap.add_argument("--refs", default="ref LIKE 'nowy-%'")
    ap.add_argument("--json", help="zapisz też surowy wynik silnika")
    ap.add_argument("--client", help="plik klienta (clients/<id>.yml): typy apartamentów, zestaw konkurencji, profil")
    ap.add_argument("--alerts-state", help="plik stanu powiadomień (np. alerty/stan.json); włącza Etap 2")
    ap.add_argument("--alerts-out", help="gdzie zapisać komunikat Markdown ze zmianami (pusty = brak zmian)")
    ap.add_argument("--report-url", help="link do raportu w komunikacie")
    ap.add_argument("--struktura", help="wynik testu struktury cen (profil/struktura.json): cena dla 3 i 4 osób")
    ap.add_argument("--dziennik", help="dziennik zmian (JSON Lines, np. dziennik/mikroklimat.jsonl); obok stan i .md")
    ap.add_argument("--profil", help="wynik profilu konkurencji (portier.profil.ocena --out): wagi obiektów w cenie rynku")
    ap.add_argument("--as-of", help="stan na dzień RRRR-MM-DD: silnik widzi tylko odczyty do tego dnia "
                                     "(test wsteczny, pliki wzorcowe); domyślnie dziś i wszystkie odczyty")
    ap.add_argument("--miejsce", help="plik miejscowości dla sygnałów popytu (domyślnie pole town z pliku klienta)")
    a = ap.parse_args(argv)
    as_of = date.fromisoformat(a.as_of) if a.as_of else None
    today = as_of or date.today()
    names = names_from_config(a.config)
    client = yaml.safe_load(Path(a.client).read_text(encoding="utf-8")) if a.client else {}
    cs = client.get("compset", {})
    own, bench = cs.get("own", OWN), cs.get("benchmark", BENCH)
    weights = None
    if a.profil and Path(a.profil).exists():
        prof = json.loads(Path(a.profil).read_text(encoding="utf-8"))
        weights = prof["wagi"]
        bench = list(dict.fromkeys(list(bench) + prof.get("punkty_odniesienia", [])))
    comps = [k for k in names if k != own and k not in bench]
    con = warehouse.connect(a.data)
    if a.season:
        s, e = (date.fromisoformat(x) for x in a.season.split(":"))
    elif client.get("season"):
        s, e = (date.fromisoformat(str(client["season"][k])) for k in ("from", "to"))
    else:
        s, e = date(2027, 4, 15), date(2027, 10, 15)
    demand, events = None, None
    town_id = a.miejsce or client.get("town")
    if town_id:
        from .sygnaly import miejsce, popyt
        town = miejsce.load(town_id)
        demand, events = popyt.demand(con, town, list(daterange(s, e)), today,
                                      client.get("pricing", {}).get("signals", {}))
        print("sygnały popytu: " + ("brak kalendarza w magazynie, zostaje lista EVENTS_2027" if demand is None
                                    else f"{sum(len(v) for v in demand.values())} sygnałów na {len(demand)} nocy"))
    res = build(con, own, comps, bench, (s, e), a.fx, refs_like=a.refs, today=today, demand=demand, weights=weights,
                as_of=as_of)
    n_obs = con.execute(f"SELECT count(*) FROM rate_obs WHERE origin='monthscan' AND ({a.refs})").fetchone()[0]
    ana = analysis(con, a.refs, (s, e), a.fx, names, own, res, as_of=as_of)
    ust = ust_mod.z_klienta(client, today)
    plist = {p: price_list(res, client, p, events, ust) for p in PROFILES} if client.get("unit_types") else None
    res["limits"] = dict(zip(("min_pln", "max_pln"), limits(client)))
    res["ustawienia"] = ust_mod.opis(ust)
    if a.struktura and Path(a.struktura).exists():
        from . import osoby
        ref = next((t for t in client.get("unit_types") or []
                    if t["id"] == (client.get("compset") or {}).get("own_unit_type")), {})
        res["osoby"] = osoby.zalecenie(json.loads(Path(a.struktura).read_text(encoding="utf-8")), own, pomin=bench,
                                       ceny_miesiecy=osoby.ceny_2_osob(res), max_gosci=ref.get("max_guests"))
    own_name = client.get("name_short") or names.get(own) or "mikroKlimat"
    title = client.get("name") if client.get("name_short") else "mikroKlimat, Jastarnia"
    render(res, names, a.out, n_obs, ana, plist, events, today, own_name=own_name, title=title,
           generic=bool(client.get("demo")), ust=ust)
    if a.alerts_state:
        profile = ust["poziom"]
        changes, state = alerts(res, profile, a.alerts_state, limity=limits(client), ustawienia=ust)
        Path(a.alerts_state).parent.mkdir(parents=True, exist_ok=True)
        Path(a.alerts_state).write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
        md = digest_md(changes, res["scanned"], a.report_url)
        if a.alerts_out:
            Path(a.alerts_out).write_text(md, encoding="utf-8")
        print(f"powiadomienia: {len(changes)} nocy ze zmianą")
    if a.dziennik:
        from . import dziennik
        n = dziennik.zapisz(a.dziennik, res, client, changes if a.alerts_state else [], today)
        Path(a.dziennik).with_suffix(".md").write_text(dziennik.md(a.dziennik), encoding="utf-8")
        print(f"dziennik zmian: {n} nowych wpisów")
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"zapisano {a.out}: {len(res['nights'])} nocy, aktywnych konkurentów {len(res['active'])}")


if __name__ == "__main__":
    main()
