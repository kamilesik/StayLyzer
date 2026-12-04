# Nowe narzędzie do monitoringu konkurencji: audyt, luki w danych, architektura

Data: 2026-12-03. Cel: (1) uruchomić od razu monitoring konkurencji na lato 2027, (2) zbudować darmowe, łatwe w uruchomieniu narzędzie dla właścicieli obiektów: wybierasz kilka obiektów i zaczynasz je monitorować.

## 0. Streszczenie i rekomendacja

- Obecny system działa i zebrał dobre dane (40 937 cen, 82 629 testów liczby pokoi, 5 704 cen wg długości pobytu, 2 966 sprawdzeń rynku). Ma jednak **trzy ograniczenia, które są po naszej stronie, a nie po stronie API**: horyzont 47 dni, tylko 2–3 noce i stałe 4 osoby w 1 pokoju.
- **Nowe odkrycie z testów API (3.12.2026):** Xotelo zwraca ceny na terminy oddalone o co najmniej **360 dni** (sprawdziłem do 28.11.2027). Blue Apart ma już ceny na lato 2027. Można więc zacząć monitorować lato **od razu**.
- **Google Sheets przestaje wystarczać.** Limit to 10 mln komórek na cały plik. Dziś zajmujemy ok. 1,9 mln (ok. 18%) po 4 miesiącach z horyzontem 47 dni. Monitoring całego roku do przodu zapełni arkusz w kilka miesięcy.
- **Rekomendacja:** jeden program (kolektor + baza SQLite + panel w przeglądarce), pakowany jako obraz Docker i jako wariant „bez serwera” na GitHub Actions + GitHub Pages. Kreator pierwszego uruchomienia: wpisz nazwę swojego obiektu, wybierz konkurentów z mapy, wybierz profil („lato”, „cały rok”), start.
- **Natychmiast (Faza 0, bez czekania na nowe narzędzie):** uruchomić prosty kolektor lata 2027 (sekcja 4), który zapisuje do pliku, a nie do arkusza.

(Stan realizacji, 2026-12-04: Faza 0 wykonana w wariancie 0B: kolektor Python + GitHub Actions w repo `kamilesik/staylyzer`, skan sezonu 2027 wykonany; patrz `smartportier/HANDOFF.md`.)

## 1. Audyt obecnego narzędzia

### 1.1 Co dokładnie zbieramy

| Moduł | Kiedy | Zakres | Goście | Zapytań | Wynik |
|---|---|---|---|---|---|
| dailyPriceCheck | codziennie 8:00 | 9 obiektów × 44 terminy (W1–W10 stałe terminy sezonowe, W11–W44 kroczące 1–14 dni naprzód oraz 21, 28, 35 dni) | 4 dorosłych, 1 pokój | ok. 396 | cena za noc z każdego portalu (Booking.com, Agoda, Vio) albo „NIE” |
| capacitySweep | codziennie 8:30 | te same obiekty i terminy, rosnąca liczba pokoi 1…8 do pierwszego „NIE” | pokoje × 4 dorosłych (do 32 osób) | do ok. 3 000 (82 629 wierszy w 4 miesiące, ok. 740/dzień) | sufit liczby pokoi z ofertą (zastępcze oszacowanie podaży) |
| marketAvailabilityCheck | codziennie 8:45 | 63 obiekty w promieniu 2,5 km, jeden termin na obiekt dziennie (od 2.10) | 2 dorosłych, 1 pokój | ok. 50 | tylko „jest oferta / brak oferty” |
| losLadderCheck | poniedziałki 9:15 | 9 obiektów × 6 dat przyjazdu × 9 długości pobytu (1, 2, 3, 4, 5, 6, 7, 10, 14 nocy) | 4 dorosłych, 1 pokój | 486 tygodniowo | ceny wg długości pobytu (ostatni wpis 28.9, kotwice wygasły) |
| monthlyCalendarCheck | 1. dnia miesiąca | mapa „tanio/średnio/drogo” z TripAdvisor | brak | 9 + próbki | działa tylko dla Wydma Las i Blue Apart |
| refreshRadiusList | 1. dnia miesiąca | lista obiektów w promieniu 2,5 km (ocena, liczba opinii, odległość) | brak | kilka | 63 obiekty |
| weatherForecastCheck | codziennie 8:10 | prognoza 16 dni (Open-Meteo) | brak | 1 | temperatura, opady, wiatr |

