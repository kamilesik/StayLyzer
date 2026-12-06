"""Kontrakt danych: automatyczna kontrola odczytów cen (rate_obs) przed użyciem w silniku.

Każde nowe źródło (historia rezerwacji, arkusz innego obiektu, nowy kolektor) przechodzi tę kontrolę.
Błędy (twarde) zatrzymują przebieg: kod wyjścia 1. Ostrzeżenia trafiają do raportu, ale nie blokują.

    python -m portier.testy.kontrakt --data FOLDER_DANYCH [--md raport.md] [--origin sheet_ceny_dzienne ...]

Import do sprawdzenia przed zapisem do magazynu: zapisz go najpierw do pustego, tymczasowego folderu
danych (portier build --data /tmp/nowe) i uruchom kontrolę na tym folderze.
"""
import argparse
import sys
from pathlib import Path

from portier import warehouse

BOOKING = r"Booking\.com=([0-9.]+)"
# źródła bez cen (sonda wolnych lokali, obłożenie rynku): odczyt „ok” bez ceny jest w nich poprawny
BEZ_CEN = ("sheet_wolne_pokoje", "sheet_oblozenie_rynek")

# (kod, opis, warunek SQL na wiersz) — błędy twarde
BLEDY = [
    ("K1", "brak wymaganego pola",
     "origin IS NULL OR observed_at IS NULL OR hotel_key IS NULL OR check_in IS NULL OR nights IS NULL "
     "OR adults IS NULL OR rooms IS NULL OR status IS NULL"),
    ("K2", "nieznany status (dozwolone: ok, empty, error)", "status NOT IN ('ok', 'empty', 'error')"),
    ("K3", "liczba nocy, osób albo lokali poza zakresem (noce 1–30, osoby 1–32, lokale 1–10)",
     "nights NOT BETWEEN 1 AND 30 OR adults NOT BETWEEN 1 AND 32 OR rooms NOT BETWEEN 1 AND 10"),
    ("K4", "odczyt „ok” z ofertą w nieczytelnym formacie (oczekiwane Portal=cena|Portal=cena)",
     "status = 'ok' AND coalesce(offers, '') <> '' "
     "AND NOT regexp_full_match(offers, '([A-Za-z0-9 .\\-]+=[0-9]+(\\.[0-9]+)?)(\\|[A-Za-z0-9 .\\-]+=[0-9]+(\\.[0-9]+)?)*')"),
    ("K5", "cena Booking.com za noc poza zakresem 10–3000 EUR",
     f"TRY_CAST(regexp_extract(coalesce(offers, ''), '{BOOKING}', 1) AS DOUBLE) NOT BETWEEN 10 AND 3000"),
    ("K6", "odczyt dla przyjazdu, który już minął (przyjazd wcześniej niż dzień przed odczytem)",
     "check_in < CAST(observed_at AS DATE) - INTERVAL 1 DAY"),
    ("K7", "odczyt „ok” bez żadnej ceny w źródle, które powinno mieć ceny",
     f"status = 'ok' AND coalesce(offers, '') = '' AND price_eur IS NULL AND origin NOT IN {BEZ_CEN}"),
]


def _where(origins):
    if not origins:
        return "TRUE"
    return "origin IN (" + ", ".join("'" + o.replace("'", "''") + "'" for o in origins) + ")"


