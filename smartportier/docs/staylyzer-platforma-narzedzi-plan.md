# StayLyzer: platforma narzędzi dla małych obiektów noclegowych. Podsumowanie i plan (2026-12-03)

## 1. Decyzje Kamila (punkt wyjścia)
- Strona/platforma ma być bardzo nowoczesna, bez trzymania się kolorystyki mikroKlimatu.
- Wzór: Lodgify Tools (tools.lodgify.com): zestaw darmowych narzędzi + zbieranie maila + umówienie demo. Do tego POSitive Hotel (modułowość) i polskie strony (inspiracja do prostej strony i cenników).
- Docelowo wiele narzędzi/modułów dla małych hoteli, hotelików i apartamentów (airbnb): automatyzacja AI odpowiedzi na maile, automatyzacja wiadomości Booking itd. Testy na mikroKlimacie.
- Pierwsze narzędzie (magnes na klientów): dynamiczna analiza cen/konkurencji. Reszta modułów na starcie tylko jako opis + prośba o kontakt. Dopiero gdy pojawią się klienci: budowa, szukanie rozwiązań.
- Dalej: więcej darmowych narzędzi, e-booki, szkolenia, potem produkty płatne. Cel: zostać ekspertem w tej dziedzinie.
- Start na rynku polskim (UI po polsku), rynki zagraniczne później.
- Lead: podać e-mail, umówić demo; możliwość „pomiń" i założenia konta samym e-mailem.

## 2. Czego uczą wzorce

### Lodgify Tools (tools.lodgify.com), na podstawie strony i zrzutów ekranu Kamila
- Hub 7 darmowych narzędzi w 3 kategoriach: kalkulatory (dochód z wynajmu, Airbnb, podatek), generatory (list powitalny, opis, opinie), „checkery" (ocena optymalizacji oferty). Sekcja „najpopularniejsze", filtr kategorii, wyszukiwarka, FAQ, zamykające CTA.
- Narzędzie Dynamic Pricing: formularz (kraj, sypialnie, stawka, obłożenie, min/max), a wynik jest rozmyty za przyciskiem „Unlock Results". Dopiero po podaniu imienia, maila i telefonu (+ zgoda marketingowa) widać wynik. To klasyczny lead magnet: wartość pokazana, ale odblokowana kontaktem.
- Dwie ścieżki konwersji: „Book a demo" (kraj + liczba obiektów, potem kalendarz) albo „pomiń i załóż konto próbne". Rejestracja krótka (telefon, liczba obiektów 1 / 2–5 / 6+, skąd o nas wiesz), potem pytanie „gdzie goście Cię znajdują" i kreator obiektu z podglądem strony na żywo po prawej.
- Po zalogowaniu pulpit „Let's get started" z listą kroków i wybór: „guided demo z agentem AI < 5 min" albo „sam".
- Funkcje premium zablokowane przyciskiem „Upgrade" (np. Booking.com/Vrbo w kanałach), a darmowe/tańsze działa od razu. Oferta czasowa (Cyber Week, licznik) w pasku na górze.
- Wniosek: tak buduje się lejek: darmowe narzędzia → kontakt → demo/trial → upgrade.

### POSitive Hotel (positivehotel.pl), LSI Software
- Pozycjonowanie „modułowy, uniwersalny system dostosowany do każdego obiektu". ~13 modułów (recepcja, gastronomia, centralne zarządzanie, rachunkowość zarządcza, lojalność, marketing „Be in touch", aplikacja gościa Roomio, aplikacja dla personelu, events, SPA, automatyka hotelowa, samoobsługa, booking engine).
- Trzy segmenty z osobnymi komunikatami: mały hotel, duży hotel, sieć. Brak cen na stronie, główne CTA to DEMO (popup) i formularz „zostaw dane, oddzwonimy".
- W opisie modułu sprzedaży m.in.: oferty i pakiety, plan cenowy dzień po dniu i hurtowa zmiana cen, kody promocyjne, płatności online, dostępność i restrykcje (min. pobyt), upselling z raportem.
- Wniosek: pokazanie katalogu modułów z „Dowiedz się więcej" buduje wrażenie dużej platformy, nawet gdy większość jeszcze nie istnieje. To zgodne z planem Kamila (opisy + zapytanie o kontakt).

### Polskie strony typu Szpiegomat (screeny Kamila)
- E-commerce, nie noclegi, ale pokazuje polski standard: długi tekst SEO, czerwone CTA „Umów się na demo", rozwijane „Rozwiązania", logowanie. Pokazuje, że w Polsce dominuje model „demo najpierw". Cennika tych firm nie sprawdzałem (zrzuty go nie zawierały).

