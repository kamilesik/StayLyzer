# Etap 0: wspólny magazyn danych SmartPortier

Stan: 2026-12-04. Kod: pakiet `portier/`. Plan całości: dokument „mikroKlimat i SmartPortier: podsumowanie i architektura”.

## Co to jest

Jeden schemat danych dla wszystkich źródeł cen i dostępności, żeby silnik cen (etap 1) i Apartmeter czytały jedno miejsce:

| Tabela | Zawartość |
|---|---|
| `rate_obs` | jedno zapytanie o ofertę obiektu na konkretny pobyt: przyjazd, noce, osoby, jednostki, status, najlepsza cena EUR/noc, portale |
| `properties` | obiekty: własny, konkurenci, rynek w promieniu, pojemność, ocena |
| `weather` | prognozy pogody (data pobrania, dzień prognozy) |
| `demand_class` | klasyfikacja dni z heatmapy TripAdvisor |

Kolumna `origin` mówi, skąd wiersz: `staylyzer_daily`, `monthscan`, `sheet_ceny_dzienne`, `sheet_wolne_pokoje`, `sheet_ceny_los`, `sheet_oblozenie_rynek`. Status `empty` znaczy „brak oferty”, nigdy „zajęte”.

## Gdzie leżą dane

Folder danych (`--data` albo zmienna `PORTIER_DATA`), układ:

```
raw/                 surowe eksporty (np. arkusz .xlsx), niezmienne
clients/<id>.yml     ustawienia klienta (prywatne), szablon: clients/mikroklimat.example.yml
warehouse/<tabela>/origin=<źródło>/month=<RRRR-MM>/part0.parquet
```

Dane prywatne (arkusz, kalendarz i ceny mikroKlimatu, ustawienia klienta) trzymamy w prywatnym repozytorium `smartportier-dane`, nigdy tutaj. To repozytorium zawiera tylko kod i publiczne obserwacje cen.

## Polecenia

```
pip install -r requirements.txt
python -m portier build --staylyzer . --sheet raw/arkusz.xlsx --data ../smartportier-dane
python -m portier stats --data ../smartportier-dane
python -m portier sql "SELECT origin, count(*) FROM rate_obs GROUP BY 1" --data ../smartportier-dane
python -m unittest discover tests
```

Import jest idempotentny: każde źródło przebudowywane jest w całości, ponowny import niczego nie dubluje.

## Przeniesienie na własny serwer

1. `git clone` tego repozytorium i prywatnego repozytorium danych (albo skopiowanie folderu danych).
2. `docker compose run --rm portier stats` (wolumin `./portier-data` = folder danych).

DuckDB czyta pliki Parquet bez instalowania bazy. Gdy będzie potrzebny Postgres (wielu użytkowników naraz), schemat jest w `portier/schema_postgres.sql`, a pliki Parquet ładuje się do niego jednym `COPY`.
