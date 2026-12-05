# Profil konkurencji (wersja automatyczna)

Plan i uzasadnienie: dokument „Profil konkurencji w dynamicznych cenach: analiza i plan” (5 grudnia 2026 r.).
Ta wersja działa bez ręcznego wpisywania danych.

## Jak to działa

1. `python -m portier.profil.zbierz --miejscowosc jastarnia` pobiera dane publiczne do `data/profil/jastarnia/`:
   lista obiektów z Xotelo (typ, współrzędne, ocena i liczba opinii z Tripadvisora) oraz brzeg morza, tory
   i główne drogi z OpenStreetMap. Workflow „Profil konkurencji (dane publiczne)” robi to raz w miesiącu.
2. `python -m portier.profil.ocena --miejscowosc jastarnia --client <klient.yml> --data <magazyn> --out profil.json --html konkurencja.html`
   liczy cechy, wynik podobieństwa 0–100, pewność, klasę i uzasadnienie dla każdego monitorowanego obiektu
   oraz listę kandydatów do monitoringu (obiekty do 1 km). Katalog cech i wagi: `portier/profil/cechy.yml`.
3. `python -m portier.report ... --profil profil.json` przekazuje wagi do silnika cen.

## Wpływ na ceny

- Mediana ceny rynku, sygnał „rynek” i podaż wolnych miejsc są ważone: bezpośrednia konkurencja 1,
  pośrednia 0,5, „za mało danych” 0,5, punkt odniesienia (hotele) i nieporównywalne 0.
- Gdy w danym terminie sprzedają mniej niż 3 obiekty z wagą większą od zera, silnik liczy wszystkich po równo
  (jak przed profilem). Raport cen podaje, w ilu nocach tak było.
- Stan na 5 grudnia 2026 r.: większość bezpośredniej konkurencji nie sprzedaje jeszcze sezonu 2027, więc wagi
  jeszcze nie zmieniają propozycji cen. Zadziałają same, gdy konkurenci otworzą sprzedaż.

## Ograniczenia tej wersji

- Odległości w linii prostej, nie pieszo. Brzeg przypisujemy do akwenu po kierunku wody (`miejscowosci.yml`).
- Typ obiektu z nazwy i z typu w serwisie Tripadvisor bywa nieprecyzyjny; popraw ręcznie przez `przypnij`/`wyklucz`.
- Brak ocen z Booking.com i Google, udogodnień, widoku i standardu: pewność wyniku wynosi około 30%.
- Obiekty bez współrzędnych w Xotelo (dziś Blue Apart, Sun & Sea) mają klasę „za mało danych”.