Infrastruktura: Google Apps Script (limit 6 minut na przebieg, obejście przez punkty kontrolne i samo-planowanie co 2 minuty), 300 ms przerwy między zapytaniami, kurs EUR/PLN z NBP. Wszystko w jednym arkuszu Google.

### 1.2 Ograniczenia, które sami sobie narzuciliśmy

- **Horyzont 47 dni.** Okna terminowe sięgają kilku tygodni naprzód. To decyzja konfiguracji, a nie limit API.
- **Tylko pobyty 2–3 noce codziennie**, dłuższe (do 14) raz w tygodniu w 6 datach. Typowy pobyt w lecie to 7 nocy od soboty do soboty, a tego nie mierzymy wcale.
- **Stałe 4 osoby w 1 pokoju.** Mały obiekt dla 2–3 osób nie zwróci oferty na 4 osoby i wygląda jak „zajęty” albo „zamknięty”. To może zaniżać dostępność konkurentów z mniejszymi apartamentami (np. Willa Cove nie miała żadnej oferty przez 5 miesięcy; przyczyną może być pojemność, a nie obłożenie, ale tego nie sprawdziliśmy).
- **Jedno zapytanie = jeden stan na godzinę 8:00.** Nie widzimy zmian w ciągu dnia, ale dzienny odczyt wystarcza do cen.
- **„NIE” nie rozróżnia przyczyn:** wyprzedane, zamknięte, za krótki pobyt, obiekt nie wysyła cen, błąd API albo opóźnienie pamięci podręcznej. Dziś błąd i brak oferty zapisujemy tak samo.
- **Test liczby pokoi jest drogi i mało wiarygodny:** do 8 zapytań na obiekt i termin, a wynik nasyca się na 7–8 (prawdopodobny limit portali, ok. 28–32 osoby).
- **Jeden profil własnego obiektu** („Apartament 1”), mimo że masz kilka apartamentów.
- **Dane w arkuszu:** brak indeksów, brak historii zmian ceny jako zdarzeń, ręczne okna terminowe, wyniki trudne do filtrowania bez formuł.

### 1.3 Co sprawdziłem w API (3.12.2026, przez przeglądarkę)

- **Dokumentacja Xotelo:** punkty `/rates`, `/heatmap`, `/list`, `/search`. W `/rates`: do 8 pokoi, do 32 dorosłych, opcjonalnie `age_of_children` (wiek dzieci 0–17). Dokumentacja nie podaje limitów zapytań, warunków użytkowania ani cennika.
- **Waluta:** PLN nie jest obsługiwany. Dozwolone: USD, GBP, EUR, CAD, CHF, AUD, JPY, CNY, INR, THB, BRL, HKD, RUB, BZD. Dlatego pobieramy w EUR i przeliczamy kursem NBP.
- **Horyzont dat:** udane odpowiedzi dla terminów +30, +60, … +360 dni (do 28.11.2027). Blue Apart zwróciło ceny na każdy z tych terminów (np. 1.7.2027: 145 €, 31.7.2027: 173 €, 30.8.2027: 108 € za noc przy pobycie 3 nocy). Wydma Las zwróciło pustą listę na 1.7, 31.7 i 30.8.2027 (przyczyna nie do ustalenia z jednego zapytania: wyprzedane, zamknięte albo brak dystrybucji), ale ceny na wrzesień i inne miesiące. **Corka Rybaka i Apartamenty Relax: pusta lista na wszystkie 12 testowanych dat** (od 2.1 do 28.11.2027), więc dla 4 osób/1 pokój nie dostajemy od nich cen do przodu.
- **Maksymalna długość pobytu:** `chk_out` musi być wcześniej niż miesiąc kalendarzowy po `chk_in`. Dla przyjazdu 12.7 działa 30 nocy (wyjazd 11.8) i błąd dla 31; dla przyjazdu 14.9 błąd już dla 30 nocy (wyjazd 14.10). W praktyce to 28–30 nocy zależnie od daty.
- **Minimalny pobyt da się wywnioskować:** Wydma Las na 14.9.2027 nie zwróciło oferty na 1 noc, ale zwróciło na 2 i kolejne (min. 2 noce).
- **Cena za noc zależy od długości pobytu.** Blue Apart, przyjazd 12.7.2027: 1 noc 218 €, 2 noce 184 €, 3 noce 173 €, 5 nocy 164 €, 7 nocy 160 €, 10 nocy 157 €, 14 nocy 155 €, 28 nocy 153 €. Wydma Las, przyjazd 14.9.2027: 2 noce 124 €, 3 noce 112 €, 5 nocy 103 €, 7 nocy 98 €, 10 nocy 95 €, 14 nocy 93 €, 21 nocy 87 €, 28 nocy 82 € (28 nocy to o ok. 34% mniej za noc niż 2 noce).
- **Odpowiedź API zawiera tylko:** portal, kod, cenę za pokój za noc. Brak: polityki anulacji, opłat dodatkowych, rodzaju pokoju, liczby wolnych pokoi.

