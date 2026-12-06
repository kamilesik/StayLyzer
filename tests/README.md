# Stały zestaw testów silnika cen

Zestaw rośnie razem z systemem i nigdy nie jest budowany od nowa. Każda duża zmiana (nowy sygnał,
import historii rezerwacji, nowy klient) wchodzi na `main` dopiero wtedy, gdy cały zestaw przechodzi,
a każda różnica w wynikach jest opisana i zaakceptowana przez właściciela.

## Przebiegi

| Przebieg | Co zawiera | Gdzie | Kiedy |
| --- | --- | --- | --- |
| Szybki | testy w `tests/` (jednostkowe, scenariusze, niezmienniki, wzorce syntetyczne) | to repozytorium, workflow „SmartPortier testy” | każdy PR i push |
| Pełny | szybki + wzorce na prawdziwych danych każdego klienta (+ test wsteczny, krok 3) | prywatne repozytorium danych, workflow „Testy silnika” | przed scaleniem dużej zmiany, raz w tygodniu |

Uruchomienie lokalne:

```
pip install -r requirements.txt -r requirements-test.txt
python -m pytest tests
```

## Zasady

- Dane w testach tego repozytorium są zawsze zmyślone. Prawdziwe dane i wzorce na nich leżą tylko
  w prywatnym repozytorium klienta.
- Ten sam test daje zawsze ten sam wynik: stała data „stan na” (`as_of`), bez `date.today()` w asercjach,
  bez losowości bez stałego ziarna.
- Testu się nie usuwa. Jeśli zachowanie ma się zmienić, test zmienia się w tym samym PR z opisem powodu.

## Pliki wzorcowe (regresja)

Wzorzec to pełny wynik silnika (`python -m portier.report ... --as-of RRRR-MM-DD --json`) zapisany dla
zamrożonych danych. Narzędzie: `portier/testy/wzorzec.py`.

```
# porównanie dwóch wyników
python -m portier.testy.wzorzec porownaj wzorzec.json nowy.json --md roznice.md
# wszystkie wzorce klienta z manifestu (prywatne repozytorium)
python -m portier.testy.wzorzec sprawdz --manifest testy/wzorce.yml --data . --md roznice.md
# nowe wzorce, dopiero po akceptacji raportu różnic
python -m portier.testy.wzorzec zapisz --manifest testy/wzorce.yml --data .
```

Kod wyjścia `sprawdz`: 0 = zgodne, 1 = są różnice (raport mówi, które noce, o ile i z jakiego powodu).

## Procedura dużej zmiany

1. Pełny przebieg na obecnym `main` (wzorce = stan „przed”).
2. Zmiana na osobnej gałęzi, PR.
3. Pełny przebieg na gałęzi (`code_ref` = nazwa gałęzi): raport różnic.
4. Akceptacja raportu przez właściciela, scalenie, zapis nowych wzorców.

## Scenariusze rynkowe (`tests/scenariusze/`)

Scenariusz to plik YAML: sztuczny rynek o znanej prawdzie (generator `portier/testy/rynek.py`) i oczekiwany
wynik silnika (`portier/testy/scenariusze.py`, opis wszystkich pól na początku pliku). Numer scenariusza
jest stały, a nazwa pliku zaczyna się od numeru (`S24-nazwa.yml`).

Pole `znany_blad` oznacza, że scenariusz wykazuje błąd, którego jeszcze nie poprawiono. Test oczekuje
wtedy porażki (xfail). Gdy błąd zostanie poprawiony, test zgłosi błąd „scenariusz przechodzi”: trzeba
usunąć pole `znany_blad` w tym samym PR, więc poprawka zawsze zostawia ślad.

Szybkie sprawdzenie jednego scenariusza:

```
python -m pytest tests/test_scenariusze.py -k S02 -v
```

## Niezmienniki (`tests/test_niezmienniki.py`)

Własności prawdziwe dla każdego rynku, sprawdzane na losowych rynkach ze stałymi ziarnami (powtarzalnie):
limit zmiany profilu, granice ceny właściciela (min/max), skala cen (waluta), kolejność obiektów, droższy rynek i mniej wolnych miejsc nie
obniżają rekomendacji, inne portale i błędy API bez wpływu, sygnał rynku z co najmniej 3 obiektów.

## Kontrola danych (`portier/testy/kontrakt.py`)

Każde źródło danych przechodzi kontrolę przed użyciem: wymagane pola, statusy, zakresy (noce, osoby,
lokale, cena Booking.com 10–3000 EUR), format ofert, odczyty dla minionych przyjazdów (błędy, blokują)
oraz duplikaty, luki w dniach odczytów, skoki cen, dni z dużą liczbą błędów API, obiekty bez opisu
(ostrzeżenia). Nowy import sprawdza się w pustym, tymczasowym folderze danych przed zapisem do magazynu.

```
python -m portier.testy.kontrakt --data FOLDER_DANYCH --md kontrakt.md
```

## Test wsteczny (`portier/testy/wstecz.py`)

Silnik liczony „na dzień X” na danych arkusza (od 12.08.2026), porównany z tym, co rynek zrobił później.
Miary M1–M7 z planu testów; każdy obiekt z dużą liczbą ofert po kolei gra właściciela. Dane są prywatne,
więc test biegnie tylko w prywatnym repozytorium (workflow „Testy silnika”). Tutaj jest test narzędzia
na zmyślonym arkuszu.

## Pakiet klienta (prywatne repozytorium)

- `testy/wzorce.yml` + `testy/wzorce/`: wzorce wyniku silnika na prawdziwych danych klienta. Nowy klient:
  `python -m portier.testy.wzorzec dodaj --manifest testy/wzorce.yml --data . --nazwa <id>-<data>
  --klient clients/<id>.yml --as-of <data> --fx <kurs>`.
- `testy/scenariusze/`: scenariusze z ustawieniami klienta (te same pola co publiczne),
  `python -m portier.testy.scenariusze testy/scenariusze`.

## Jak dodać test

- Nowa sytuacja rynkowa: nowy plik w `tests/scenariusze/` (skopiuj podobny scenariusz i zmień).
- Nowa własność ogólna: funkcja w `tests/test_niezmienniki.py`.
- Test jednostkowy: funkcja `test_...` w `tests/test_*.py` (pytest); dane w pamięci pomocnikami
  z `tests/test_audyt.py` (`_row`, `_season_rows`) i tymczasowy magazyn (`tmp_path`).