def sprawdz(con, origins=None, przyklady=3):
    """Zwraca {"bledy": [...], "ostrzezenia": [...], "zrodla": [...]} dla tabeli rate_obs."""
    w = _where(origins)
    out = {"bledy": [], "ostrzezenia": [], "zrodla": []}
    out["zrodla"] = con.execute(f"""
        SELECT origin, count(*), min(CAST(observed_at AS DATE)), max(CAST(observed_at AS DATE)),
               count(DISTINCT hotel_key), count(*) FILTER (WHERE status = 'error')
        FROM rate_obs WHERE {w} GROUP BY 1 ORDER BY 1""").fetchall()
    for kod, opis, cond in BLEDY:
        n = con.execute(f"SELECT count(*) FROM rate_obs WHERE {w} AND ({cond})").fetchone()[0]
        if n:
            ex = con.execute(f"""SELECT origin, hotel_key, CAST(observed_at AS DATE), check_in, nights, adults, rooms,
                                        status, offers FROM rate_obs WHERE {w} AND ({cond}) LIMIT {przyklady}""").fetchall()
            out["bledy"].append({"kod": kod, "opis": opis, "n": n, "przyklady": ex})

    def ostrz(kod, opis, n, ex=None):
        if n:
            out["ostrzezenia"].append({"kod": kod, "opis": opis, "n": n, "przyklady": ex or []})

    n = con.execute(f"""SELECT coalesce(sum(c - 1), 0) FROM (SELECT count(*) c FROM rate_obs WHERE {w}
                        GROUP BY origin, hotel_key, check_in, nights, adults, rooms, observed_at HAVING count(*) > 1)""").fetchone()[0]
    ostrz("W1", "duplikaty: kilka odczytów tego samego zapytania z tej samej chwili (silnik bierze ten z ofertą)", n)
    gaps = con.execute(f"""
        WITH d AS (SELECT DISTINCT origin, CAST(observed_at AS DATE) AS d FROM rate_obs
                   WHERE {w} AND origin IN ('staylyzer_daily', 'sheet_ceny_dzienne', 'sheet_wolne_pokoje')),
             g AS (SELECT origin, d, lead(d) OVER (PARTITION BY origin ORDER BY d) AS nx FROM d)
        SELECT origin, d, nx, date_diff('day', d, nx) - 1 FROM g WHERE date_diff('day', d, nx) > 1""").fetchall()
    ostrz("W2", "dni bez odczytów w źródle codziennym (luki w zbieraniu)", sum(r[3] for r in gaps),
          [(o, str(a), str(b), f"{k} dni") for o, a, b, k in gaps[:5]])
    jumps = con.execute(f"""
        WITH b AS (SELECT origin, hotel_key, check_in, nights, adults, observed_at,
                          TRY_CAST(regexp_extract(coalesce(offers, ''), '{BOOKING}', 1) AS DOUBLE) AS p
                   FROM rate_obs WHERE {w} AND rooms = 1 AND status = 'ok'),
             s AS (SELECT *, lag(p) OVER (PARTITION BY origin, hotel_key, check_in, nights, adults ORDER BY observed_at) AS pv
                   FROM b WHERE p IS NOT NULL)
        SELECT count(*) FROM s WHERE pv IS NOT NULL AND (p / pv > 1.5 OR p / pv < 0.67)""").fetchone()[0]
    ostrz("W3", "skoki ceny tego samego zapytania o ponad 50% między odczytami (sprawdź ręcznie kilka)", jumps)
    err = con.execute(f"""SELECT origin, CAST(observed_at AS DATE), count(*), count(*) FILTER (WHERE status = 'error')
                          FROM rate_obs WHERE {w} GROUP BY 1, 2
                          HAVING count(*) FILTER (WHERE status = 'error') > 0.2 * count(*)""").fetchall()
    ostrz("W4", "dni, w których ponad 20% zapytań skończyło się błędem API", len(err),
          [(o, str(d), f"{e}/{n}") for o, d, n, e in err[:5]])
    try:
        unk = con.execute(f"""SELECT DISTINCT hotel_key FROM rate_obs WHERE {w}
                              AND hotel_key NOT IN (SELECT hotel_key FROM properties)""").fetchall()
        ostrz("W5", "obiekty bez opisu w tabeli properties", len(unk), [u[0] for u in unk[:5]])
    except Exception:
        pass
    return out


def raport_md(r):
    L = ["## Kontrola danych (kontrakt)", ""]
    L.append("| Źródło | Odczyty | Od | Do | Obiekty | Błędy API |")
    L.append("| --- | --- | --- | --- | --- | --- |")
    for o, n, a, b, k, e in r["zrodla"]:
        L.append(f"| {o} | {n} | {a} | {b} | {k} | {e} |")
    L.append("")
    if not r["bledy"]:
        L.append("**Błędów: 0.** Dane spełniają kontrakt.")
    for x in r["bledy"]:
        L.append(f"- **Błąd {x['kod']}**: {x['opis']}: {x['n']} wierszy. Przykłady: `{x['przyklady']}`")
    if r["ostrzezenia"]:
        L += ["", "Ostrzeżenia (nie blokują):"]
    for x in r["ostrzezenia"]:
        L.append(f"- {x['kod']}: {x['opis']}: {x['n']}" + (f". Przykłady: `{x['przyklady']}`" if x["przyklady"] else ""))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m portier.testy.kontrakt")
    ap.add_argument("--data", required=True)
    ap.add_argument("--origin", nargs="*", help="tylko te źródła")
    ap.add_argument("--md", help="zapisz raport (Markdown)")
    a = ap.parse_args(argv)
    r = sprawdz(warehouse.connect(a.data), a.origin)
    md = raport_md(r)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)
    return 1 if r["bledy"] else 0


if __name__ == "__main__":
    sys.exit(main())