Uwaga: test zrobiłem na kilku punktach, nie jest to pełna mapa. Zachowanie API dla bardzo odległych dat może się zmieniać.

## 2. Czego nam brakuje (priorytety)

**Priorytet A, wpływ na decyzje cenowe**
1. **Krzywa cen do przodu na 12 miesięcy** (dla lata: codzienne terminy czerwiec–wrzesień 2027), zamiast okna 47 dni.
2. **Pobyty tygodniowe (7 nocy) i dłuższe (10, 14, 21, 28 nocy)** w sezonie, plus 1 noc.
3. **Wniosek o minimalnym pobycie konkurenta** z drabiny 1…7 nocy dla każdej daty (najkrótszy pobyt z ofertą).
4. **Pojemność jednostki każdego konkurenta** (ile osób) wyznaczona raz na obiekt przez wyszukiwanie binarne po liczbie osób (1…32), a potem monitoring dla właściwej liczby osób. To naprawia ewentualne fałszywe „NIE” dla małych obiektów, co sprawdzimy na Corka Rybaka i Relax (puste odpowiedzi na całe 2027).
5. **Zmiany ceny jako zdarzenia** (cena spadła o 12% dla terminu X) oraz **zdarzenia wyprzedania** (oferta zniknęła). Z zapisu codziennego da się odtworzyć tempo wyprzedawania terminów.
6. **Rozróżnienie błędu i braku oferty** w zapisie (status zapytania).

**Priorytet B, głębsza analiza**
7. **Ceny dla 2 i 6 osób** oraz z dziećmi (`age_of_children`), żeby zobaczyć dopłaty za osobę.
8. **Różnice między portalami** (Booking.com vs Agoda vs Vio) i który jest najtańszy.
9. **Oceny i liczba opinii w czasie** (z `/list`, co tydzień). Przyrost opinii jest zastępczym wskaźnikiem liczby rezerwacji.
10. **Kalendarz zdarzeń:** święta ustawowe i długie weekendy (obliczane), terminy wakacji w województwach (plik roczny), lokalne imprezy (lista do uzupełnienia).
11. **Własne dane:** import rezerwacji z Booking.com (CSV) i kalendarz iCal, żeby policzyć obłożenie, tempo rezerwacji i cenę netto.
12. **Pomiar jakości danych:** odsetek nieudanych zapytań, luki dzienne, wartości odstające.

**Priorytet C, później**
13. Mapa cen miesiąca (`/heatmap`) działa tylko dla 2 obiektów, więc zostaje dodatkiem.
14. Szersza dostępność rynku (63 obiekty) przy pojemności dobranej do obiektu.
15. Trendy wyszukiwań, pogoda historyczna.

## 3. Co monitorować: siatka i plan na lato 2027

### 3.1 Zasada: gęstość skanowania zależy od odległości terminu

| Strefa (dni do przyjazdu) | Częstotliwość odświeżania terminu | Dlaczego |
|---|---|---|
| 0–14 | codziennie | ceny last-minute zmieniają się szybko |
| 15–60 | co 2 dni | tempo wyprzedawania i zmiany cen |
| 61–365 | raz w tygodniu | krzywa sezonu, wczesne ceny i wyprzedania |
| „terminy kluczowe” (wybrane przez użytkownika, np. 1–15.7, 15–31.7, 1–15.8, majówka, Boże Ciało, długie weekendy) | codziennie przez cały okres | najważniejsze daty sezonu |

### 3.2 Konkretny plan na lato 2027 (Faza 0)

