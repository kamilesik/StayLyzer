"""Test wsteczny silnika cen: silnik liczony „na dzień X” na danych z przeszłości, a potem porównanie
jego sygnałów z tym, co rynek naprawdę zrobił po dniu X (stały zestaw testów, poziom 2).

Dane: arkusz monitoringu konkurencji (od 12.08.2026): ceny dzienne (4 osoby, pobyty 2–3 noce, Booking.com
osobno) i sonda wolnych lokali (1–8 lokali naraz). Adapter przepisuje je do formatu kolektora w osobnym,
tymczasowym magazynie (origin „wstecz”). Uczciwe ograniczenia:
- arkusz ma tylko 4 osoby, więc w teście 4 osoby grają rolę obsady podstawowej (adults = 2 w silniku);
- pobyty 2–3 noce, odczyty najwyżej 35 dni przed przyjazdem, sezon niski od września;
- „sprzedane” = oferta zniknęła i nie wróciła do dnia przyjazdu (zniknięcie to nie zawsze rezerwacja);
- test sprawdza trafność sygnałów, nie przychód (nie wiemy, co by się sprzedało po innej cenie).

Właściciel zastępczy: każdy obiekt z listy po kolei gra właściciela, reszta jest rynkiem.

    python -m portier.testy.wstecz --data FOLDER_DANYCH --od 2026-08-26 --do 2026-11-20 \
        [--krok 1] [--wlasciciele k1,k2] [--md raport.md] [--json wynik.json]
"""
import argparse
import json
import statistics
import sys
import tempfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from portier import warehouse
from portier.pricing import BOOKING_RE, apply_profile, build

ORIGIN = "wstecz"
OKNO = 28                    # noce liczone dla każdego dnia X: X+1 … X+28
SZCZYT_2026 = (date(2026, 6, 27), date(2026, 8, 30))   # wakacje szkolne 2026
# obiekty z wystarczającą liczbą ofert w arkuszu (Wydma Las, Blue Apart, Córka Rybaka, Apartamenty Relax)
WLASCICIELE = ["g815488-d26578160", "g815488-d23791593", "g815488-d15661243", "g815488-d21236696"]


def przygotuj(src_data, cel=None):
    """Przepisuje dane arkusza do tymczasowego magazynu w formacie kolektora. Zwraca (folder, połączenie)."""
    src = warehouse.connect(src_data)
    cols = ("client_id, observed_at, hotel_key, check_in, nights, adults, rooms, status, price_eur, n_offers, "
            "offers, fx_eur_pln, err, ref")
    rows = src.execute(f"""
        SELECT {cols} FROM rate_obs WHERE origin = 'sheet_ceny_dzienne' AND rooms = 1
        UNION ALL
        -- sonda wolnych lokali: odczyt „ok” dostaje znacznik oferty Booking.com (cena nie jest używana,
        -- silnik bierze ceny tylko z zapytań o 1 lokal)
        SELECT client_id, observed_at, hotel_key, check_in, nights, adults, rooms, status,
               CASE WHEN status = 'ok' THEN 100 END, n_offers,
               CASE WHEN status = 'ok' THEN 'Booking.com=100' ELSE offers END, fx_eur_pln, err, ref
        FROM rate_obs WHERE origin = 'sheet_wolne_pokoje' AND rooms > 1""").fetchall()
    names = [c.strip() for c in cols.split(",")]
    out = []
    for r in rows:
        d = dict(zip(names, r))
        d.update(origin=ORIGIN, adults=2, ref="wstecz")     # 4 osoby z arkusza = obsada podstawowa
        out.append(d)
    cel = cel or tempfile.mkdtemp(prefix="wstecz-")
    warehouse.write_origin("rate_obs", ORIGIN, out, data=str(cel))
    return cel, warehouse.connect(str(cel))