## 3. Co jest na polskim rynku (wyniki wyszukiwania, bez pełnego audytu)
- **Systemy rezerwacji/PMS/channel manager:** Hotres (polski, od 2009, PMS w chmurze + silnik bez prowizji + channel manager + kreator stron, integracja z PriceLabs), Smoobu (wersja PL, plan od 28 € za obiekt), Mini Hotel PMS, Profitroom (cena na zapytanie), Anolla, mobile-calendar.com (silnik 0% prowizji).
- **Dynamiczne ceny dla noclegów:** w praktyce PriceLabs (polska wersja bloga, 30 dni próby). Natywnego, polskiego narzędzia do monitoringu konkurencji dla apartamentów/małych hoteli nie znalazłem. Polskie narzędzia monitoringu cen (Priceva, Dealavo, Szpiegomat) są pod e-commerce. To luka rynkowa, ale wniosek oparty na kilku wyszukiwaniach, do potwierdzenia głębszym researchem.
- **Darmowe kalkulatory w PL:** Landager (kalkulatory STR, w tym próg rentowności obłożenia), freenance.io (rentowność najmu), BNBCalc. Dotyczą głównie inwestycji w najem, nie cen sezonowych.
- **AI i wiadomości:** komunikacja z gośćmi (szablony wyzwalane zdarzeniami, wspólna skrzynka) jest w Smoobu/Hospitable; PriceLabs sam pisze, że automatyzację warto zaczynać od cen, a komunikacja jest drugim co do wpływu obszarem. To wspiera kolejność planu Kamila.

## 4. Proponowana architektura produktu
**Hub (strona):** jedna strona główna „Narzędzia dla właścicieli obiektów", karty modułów z etykietą stanu (Działa / Wkrótce) i kategorią.

| Moduł | Stan na start | Cel |
|---|---|---|
| Analiza cen konkurencji (raport po pierwszym skanie) | DZIAŁA (magnes) | zbieranie maili, demo |
| Kalkulator prowizji Booking vs rezerwacja bezpośrednia | mały, szybki do zrobienia | ruch + lead |
| Kalkulator progu rentowności obłożenia | mały | ruch + lead |
| Generator opisu obiektu / odpowiedzi na opinie (AI) | mały | ruch + lead |
| Audyt oferty (ocena oferty w punktach) | średni | lead |
| AI odpowiedzi na e-maile gości | opis + „Zgłoś zainteresowanie" | walidacja popytu |
| Automatyczne wiadomości do gości (Booking/Airbnb) | opis + zgłoszenie | walidacja popytu |
| Automatyczne ceny na stronę i Booking.com | opis + zgłoszenie | walidacja popytu |
| Raporty/obłożenie własnych rezerwacji | opis | później |

Każda karta „Wkrótce" ma przycisk „Chcę być pierwszy" (mail + liczba obiektów + 1 pytanie). Liczba zapisów na moduł to twarde dane, co budować dalej.