- **Obiekty:** Twoje (wszystkie apartamenty, które są na TripAdvisor) + 8 obecnych konkurentów, po usunięciu martwych (Willa Cove, Apart Morze, bo nie zwracają ofert) i dodaniu Dom Zdrojowy oraz Hotel Jastarnia. Razem ok. 10 obiektów.
- **Zakres dat przyjazdu:** codziennie od 1.6 do 31.8.2027 (92 daty) oraz 1.5–31.5 i 1–30.9 co 3 dni.
- **Długości pobytu:** 3 noce, 7 nocy, 14 nocy; jedna próbka 1 nocy tygodniowo (do wykrycia minimum pobytu).
- **Goście:** dwie konfiguracje, 2 dorosłych i 4 dorosłych, 1 pokój (dla obiektów o pojemności poniżej 4 tylko pierwsza, po wyznaczeniu pojemności).
- **Zapytań:** ok. 92 daty × 3 długości × 2 konfiguracje × 10 obiektów = 5 520 zapytań na pełny przebieg. Przy 400 ms to ok. 37 minut. Pełny przebieg raz w tygodniu (od grudnia do kwietnia), dwa razy w tygodniu w maju, od czerwca codziennie dla terminów w strefach 0–60 dni (z pominięciem terminów, które już minęły).

### 3.3 Budżet zapytań po pełnym uruchomieniu (dla jednego użytkownika, 10 obiektów)

| Element | Zapytań dziennie |
|---|---|
| terminy 0–14 dni × 2 pobyty × 10 obiektów | ok. 300 |
| terminy 15–60 dni (co 2 dni) × 2 pobyty × 10 | ok. 450 |
| terminy 61–365 (raz w tygodniu) × 2 pobyty × 10 | ok. 870 |
| drabina długości pobytu (kluczowe daty) | ok. 100 |
| profil pojemności i oceny | ok. 10 |
| razem | ok. 1 700–2 000, czyli 10–15 minut pracy |

Obecnie zbieramy ok. 1 200–1 400 zapytań dziennie (396 + ok. 740 + ok. 50) i przez 4 miesiące nie było blokad, co sugeruje tolerancję API na ten poziom. Nie jest to jednak gwarancja (patrz ryzyka).

## 4. Faza 0: start monitoringu lata 2027 w tym tygodniu

**Cel:** zacząć zbierać krzywą cen na lato jak najwcześniej, bo wczesne ceny konkurentów i moment, w którym terminy się wyprzedają, nie wrócą.

**Opcja 0A (najprostsza, bez nowego programu):** dopisać do obecnego skryptu Apps Script okna terminowe na lato 2027 i zapis do nowej, osobnej zakładki, **ale** dane lata zapisywać skrótowo (jeden wiersz na obiekt, termin, pobyt i liczbę osób, z najlepszą ceną i liczbą ofert), a nie jeden wiersz na portal, żeby nie zająć arkusza. Zapełnienie limitu komórek nadal nastąpi w ciągu kilku miesięcy.

**Opcja 0B (rekomendowana):** mały skrypt w Pythonie (ok. 200 linii), uruchamiany codziennie przez GitHub Actions, zapisujący do SQLite lub plików Parquet. Ten sam kod stanie się rdzeniem nowego narzędzia. Dane lata zbieramy od razu we właściwym formacie, a arkusz zostaje do podglądu i do eksportu.

Obie opcje można uruchomić równolegle ze starym monitoringiem.

## 5. Architektura docelowa

### 5.1 Zasady projektowe

1. **Jeden program, jedna baza, zero obowiązkowej konfiguracji technicznej.** Użytkownik nie edytuje plików ani kodu.
2. **Działa bez klucza API** i bez konta w płatnych usługach.
3. **Każde uruchomienie można przerwać i wznowić** (kolejka zadań zapisana w bazie), bez limitu 6 minut.
4. **Uprzejmość wobec API:** ograniczenie tempa (1–2 zapytania naraz, odstęp 300–500 ms), ponawianie z wydłużaniem przerw, dzienny budżet zapytań, pamięć podręczna.
5. **Dostawca danych jest wymienny** (adapter). Dziś Xotelo, w razie potrzeby inny dostawca.
6. **Dane zostają u użytkownika.** Dane własnych rezerwacji nie opuszczają jego instancji.
7. **Pokazuj, co jest pewne, a co jest przybliżeniem** (np. „brak oferty” to nie „zajęte”).

### 5.2 Komponenty