def prawda(con):
    """Wynik każdego terminu z pełnej historii: {(obiekt, przyjazd, noce): [(dzień odczytu, oferta?, cena)]}."""
    rows = con.execute(f"""
        SELECT hotel_key, check_in, nights, CAST(observed_at AS DATE) AS d,
               bool_or(status = 'ok' AND regexp_matches(coalesce(offers, ''), '{BOOKING_RE}')) AS ok,
               max(TRY_CAST(regexp_extract(coalesce(offers, ''), '{BOOKING_RE}', 1) AS DOUBLE)) AS p
        FROM rate_obs WHERE origin = '{ORIGIN}' AND rooms = 1 AND status IN ('ok', 'empty')
        GROUP BY 1, 2, 3, 4 ORDER BY 1, 2, 3, 4""").fetchall()
    h = defaultdict(list)
    for hk, ci, L, d, ok, p in rows:
        h[(hk, ci, L)].append((d, ok, p))
    return h


def _stan(seq, x):
    """Ostatni odczyt do dnia x włącznie: (oferta?, cena) albo None."""
    last = None
    for d, ok, p in seq:
        if d > x:
            break
        last = (ok, p)
    return last


def sprzedane(seq, x, ci):
    """Termin z ofertą w dniu x: True = oferta zniknęła i nie wróciła do przyjazdu, False = nadal w sprzedaży,
    None = brak oferty w dniu x albo brak późniejszych odczytów."""
    st = _stan(seq, x)
    if not st or not st[0]:
        return None
    po = [(d, ok) for d, ok, _ in seq if x < d <= ci]
    if not po:
        return None
    return not po[-1][1]


def _znak(v, eps=1e-9):
    return 0 if abs(v) <= eps else (1 if v > 0 else -1)


def uruchom(con, owners, keys, od, do, krok=1, fx=4.3, profil="zrownowazony"):
    """Przebiegi silnika dla każdego właściciela zastępczego i dnia X. Zwraca listę rekordów nocy."""
    out = []
    x = od
    while x <= do:
        for own in owners:
            comps = [k for k in keys if k != own]
            try:
                res = build(con, own, comps, [], (x + timedelta(days=1), x + timedelta(days=OKNO)), fx,
                            today=x, as_of=x, origins=[ORIGIN], events=[], peak_range=SZCZYT_2026,
                            probe_nights=3)
            except SystemExit:
                continue
            for n in res["nights"]:
                new, total, alert = apply_profile(n, profil)
                out.append({"x": x.isoformat(), "own": own, "d": n["date"], "total": total, "alert": alert,
                            "new": new, "cur": n["current_pln"], "src": n["current_src"],
                            "sig": {s["key"]: s["pct"] for s in n["signals"]}, "n_rynek": len(n["market"])})
        x += timedelta(days=krok)
    return out


