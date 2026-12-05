"""Zapis i odczyt danych: pliki Parquet w folderze danych + DuckDB jako silnik zapytań.

Układ folderu (PORTIER_DATA):
    raw/                          surowe pliki źródłowe (np. eksport arkusza), niezmienne
    warehouse/<tabela>/origin=<źródło>/month=<RRRR-MM>/part.parquet

Każde źródło jest przebudowywane w całości (idempotentnie): ponowny import tego samego
źródła daje te same pliki, więc nic się nie dubluje. Przeniesienie na serwer: skopiuj
folder danych; DuckDB czyta go bez instalowania bazy. Jeśli kiedyś potrzebny będzie
Postgres, schemat jest w portier/schema_postgres.sql, a pliki Parquet ładuje się jednym COPY.
"""
import csv
import os
import shutil
import tempfile
from datetime import date, datetime

import duckdb

from portier import schema

DEFAULT_DATA = "portier-data"


def data_dir(path=None):
    p = path or os.environ.get("PORTIER_DATA") or DEFAULT_DATA
    os.makedirs(p, exist_ok=True)
    return os.path.abspath(p)


def _fmt(v):
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(v, date):
        return v.isoformat()
    return v


def write_origin(table, origin, rows, data=None):
    """Zastępuje wszystkie dane jednego źródła w tabeli. rows: lista słowników."""
    data = data_dir(data)
    cols = schema.columns(table)
    base = os.path.join(data, "warehouse", table, f"origin={origin}")
    if os.path.isdir(base):
        shutil.rmtree(base)
    if not rows:
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "rows.csv")
        with open(src, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(cols + ["month"])
            for r in rows:
                ts = r.get("observed_at")
                month = ts.strftime("%Y-%m") if isinstance(ts, (date, datetime)) else str(ts or "")[:7]
                w.writerow([_fmt(r.get(c)) for c in cols] + [month])
        types = {c: t for c, t, _ in schema.TABLES[table]}
        types["month"] = "VARCHAR"
        con = duckdb.connect()
        con.execute(f"CREATE TABLE src AS SELECT * FROM read_csv(?, header=true, columns={types!r}, "
                    "nullstr='', quote='\"')", [src])
        os.makedirs(base, exist_ok=True)
        sel = ", ".join(f"CAST({c} AS {t}) AS {c}" for c, t, _ in schema.TABLES[table])
        if "observed_at" in cols:   # dane w czasie: osobny plik na miesiąc pomiaru
            con.execute(f"COPY (SELECT {sel}, month FROM src ORDER BY observed_at) TO '{base}' "
                        "(FORMAT parquet, PARTITION_BY (month), OVERWRITE_OR_IGNORE, FILENAME_PATTERN 'part{i}')")
        else:                       # słowniki: jeden plik
            con.execute(f"COPY (SELECT {sel} FROM src) TO '{os.path.join(base, 'part0.parquet')}' (FORMAT parquet)")
        con.close()
    return len(rows)


def connect(data=None):
    """Połączenie DuckDB z widokami na wszystkie tabele (puste widoki, jeśli brak danych)."""
    data = data_dir(data)
    con = duckdb.connect()
    for table, cols in schema.TABLES.items():
        pattern = os.path.join(data, "warehouse", table, "**", "*.parquet")
        has = bool(con.execute("SELECT count(*) FROM glob(?)", [pattern]).fetchone()[0])
        if has:
            con.execute(f"CREATE VIEW {table} AS SELECT {', '.join(c for c, _, _ in cols)} "
                        f"FROM read_parquet('{pattern}', hive_partitioning=false, union_by_name=true)")
        else:
            body = ", ".join(f"CAST(NULL AS {t}) AS {c}" for c, t, _ in cols)
            con.execute(f"CREATE VIEW {table} AS SELECT {body} WHERE false")
    return con


def read_origin(table, origin, data=None):
    """Wszystkie wiersze jednego źródła jako lista słowników (pusta, jeśli brak plików)."""
    data = data_dir(data)
    pattern = os.path.join(data, "warehouse", table, f"origin={origin}", "**", "*.parquet")
    con = duckdb.connect()
    if not con.execute("SELECT count(*) FROM glob(?)", [pattern]).fetchone()[0]:
        return []
    cols = schema.columns(table)
    cur = con.execute(f"SELECT {', '.join(cols)} FROM read_parquet('{pattern}', hive_partitioning=false, "
                      "union_by_name=true)")
    out = [dict(zip(cols, r)) for r in cur.fetchall()]
    con.close()
    return out


def upsert_origin(table, origin, rows, key, data=None):
    """Dopisuje wiersze do źródła; wiersz o tym samym kluczu (krotka kolumn `key`) zastępuje stary.

    Dla danych, które przyrastają (prognozy pogody, kolejne pobrania Trends), zamiast przebudowy
    całego źródła z plików surowych. Zwraca liczbę wierszy po scaleniu.
    """
    def k(r):
        return tuple(str(r.get(c)) for c in key)
    merged = {k(r): r for r in read_origin(table, origin, data)}
    for r in rows:
        merged[k(r)] = r
    return write_origin(table, origin, list(merged.values()), data)