```
[Kreator pierwszego uruchomienia]  -> wyszukaj obiekt (Xotelo /search), wybierz konkurentów z mapy (/list),
                                      wybierz profil monitoringu, pokaż budżet zapytań, start
        |
[Konfiguracja] (obiekty, profile, terminy kluczowe, goście, alerty)  <- zapisana w bazie
        |
[Planista] -> generuje zadania (obiekt, termin, liczba nocy, goście) z priorytetem i terminem następnego odświeżenia
        |
[Kolejka + ogranicznik tempa + ponawianie]
        |
[Adapter dostawcy]  Xotelo (teraz) | inny dostawca (opcja)
        |
[Baza: SQLite]  obserwacje, zdarzenia zmian, jakość, pogoda, święta, kurs walut, własne rezerwacje
        |
[Przeliczenia]  najlepsza cena, mediana i percentyle rynku, wykrywanie zmian i wyprzedań, wnioskowanie minimum pobytu
        |
[Panel w przeglądarce]  wykresy, kalendarze, profile konkurentów, eksport
        |
[Powiadomienia]  e-mail, Telegram, Slack/webhook: raport tygodniowy i alerty
```

### 5.3 Model danych (SQLite)

- `properties`: id, hotel_key, nazwa, rola (własny / konkurent / rynek), szerokość i długość geograficzna, typ, pojemność osób (wyznaczona), aktywny.
- `watch_profiles`: id, nazwa, zakresy dat, długości pobytu, konfiguracje gości, strefy częstotliwości.
- `scan_tasks`: id, property_id, check_in, nights, adults, rooms, children_ages, priorytet, next_due, ostatni status.
- `observations`: id, observed_at, property_id, check_in, nights, adults, rooms, status (`ok`, `empty`, `error`), kod błędu, najlepsza cena za noc (EUR), liczba ofert, kurs EUR/PLN.
- `observation_offers`: observation_id, portal, cena za noc (EUR). (jedna obserwacja, wiele portali)
- `price_events`: property_id, check_in, nights, czas, stara cena, nowa cena, zmiana %.
- `availability_events`: property_id, check_in, nights, czas, typ (`sold_out`, `reopened`), pewność.
- `min_stay_inferred`: property_id, check_in, najmniejsza liczba nocy z ofertą, czas.
- `property_snapshots`: property_id, data, ocena, liczba opinii (z `/list`).
- `weather`, `holidays`, `events`, `fx_rates`.
- `own_reservations`: apartament, przyjazd, wyjazd, cena, kanał, data rezerwacji, status.
- `run_log`: przebiegi, liczba zapytań, odsetek błędów, czas.

Zasada: zapisujemy **każdą obserwację**, ale w dużych tabelach trzymamy tylko to, co potrzebne (jedna obserwacja zamiast jednego wiersza na portal), a dla starych danych wykonujemy zbiorcze podsumowania.

### 5.4 Tryby uruchomienia (od najprostszego dla użytkownika)

| Tryb | Dla kogo | Jak się uruchamia | Koszt | Wady |
|---|---|---|---|---|
| **A. Usługa hostowana** (my utrzymujemy) | właściciel, który tylko chce wyniki | konto, wybór obiektów, gotowe | po naszej stronie (serwer) | wymaga utrzymania, regulaminu i ochrony danych; największa odpowiedzialność wobec API |
| **B. Docker (jedna komenda) lub „wdróż na serwerze jednym kliknięciem”** | osoba z minimalną wiedzą techniczną, dostęp do taniego serwera (VPS) lub komputera w domu | `docker run` albo przycisk wdrożenia; dalej kreator w przeglądarce | ok. kilku euro miesięcznie za VPS albo 0 na własnym komputerze | wymaga zrozumienia pojęcia serwera |
| **C. GitHub Actions + GitHub Pages (bez serwera)** | osoba techniczna lub z naszą instrukcją | fork repozytorium, edycja pliku konfiguracji w przeglądarce, włączenie Actions i Pages | 0 | konfiguracja w pliku, wzrost danych w repozytorium, limity Actions, konieczność pilnowania, żeby zaplanowane uruchomienia się nie wyłączały (do sprawdzenia) |