def miary(recs, hist, keys):
    """Miary M1–M6 z planu testów."""
    by_hk = defaultdict(dict)
    for (hk, ci, L), seq in hist.items():
        by_hk[hk].setdefault(ci, []).append(seq)

    def wynik_rynku(own, x, ci):
        vals = []
        for hk in keys:
            if hk == own:
                continue
            for seq in by_hk[hk].get(ci, []):
                s = sprzedane(seq, x, ci)
                if s is not None:
                    vals.append(s)
                    break
        return (sum(vals) / len(vals), len(vals)) if vals else (None, 0)

    def wynik_wlasny(own, x, ci):
        for seq in by_hk[own].get(ci, []):
            s = sprzedane(seq, x, ci)
            if s is not None:
                return s
        return None

    def ruch_cen(own, x, ci, dni=7):
        ch = []
        for hk in keys:
            if hk == own:
                continue
            for seq in by_hk[hk].get(ci, []):
                a, b = _stan(seq, x), _stan(seq, min(x + timedelta(days=dni), ci))
                if a and b and a[0] and b[0] and a[1] and b[1]:
                    ch.append(b[1] / a[1] - 1)
                    break
        return statistics.median(ch) if len(ch) >= 3 else None

    m1 = defaultdict(list)
    m2 = defaultdict(lambda: [0, 0])
    m3 = defaultdict(list)
    m3b = defaultdict(list)
    seqs = defaultdict(list)
    alerts = defaultdict(int)
    prev = {}
    cov = [0, 0]
    for r in recs:
        x, ci = date.fromisoformat(r["x"]), date.fromisoformat(r["d"])
        sold, n = wynik_rynku(r["own"], x, ci)
        if sold is not None and n >= 3:
            m1[_znak(r["sig"].get("podaz", 0))].append(sold)
        if "rynek" in r["sig"]:
            mv = ruch_cen(r["own"], x, ci)
            if mv is not None and abs(mv) >= 0.01:
                m2[_znak(r["sig"]["rynek"])][0] += _znak(mv) == _znak(r["sig"]["rynek"])
                m2[_znak(r["sig"]["rynek"])][1] += 1
        ws = wynik_wlasny(r["own"], x, ci)
        if ws is not None and r["src"] == "booking":
            m3[_znak(r["total"])].append(ws)
            m3b[_znak(r["sig"].get("rynek", 0))].append(ws)
        seqs[(r["own"], r["d"])].append(_znak(r["total"]))
        key = (r["own"], r["d"])
        if r["alert"] and prev.get(key) != r["new"]:
            alerts[(r["own"], x.isocalendar()[:2])] += 1
        prev[key] = r["new"] if r["alert"] else prev.get(key)
        cov[0] += r["n_rynek"] >= 3
        cov[1] += 1

    def grp(d):
        return {str(k): {"udzial": round(sum(v) / len(v), 3), "n": len(v)} for k, v in sorted(d.items()) if len(v) >= 3}

    flips = [sum(1 for a, b in zip(s, s[1:]) if a != b and a != 0 and b != 0) for s in seqs.values() if len(s) >= 5]
    weeks = defaultdict(list)
    for (own, wk), n in alerts.items():
        weeks[own].append(n)
    return {
        "M1_podaz_a_sprzedaz_rynku": grp(m1),
        "M2_sygnal_rynku_a_ruch_cen_7_dni": {str(k): {"trafione": a, "n": n, "udzial": round(a / n, 3)}
                                            for k, (a, n) in sorted(m2.items()) if n},
        "M3_rekomendacja_a_sprzedaz_wlasna": grp(m3),
        "M3_bazowa_tylko_rynek": grp(m3b),
        "M4_zmiany_kierunku_na_noc": {"srednia": round(statistics.mean(flips), 2) if flips else None,
                                      "max": max(flips) if flips else None, "nocy": len(flips)},
        "M5_powiadomienia_na_tydzien": {own: round(statistics.mean(v), 1) for own, v in weeks.items()},
        "M6_pokrycie_min_3_obiekty": round(cov[0] / cov[1], 3) if cov[1] else None,
        "rekordow": len(recs),
    }


def bez_podgladania(src_data, con, owner, keys, x):
    """M7: wynik na dzień X z pełnych danych = wynik z danych obciętych do dnia X."""
    full = build(con, owner, [k for k in keys if k != owner], [], (x + timedelta(days=1), x + timedelta(days=OKNO)),
                 4.3, today=x, as_of=x, origins=[ORIGIN], events=[], peak_range=SZCZYT_2026, probe_nights=3)
    cut_dir = tempfile.mkdtemp(prefix="wstecz-ciete-")
    rows = con.execute(f"SELECT * FROM rate_obs WHERE observed_at < TIMESTAMP '{x + timedelta(days=1)}'").fetchall()
    cols = [c[0] for c in con.description]
    warehouse.write_origin("rate_obs", ORIGIN, [dict(zip(cols, r)) for r in rows], data=cut_dir)
    cut = build(warehouse.connect(cut_dir), owner, [k for k in keys if k != owner], [],
                (x + timedelta(days=1), x + timedelta(days=OKNO)), 4.3, today=x, origins=[ORIGIN], events=[],
                peak_range=SZCZYT_2026, probe_nights=3)
    a = json.dumps(full["nights"], sort_keys=True)
    b = json.dumps(cut["nights"], sort_keys=True)
    return a == b


