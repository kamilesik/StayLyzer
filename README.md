# StayLyzer

> **Stan na 31.12.2026:** codzienne zbieranie cen i publikowanie panelu są wyłączone. Dane kończą się na 21.12.2026. Opis niżej pokazuje, jak uruchomić narzędzie u siebie.

Darmowe narzędzie dla właścicieli obiektów noclegowych: wybierasz kilka obiektów, a StayLyzer codziennie sprawdza ich ceny i pokazuje je w czytelnym panelu w przeglądarce. Ceny pochodzą z TripAdvisor (Booking.com, Agoda i inne portale) przez darmowe API [Xotelo](https://xotelo.com).

Panel (po polsku): kalendarz cen, pasmo rynku z Twoją ceną, dostępność konkurencji, wpływ długości pobytu, zmiana ceny jednego terminu w czasie oraz lista ostatnich zmian.

## Jak uruchomić (bez serwera, za darmo)

1. Zrób **Fork** tego repozytorium na swoje konto GitHub (albo użyj własnego).
2. W pliku `config.yml` (ikona ołówka w GitHubie) wpisz swoje obiekty. Klucz hotelu bierzesz z adresu na TripAdvisor (część `g...-d...`) albo wpisujesz `search: "nazwa miejscowość"`, a narzędzie znajdzie go samo.
3. **Settings → Actions → General → Workflow permissions**: wybierz *Read and write permissions*.
4. **Settings → Pages → Source**: wybierz *GitHub Actions*.
5. Zakładka **Actions → Zbieranie cen → Run workflow**. Pierwszy przebieg trwa kilkanaście do kilkudziesięciu minut.
6. Panel jest pod adresem `https://TWOJA-NAZWA.github.io/NAZWA-REPOZYTORIUM/`. Dalej wszystko dzieje się automatycznie raz dziennie.

## Jak to działa

- `staylyzer/collector.py` pobiera ceny zgodnie z `config.yml` i dopisuje je do `data/obs/RRRR-MM.csv`. Terminy bliskie są odświeżane codziennie, dalsze rzadziej (sekcja `zones`), terminy kluczowe codziennie.
- `staylyzer/export.py` buduje `docs/data.json` dla panelu `docs/index.html`.
- `.github/workflows/collect.yml` uruchamia to codziennie i publikuje panel na GitHub Pages.

Test bez internetu: `STAYLYZER_MOCK=1 python -m staylyzer.collector && python -m staylyzer.export`, potem `python -m http.server --directory docs`.

## Ograniczenia, o których warto wiedzieć

- Xotelo jest nieoficjalnym, darmowym API bez gwarancji ciągłości i bez publicznych limitów. Kolektor ogranicza tempo zapytań.
- Ceny są w EUR (PLN nie jest obsługiwany), panel przelicza je kursem NBP.
- „Brak oferty” nie znaczy „zajęte”: to może być minimalny pobyt, zamknięta sprzedaż albo brak oferty na daną liczbę osób.
- W publicznym repozytorium dane są widoczne dla każdego. Nie wgrywaj tu własnych rezerwacji ani danych finansowych.
