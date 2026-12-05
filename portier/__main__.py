"""Linia poleceń SmartPortier.

  python -m portier build  [--data DIR] [--client ID] [--staylyzer DIR] [--sheet PLIK.xlsx|FOLDER]
  python -m portier stats  [--data DIR]
  python -m portier sql "SELECT ..." [--data DIR]
  python -m portier schema            (odświeża portier/schema_postgres.sql)
  python -m portier sygnaly --miejsce jastarnia [--zrodla kalendarz,pogoda] [--proba] [--data DIR]
  python -m portier sprawdz --miejsce jastarnia [--data DIR]   (czy Trends wyprzedza noclegi wg GUS)

Folder danych: --data albo zmienna PORTIER_DATA (domyślnie ./portier-data).
"""
import argparse
import os
import sys
import time

from portier import schema, warehouse


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def cmd_build(a):
    from portier.ingest import staylyzer
    data = warehouse.data_dir(a.data)
    if a.staylyzer:
        root = os.path.abspath(a.staylyzer)
        for origin, fn in [("staylyzer_daily", staylyzer.daily_rows), ("monthscan", staylyzer.monthscan_rows)]:
            n = warehouse.write_origin("rate_obs", origin, fn(root, a.client), data)
            log(f"rate_obs/{origin}: {n} wierszy")
        n = warehouse.write_origin("properties", "staylyzer_config", staylyzer.property_rows(root, a.client), data)
        log(f"properties/staylyzer_config: {n} wierszy")
    if a.sheet:
        from portier.ingest import sheet
        log(f"wczytuję arkusz: {a.sheet}")
        tabs = sheet.load_tabs(a.sheet)
        log("zakładki: " + ", ".join(f"{k} ({len(v)})" for k, v in tabs.items()))
        rates = sheet.rate_rows(tabs, a.client)
        for origin in sorted({r["origin"] for r in rates}):
            n = warehouse.write_origin("rate_obs", origin, [r for r in rates if r["origin"] == origin], data)
            log(f"rate_obs/{origin}: {n} zapytań")
        for table, origin, rows in [("properties", "sheet", sheet.property_rows(tabs, a.client)),
                                    ("weather", "sheet_pogoda", sheet.weather_rows(tabs, a.client)),
                                    ("demand_class", "sheet_kalendarz", sheet.demand_rows(tabs, a.client))]:
            log(f"{table}/{origin}: {warehouse.write_origin(table, origin, rows, data)} wierszy")
    cmd_stats(a)


def _print(con, q, params=None):
    cur = con.execute(q, params or [])
    cols = [d[0] for d in cur.description]
    rows = cur.fetchall()
    w = [max(len(str(c)), *(len(str(r[i])) for r in rows)) if rows else len(str(c)) for i, c in enumerate(cols)]
    print("  ".join(str(c).ljust(w[i]) for i, c in enumerate(cols)))
    for r in rows:
        print("  ".join(str(v).ljust(w[i]) for i, v in enumerate(r)))


def cmd_stats(a):
    con = warehouse.connect(a.data)
    print("\nObserwacje cen i dostępności (rate_obs):")
    _print(con, """SELECT origin, count(*) AS zapytania, sum((status='ok')::int) AS z_oferta,
                   count(DISTINCT hotel_key) AS obiekty,
                   min(observed_at)::date AS pierwszy_pomiar, max(observed_at)::date AS ostatni_pomiar,
                   min(check_in) AS przyjazd_od, max(check_in) AS przyjazd_do
                   FROM rate_obs GROUP BY origin ORDER BY origin""")
    print("\nPozostałe tabele:")
    _print(con, """SELECT 'properties' AS tabela, count(*) AS wiersze FROM properties
                   UNION ALL SELECT 'weather', count(*) FROM weather
                   UNION ALL SELECT 'demand_class', count(*) FROM demand_class""")


def cmd_sql(a):
    _print(warehouse.connect(a.data), a.query)


def cmd_schema(a):
    path = os.path.join(os.path.dirname(__file__), "schema_postgres.sql")
    with open(path, "w", encoding="utf-8") as f:
        f.write("-- Wygenerowane z portier/schema.py (python -m portier schema). Nie edytuj ręcznie.\n\n"
                + schema.postgres_ddl())
    print(path)


def cmd_sygnaly(a):
    from portier.sygnaly import zbierz
    srcs = [x.strip() for x in a.zrodla.split(",")] if a.zrodla else None
    failed = zbierz.run(a.miejsce, srcs, a.data, proba=a.proba)
    if failed:
        print("Źródła z błędem: " + ", ".join(failed))
        if a.strict:
            sys.exit(1)


def cmd_sprawdz(a):
    from portier.sygnaly import sprawdz
    sprawdz.main(a.miejsce, a.data)


def main(argv=None):
    p = argparse.ArgumentParser(prog="portier")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="zbuduj lub przebuduj magazyn danych")
    b.add_argument("--client", default="mikroklimat")
    b.add_argument("--staylyzer", help="folder repozytorium StayLyzer (data/obs, data/monthscan)")
    b.add_argument("--sheet", help="eksport arkusza .xlsx albo folder z CSV zakładek")
    s = sub.add_parser("stats")
    q = sub.add_parser("sql")
    q.add_argument("query")
    sub.add_parser("schema")
    g = sub.add_parser("sygnaly", help="pobierz sygnały popytu (kalendarz, pogoda, Trends, GUS)")
    g.add_argument("--miejsce", default="jastarnia", help="id z portier/miejsca/ albo ścieżka do pliku .yml")
    g.add_argument("--zrodla", help="lista źródeł po przecinku (domyślnie wszystkie)")
    g.add_argument("--proba", action="store_true", help="tylko pobierz i pokaż, bez zapisu")
    g.add_argument("--strict", action="store_true", help="kod wyjścia 1, gdy któreś źródło zawiedzie")
    c = sub.add_parser("sprawdz", help="czy Google Trends wyprzedza noclegi wg GUS")
    c.add_argument("--miejsce", default="jastarnia")
    for x in (b, s, q, g, c):
        x.add_argument("--data")
    a = p.parse_args(argv)
    {"build": cmd_build, "stats": cmd_stats, "sql": cmd_sql, "schema": cmd_schema,
     "sygnaly": cmd_sygnaly, "sprawdz": cmd_sprawdz}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