**Rekomendacja:** zbudować jeden rdzeń i dwa opakowania: **B** (główny, z kreatorem w przeglądarce) i **C** (wariant za darmo dla zaawansowanych). Tryb A rozważyć po sprawdzeniu zachowania API pod większym obciążeniem i po wyjaśnieniu warunków użytkowania (sekcja 7).

### 5.5 Stos technologiczny (do łatwej implementacji i łatwego uruchomienia)

- **Język:** Python 3.12 (czytelny kod, łatwo go rozwijać i zrozumieć).
- **Serwer i API:** FastAPI. **Planista:** wbudowany (APScheduler) albo prosty własny w pętli.
- **Baza:** SQLite w trybie WAL (jeden plik, zero instalacji, kopia zapasowa = skopiowanie pliku). DuckDB tylko do ciężkich przeliczeń, jeśli będzie potrzeba.
- **Panel:** strony serwowane z backendu, lekkie wykresy (Chart.js lub ECharts), bez kroku budowania. Dzięki temu cały program to jeden obraz Docker.
- **Dane wejściowe:** Xotelo (ceny, lista, wyszukiwanie), NBP (kurs), Open-Meteo (pogoda), biblioteka świąt dla Polski.
- **Powiadomienia:** SMTP lub usługa e-mail z darmowym limitem, Telegram, webhook.
- **Wersja językowa:** polska i angielska od początku (decyzja w sekcji 8).

### 5.6 Kreator pierwszego uruchomienia (krok po kroku dla użytkownika)

1. **Wpisz nazwę swojego obiektu** (wyszukiwanie przez Xotelo `/search`) i wybierz właściwy.
2. **Mapa i lista okolicznych obiektów** posortowane wg odległości (`/list`). Aplikacja podpowiada konkurentów wg podobieństwa (typ, zakres cen, ocena). Użytkownik zaznacza kilka.
3. **Profil monitoringu:** „Lato”, „Cały rok”, „Weekendy i święta” albo własny. Profil ustawia zakresy dat, długości pobytu i liczbę osób.
4. **Podsumowanie budżetu:** „Ok. 1 800 zapytań dziennie, ok. 12 minut pracy”. Użytkownik może zmniejszyć zakres.
5. **Start.** Pierwsze wyniki pojawiają się po kilku minutach, a panel pokazuje postęp uzupełniania („zebrano 38% dat”).
6. **Opcjonalnie:** wgraj rezerwacje z Booking.com (CSV) albo adres kalendarza iCal, żeby zobaczyć obłożenie i tempo rezerwacji.

### 5.7 Panel: co pokazujemy (wszystko o konkurencji, w czytelnej formie)

1. **Rynek dziś:** Twoja cena na tle mediany rynku na 7, 30 i 90 dni, odsetek konkurentów bez ofert, ostatnie zmiany cen.
2. **Kalendarz cen (heatmapa):** obiekty w wierszach, daty w kolumnach, kolor = cena, przełącznik długości pobytu. Twoje ceny podświetlone.
3. **Pasmo cen rynku:** najtańszy–najdroższy i percentyle, z Twoją linią (jak „przyszłe ceny” w profesjonalnych narzędziach).
4. **Jak zmienia się cena danego terminu w czasie:** dla wybranej daty linie konkurentów od 365 dni przed przyjazdem do dnia przyjazdu. Pokazuje, kiedy konkurenci podnoszą i obniżają ceny.
5. **Dostępność i tempo wyprzedawania:** odsetek konkurentów bez ofert dla każdej daty oraz „ile dni przed przyjazdem termin się wyprzedaje” (zastępczy wskaźnik obłożenia rynku).
6. **Długość pobytu i minimum pobytu:** krzywe rabatów (1…28 nocy) i mapa minimalnego pobytu konkurentów.
7. **Profil konkurenta:** pasmo cen, wzorzec tygodniowy, zachowanie last-minute, udział portali, ocena i liczba opinii w czasie, pojemność, dziennik zmian, wiarygodność danych (odsetek błędów).
8. **Sezonowość:** tydzień po tygodniu, a po roku porównanie z poprzednim rokiem.
9. **Zdarzenia i pogoda:** święta, wakacje, imprezy i prognoza na wykresach cen.
10. **Moje dane (opcjonalnie):** obłożenie, tempo rezerwacji względem zeszłego roku, cena netto po prowizji.
11. **Eksport** CSV, link tylko do odczytu, tygodniowy raport w e-mailu, alerty (konkurent obniżył cenę o ponad 15%, termin się wyprzedał, brak danych od 24 godzin).

