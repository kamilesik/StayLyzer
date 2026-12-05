"""Schemat danych SmartPortier (wersja 1).

Jedna tabela faktów `rate_obs`: jedno zapytanie o ofertę obiektu na konkretny pobyt.
Wszystkie źródła (codzienny kolektor, skan sezonu, arkusz Google) trafiają do niej w tym
samym kształcie, więc analiza i silnik cen nie muszą wiedzieć, skąd przyszedł wiersz.

Ten sam schemat jest zapisany jako SQL dla Postgresa w portier/schema_postgres.sql,
na wypadek przeniesienia bazy na serwer.
"""

SCHEMA_VERSION = 1

# (nazwa, typ DuckDB, opis)
RATE_OBS = [
    ("client_id", "VARCHAR", "klient, np. mikroklimat; dane publiczne rynku: 'rynek'"),
    ("origin", "VARCHAR", "skąd wiersz: staylyzer_daily, monthscan, sheet_ceny_dzienne, ..."),
    ("observed_at", "TIMESTAMP", "kiedy zapytano (czas Polski); dla dziennych danych 00:00"),
    ("hotel_key", "VARCHAR", "klucz TripAdvisor g...-d..."),
    ("check_in", "DATE", "dzień przyjazdu"),
    ("nights", "INTEGER", "długość pobytu"),
    ("adults", "INTEGER", "liczba osób w zapytaniu (łącznie)"),
    ("rooms", "INTEGER", "liczba jednostek w zapytaniu (sonda wolnych jednostek)"),
    ("status", "VARCHAR", "ok | empty | error; empty = brak oferty, NIE oznacza 'zajęte'"),
    ("price_eur", "DOUBLE", "najlepsza cena za noc za jednostkę, EUR"),
    ("n_offers", "INTEGER", "liczba portali z ofertą"),
    ("offers", "VARCHAR", "portal=cena|portal=cena"),
    ("fx_eur_pln", "DOUBLE", "kurs EUR/PLN zapisany przy pomiarze, jeśli był"),
    ("err", "VARCHAR", "komunikat błędu API"),
    ("ref", "VARCHAR", "identyfikator okna/kotwicy ze źródła (okno_id, kotwica_id, id skanu)"),
]

PROPERTIES = [
    ("client_id", "VARCHAR", ""),
    ("hotel_key", "VARCHAR", ""),
    ("name", "VARCHAR", ""),
    ("role", "VARCHAR", "own | competitor | benchmark | market"),
    ("distance_km", "DOUBLE", "odległość od obiektu klienta"),
    ("capacity_units", "INTEGER", "liczba jednostek, jeśli znana"),
    ("rating", "DOUBLE", ""),
    ("n_reviews", "INTEGER", ""),
    ("kind", "VARCHAR", "typ obiektu wg TripAdvisor"),
    ("source", "VARCHAR", "skąd wiersz"),
]

WEATHER = [
    ("client_id", "VARCHAR", ""),
    ("origin", "VARCHAR", ""),
    ("observed_at", "TIMESTAMP", "kiedy pobrano prognozę"),
    ("forecast_date", "DATE", "dzień, którego dotyczy prognoza"),
    ("lead_days", "INTEGER", "ile dni naprzód"),
    ("temp_max_c", "DOUBLE", ""),
    ("temp_min_c", "DOUBLE", ""),
    ("precip_mm", "DOUBLE", ""),
    ("wind_max_kmh", "DOUBLE", ""),
    ("wmo_code", "INTEGER", ""),
    ("description", "VARCHAR", ""),
]

DEMAND_CLASS = [  # Kalendarz_miesieczny (heatmap TripAdvisor)
    ("client_id", "VARCHAR", ""),
    ("origin", "VARCHAR", ""),
    ("observed_at", "TIMESTAMP", ""),
    ("hotel_key", "VARCHAR", ""),
    ("method", "VARCHAR", "heatmap | rates_probe"),
    ("day", "DATE", ""),
    ("label", "VARCHAR", "cheap/average/high lub dostepny/niedostepny"),
    ("price_eur", "DOUBLE", ""),
]

TABLES = {
    "rate_obs": RATE_OBS,
    "properties": PROPERTIES,
    "weather": WEATHER,
    "demand_class": DEMAND_CLASS,
}

# Tabele sygnałów popytu: każdy moduł w portier/sygnaly/ definiuje własne TABLES.
SIGNAL_MODULES = ["kalendarz", "pogoda", "trends", "gus"]
for _m in SIGNAL_MODULES:
    try:
        _mod = __import__(f"portier.sygnaly.{_m}", fromlist=["TABLES"])
    except ModuleNotFoundError as _e:
        if _e.name != f"portier.sygnaly.{_m}":
            raise
        continue
    TABLES.update(getattr(_mod, "TABLES", {}))


def columns(table):
    return [c[0] for c in TABLES[table]]


def postgres_ddl():
    pg = {"VARCHAR": "text", "TIMESTAMP": "timestamp", "DATE": "date",
          "INTEGER": "integer", "DOUBLE": "double precision"}
    out = []
    for name, cols in TABLES.items():
        body = ",\n".join(f"  {c} {pg[t]}" for c, t, _ in cols)
        out.append(f"CREATE TABLE IF NOT EXISTS {name} (\n{body}\n);")
    out.append("CREATE INDEX IF NOT EXISTS rate_obs_lookup ON rate_obs "
               "(client_id, hotel_key, check_in, nights, observed_at);")
    return "\n\n".join(out) + "\n"