def raport_md(m, meta):
    N = {"-1": "obniżka / mniej", "0": "brak", "1": "podwyżka / więcej"}
    L = ["## Test wsteczny silnika cen", "",
         f"Dni X: {meta['od']} … {meta['do']} co {meta['krok']} dni, okno {OKNO} nocy, "
         f"właściciele zastępczy: {meta['wlasciciele']}. Rekordów (noc × dzień X × właściciel): {m['rekordow']}.", "",
         "Ograniczenia: arkusz ma tylko 4 osoby i pobyty 2–3 noce; „sprzedane” = oferta zniknęła i nie wróciła "
         "do przyjazdu; test mierzy trafność sygnałów, nie przychód.", ""]

    def tab(tytul, d, kol):
        L.extend([f"### {tytul}", "", f"| Sygnał | {kol} | n |", "| --- | --- | --- |"])
        for k, v in d.items():
            L.append(f"| {N.get(k, k)} | {v['udzial'] * 100:.0f}% | {v['n']} |")
        if not d:
            L.append("| za mało danych (n < 3) | | |")
        L.append("")
    tab("M1 Podaż a późniejsza sprzedaż rynku", m["M1_podaz_a_sprzedaz_rynku"], "Sprzedane terminy konkurencji")
    L.extend(["### M2 Sygnał rynku a ruch cen konkurencji w ciągu 7 dni", "",
              "| Sygnał | Ruch cen w tę samą stronę | n |", "| --- | --- | --- |"])
    for k, v in m["M2_sygnal_rynku_a_ruch_cen_7_dni"].items():
        L.append(f"| {N.get(k, k)} | {v['udzial'] * 100:.0f}% | {v['n']} |")
    L.append("")
    tab("M3 Rekomendacja a sprzedaż własnego terminu", m["M3_rekomendacja_a_sprzedaz_wlasna"], "Sprzedane")
    tab("M3 Strategia bazowa: tylko sygnał rynku", m["M3_bazowa_tylko_rynek"], "Sprzedane")
    f = m["M4_zmiany_kierunku_na_noc"]
    L.extend([f"### M4 Stabilność", "", f"Zmiany kierunku rekomendacji na noc: średnio {f['srednia']}, "
              f"najwięcej {f['max']} (nocy z co najmniej 5 przebiegami: {f['nocy']}).", "",
              "### M5 Powiadomienia na tydzień (profil zrównoważony)", ""])
    for own, v in m["M5_powiadomienia_na_tydzien"].items():
        L.append(f"- {own}: {v}")
    L.extend(["", f"### M6 Pokrycie", "", f"Noce z cenami co najmniej 3 obiektów: {m['M6_pokrycie_min_3_obiekty'] * 100:.0f}%.", ""])
    if "M7_bez_podgladania" in m:
        L.append(f"### M7 Brak podglądania przyszłości\n\n{'Zgodne' if m['M7_bez_podgladania'] else '**NIEZGODNE**'}: "
                 "wynik na dzień X z pełnych danych = wynik z danych obciętych do dnia X.\n")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.testy.wstecz")
    ap.add_argument("--data", required=True, help="folder danych z arkuszem w magazynie (prywatne)")
    ap.add_argument("--od", default="2026-08-26")
    ap.add_argument("--do", default="2026-11-20")
    ap.add_argument("--krok", type=int, default=1)
    ap.add_argument("--wlasciciele", default=",".join(WLASCICIELE))
    ap.add_argument("--md")
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    od, do = date.fromisoformat(a.od), date.fromisoformat(a.do)
    owners = [k for k in a.wlasciciele.split(",") if k]
    _, con = przygotuj(a.data)
    keys = [k for (k,) in con.execute(f"""SELECT hotel_key FROM rate_obs WHERE origin = '{ORIGIN}' AND rooms = 1
                                          AND status = 'ok' GROUP BY 1 HAVING count(*) >= 100 ORDER BY 1""").fetchall()]
    recs = uruchom(con, owners, keys, od, do, a.krok)
    m = miary(recs, prawda(con), keys)
    m["M7_bez_podgladania"] = bez_podgladania(a.data, con, owners[0], keys, od + (do - od) / 2)
    meta = {"od": a.od, "do": a.do, "krok": a.krok, "wlasciciele": len(owners), "obiekty": keys}
    md = raport_md(m, meta)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(json.dumps({"meta": meta, "miary": m}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(md)
    return 0 if m["M7_bez_podgladania"] else 1


if __name__ == "__main__":
    sys.exit(main())
