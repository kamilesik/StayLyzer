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

## Jak dodać test

Test to funkcja `test_...` w pliku `tests/test_*.py` (pytest). Dane buduje się w pamięci pomocnikami
z `tests/test_audyt.py` (`_row`, `_season_rows`) i zapisuje do tymczasowego magazynu (`tmp_path`).
W kroku 2 dojdzie generator rynku, w którym scenariusz to plik z danymi i oczekiwanym wynikiem.