**Lejek (wzór Lodgify, dopasowany do PL):**
1. Wejście na narzędzie cen: kroki (obiekt → okres → 2 konkurentów).
2. Szybki skan, wynik widoczny od razu w części (werdykt + 1 liczba), reszta rozmyta.
3. Odblokowanie pełnego raportu: imię, e-mail, (telefon opcjonalny), osobny, niezaznaczony domyślnie checkbox zgody marketingowej (RODO, w PL nie robić zgody zbiorczej z „połączeniami AI").
4. Dwie ścieżki: „Umów rozmowę (15 min)" lub „Pomiń i wejdź do panelu" (logowanie samym e-mailem, link jednorazowy).
5. PDF/e-mail z raportem, potem cykl wiadomości (po 3, 7, 14 dniach: „co się zmieniło u konkurentów").

(Uwaga: późniejsza decyzja Kamila zmieniła „2 konkurentów" na **jednego konkurenta** w wersji darmowej.)

**Technika (zgodnie z tym, co już ustaliliśmy):**
- Frontend statyczny (GitHub Pages), nowoczesny, mobilny, jasny i ciemny motyw.
- Xotelo blokuje zapytania z przeglądarki (brak CORS), więc potrzebny mały serwer pośredniczący z cache (np. Cloudflare Worker lub funkcja serverless). Daje też wspólny cache między użytkownikami i możliwość limitu.
- Zapisy/leady: webhook (Make.com, który Kamil już zna) → arkusz + e-mail. Bez własnej bazy na początek.
- Szacowanie liczby jednostek konkurenta: sonda pojemności (rośnie liczba pokoi aż do pierwszego „NIE") w 8–12 terminach, największy wynik jako dolna granica. Dla Blue Apart 5 losowych terminów trafia w maksimum w ok. 96% przypadków, dla Wydma Las w ok. 82%, a dla małego obiektu (Corka Rybaka) tylko w ok. 36%, więc podawać jako „co najmniej N".

## 5. Plan działania

### Faza 0: fundament (1–2 tygodnie)
- Nazwa i domena, identyfikacja wizualna „na maksa nowoczesna" (nowa, niezależna od mikroKlimatu).
- Szkielet hub: strona główna, katalog modułów, strony modułów „Wkrótce" z formularzem zapisu.
- Pierwsze 2–3 mini-narzędzia (kalkulator prowizji, próg rentowności, generator opisu AI), bo są szybkie i dają ruch.

### Faza 1: narzędzie cen jako magnes (2–4 tygodnie)
- Serwer pośredniczący + cache dla Xotelo.
- Onboarding: obiekt (TripAdvisor) → okres → konkurent → skan → raport (prototyp: docs/demo.html, generator demo_report.py; dalszy prototyp: smartportier/prototyp/).
- Bramka e-mail + ścieżka „pomiń", PDF/e-mail, formularz demo.
- Pełny pierwszy skan na mikroKlimacie jako studium przypadku.

### Faza 2: testy na mikroKlimacie (równolegle)
- AI odpowiedzi na maile gości i automatyzacja wiadomości (np. Make.com + AI), mierzyć czas zaoszczędzony i czas odpowiedzi.
- Tryb zalecany ceny na mikroKlimat (rekomendacja → ręczne wdrożenie), potem decyzja o channel managerze.
- Z efektów: dwa studia przypadku („co zrobiłem i co z tego wyszło") jako treść marketingowa.

### Faza 3: pozycja eksperta (od początku, rozkładana)
- Blog/LinkedIn/newsletter po polsku: „jak ustalać ceny apartamentów w sezonie nad morzem", wnioski z danych z Jastarni.
- E-book „Cennik na sezon" (oparty o playbook revenue management z projektu DYNAMIT) jako kolejny magnes na maile.
- Mini-szkolenie/webinar dla właścicieli, potem płatny kurs.

### Faza 4: monetyzacja (gdy są dane z lejka)
- Hipotezy do przetestowania (nie ustalone): darmowy jednorazowy raport; płatny monitoring cykliczny z alertami za obiekt/miesiąc; pakiety przy wielu obiektach. Punkt odniesienia z rynku: Smoobu od 28 € za obiekt (ale to PMS, nie sam monitoring).
- Moduły budować w kolejności liczby zapisów z kart „Wkrótce".

### Mierniki sukcesu
- Liczba ukończonych raportów, konwersja raport → e-mail, e-mail → rozmowa, zapisy na każdy moduł „Wkrótce", odpowiedzi na wiadomości mailowe.

## 6. Ryzyka i rzeczy do sprawdzenia
- **Źródło danych:** Xotelo jest darmowe, nieoficjalne i zwraca tylko ceny w EUR; pustka w odpowiedzi jest niejednoznaczna (wyprzedane / nieotwarte / brak oferty dla liczby gości). Przy komercyjnej skali sprawdzić regulaminy i plan B (płatne API lub inne źródła).
- **Zgodność:** zgody marketingowe i polityka prywatności (RODO), regulamin, jasna informacja, że ceny to dane z publicznych portali; nie obiecywać dokładności.
- **Porównywalność:** narzędzie na razie nie weryfikuje wielkości/standardu obiektów (zastrzeżenie w raporcie).
- **Pewność statystyczna:** przy małej liczbie dat oznaczać wnioski „pewność niska" (jak w makiecie).
- **Rywalizacja:** gotowe narzędzia zagraniczne (PriceLabs w PL) są silne, więc przewagą ma być prostota, polski język i konkretny raport w minutę dla małych obiektów, a nie automatyczne ceny.
- **Zakres:** jeden człowiek; dlatego moduły „Wkrótce" tylko opisem, a budowa dopiero po sygnale popytu.

## 7. Źródła
- Lodgify Tools: https://tools.lodgify.com/ (+ zrzuty ekranu przepływu rejestracji/demo/Dynamic Pricing od Kamila)
- POSitive Hotel: https://positivehotel.pl/
- Szpiegomat.pl (zrzuty ekranu Kamila)
- Hotres: https://hotres.pl/cloud-pms
- Smoobu PL (channel manager, cena od 28 €/obiekt): https://www.smoobu.com/pl/channel-manager-vacation-rental/
- PriceLabs PL (blog, 30-dniowy trial; automatyzacja zaczyna się od cen): https://hello.pricelabs.co/pl-pl/blog/automatyzacja-schematu-pracy-airbnb/
- Landager kalkulatory PL: https://landager.com/pl/tools/occupancy-break-even-point
- freenance.io kalkulator najmu: https://freenance.io/kalkulatory/kalkulator-rentownosci-najmu/
- Capterra PL Mini Hotel PMS: https://www.capterra.pl/software/198407/mini-hotel-pms
- Priceva (monitoring cen e-commerce): https://priceva.com/pl
- Prototyp raportu: https://kamilesik.github.io/StayLyzer/demo.html