### 5.8 Jakość danych i przejrzystość

- Każda obserwacja ma status: **ok** (jest cena), **brak oferty** (puste), **błąd** (API nie odpowiedziało). Błędów nie zapisujemy jako „zajęte”.
- Panel pokazuje, **co oznacza brak oferty**, i oznacza dane „zastępcze” (np. obłożenie z wyprzedań).
- Wykrywanie anomalii (skok ceny o ponad 3× względem poprzedniego odczytu) wymaga potwierdzenia drugim zapytaniem.
- **Jednolity czas odczytu** (np. 8:00 czasu lokalnego), żeby dni były porównywalne.
- Przechowujemy kurs z dnia pobrania. Przeliczenie na PLN w panelu, nie w bazie.

## 6. Plan wdrożenia

| Faza | Zakres | Efekt |
|---|---|---|
| **0 (ten tydzień)** | kolektor lata 2027 (sekcja 4): ok. 10 obiektów, daty 1.6–31.8, pobyty 3/7/14 nocy, 2 i 4 osoby; zapis do SQLite/Parquet; stary system działa równolegle | krzywa cen lata od grudnia, nie od czerwca |
| **1 (MVP)** | rdzeń: baza, planista z priorytetami, adapter Xotelo, ogranicznik tempa, status zapytań, wyznaczanie pojemności; panel: kalendarz cen, pasmo rynku, krzywa terminu, dostępność, długość pobytu; Docker | działające narzędzie dla Ciebie |
| **2** | kreator, mapa, profil konkurenta, alerty i raport e-mailowy, import rezerwacji i iCal, święta/wakacje/imprezy | narzędzie dla innych właścicieli |
| **3** | wariant GitHub Actions + Pages, angielski interfejs, dokumentacja, adaptery innych dostawców, ewentualnie wspólna pamięć podręczna danych | publiczne wydanie otwarte |

## 7. Ryzyka i plan B

- **Xotelo jest nieoficjalne i darmowe.** Nie ma publicznych limitów, regulaminu ani gwarancji ciągłości. Może się zmienić lub zniknąć. **Plan B:** adapter dostawcy (wymienne źródło), np. płatne API z danymi o cenach hoteli. Dostępność i warunki takich usług trzeba sprawdzić osobno.
- **Warunki użytkowania danych TripAdvisor i portali.** Przed publicznym udostępnieniem narzędzia innym (zwłaszcza jako usługi) trzeba to sprawdzić. Dla własnego użytku wewnętrznego ryzyko jest mniejsze, dla publicznego narzędzia większe. To nie jest porada prawna.
- **Skala:** jeśli wielu użytkowników monitoruje te same obiekty, rozsądne jest wspólne buforowanie wyników, żeby nie mnożyć zapytań (w trybie hostowanym). W trybie samodzielnym każda instancja odpowiada za swoje zapytania i ma budżet dzienny.
- **Dane to zastępcze wskaźniki:** „brak oferty” nie oznacza rezerwacji, a pojemność z wyszukiwania to przybliżenie. Wniosek o obłożeniu rynku trzeba podawać z zastrzeżeniem.
- **GitHub Actions:** limity czasu i minut oraz ryzyko automatycznego wyłączenia zaplanowanych zadań w nieaktywnych repozytoriach. Do sprawdzenia przed wyborem trybu C.

## 8. Decyzje potrzebne od Ciebie

1. Które obiekty w Jastarni mają być w zestawie na lato 2027 (domyślnie: Twoje + 8 obecnych + Dom Zdrojowy i Hotel Jastarnia, bez Willa Cove i Apart Morze)?
2. Czy w Fazie 0 wybieramy opcję 0B (nowy mały kolektor, rekomendowane), czy 0A (rozszerzenie arkusza)?
3. Który tryb uruchomienia jest dla Ciebie priorytetem: Docker na własnym serwerze, wersja bez serwera (GitHub), czy usługa hostowana dla innych?
4. Czy dla publicznego narzędzia chcesz zacząć od polskiego interfejsu, czy od razu polskiego i angielskiego?

(Odpowiedzi z późniejszych rozmów: Kamil wybrał zestaw konkurentów i wariant GitHub Actions + Pages z panelem po polsku; patrz `smartportier/HANDOFF.md`, pkt 3.)
