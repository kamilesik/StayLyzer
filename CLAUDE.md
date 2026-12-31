# CLAUDE.md: wskazówki dla pracy w tym repozytorium

Repozytorium zawiera dwie powiązane części:

1. **StayLyzer** (kolektor cen Xotelo + panel GitHub Pages): `staylyzer/`, `config.yml`, `data/`, `docs/`, `.github/workflows/`. Opis w `README.md`.
2. **SmartPortier / Apartmeter** (strona hubu + narzędzie raportu cen, prototypy): katalog `smartportier/`.

**Stan (31.12.2026):** kolektor i automatyczne zadania są wyłączone od 21.12.2026. Rozwijana będzie tylko strona firmy z bezpłatnymi narzędziami. Panel i silnik cen są w osobnym, prywatnym repozytorium.

`smartportier/HANDOFF.md` opisuje stan z 4.12.2026. To mapa plików i historia, a nie aktualny plan. Wersja bazowa jest oznaczona tagiem git `wersja-bazowa`. Zmiany wysyłaj tylko za zgodą właściciela.

## Zasady pracy
- Rozmawiaj po polsku z właścicielem (Kamil Bławat). Interfejs produktów po polsku.
- Przed zmianą jakiejkolwiek metryki, wykresu lub wniosku w raporcie przeczytaj `smartportier/docs/zasady-analizy-danych-i-wnioskow.md` i przejdź jego checklistę (pkt 10). Najważniejsze: porównuj tylko ten sam dzień przyjazdu, tę samą długość pobytu i wspólne dni; przy przełomie miesięcy licz osobno; „brak oferty” to nie „zajęte”; podawaj liczbę dni (n).
- Źródłem prawdy dla prototypów są pliki w `smartportier/prototyp/`, nie skrypty w `smartportier/narzedzie-generator/` (archiwum).
- Pliki `.dc.html` to format Design canvas z claude.ai (szablon z dziurami `{{a.b}}` + klasa `DCLogic`); bez środowiska artefaktu się nie wyrenderują (patrz HANDOFF pkt 6).
- Nie dodawaj danych rezerwacji ani danych finansowych właściciela do tego repozytorium (jest publiczne).
- Zapytania do Xotelo kosztują: nie zwiększaj liczby zapytań bez przeliczenia budżetu (`config.yml`: `max_queries_per_run`, strefy).
- Nie twierdź, że coś działa, jeśli nie sprawdziłeś tego w przeglądarce lub testem; widoku mobilnego strony głównej jeszcze nie sprawdzano.
