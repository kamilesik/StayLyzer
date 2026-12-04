# Playbook zarządzania cenami (mikroKlimat) — synteza z ~45 artykułów PriceLabs

Data opracowania: 2026-12-03. Źródło: blog i strona produktowa PriceLabs (hello.pricelabs.co). To materiały marketingowe sprzedawcy oprogramowania, głównie o Airbnb i rynku USA. Liczby są przykładowe; deklarowanych zysków (10–40%, 20–30% RevPAR, 15–20% netto) nie traktujemy jako dowodu.

## 1. Fundamenty
- Miernik nadrzędny: RevPAR/RevPAN = przychód ÷ dostępne noce = ADR × obłożenie. Przykład: 150 zł przy 90% > 200 zł przy 60%.
- Próg opłacalności (floor): koszt sprzątania na pobyt ÷ średnia długość pobytu + koszty stałe ÷ zajęte noce, powiększone o prowizję kanału. Cena minimalna zawsze ≥ floor, także przy rabatach last-minute.
- Cena bazowa = średnia roczna cena za noc. Start: rekomendacja z rynku lub ADR z ostatnich 90 dni poza szczytem. Zmiany co 5–10%, co najmniej 2 tygodnie przerwy, jedna zmienna naraz. Przegląd kwartalnie / co sezon.
- Cena maksymalna ok. 3–4× bazy; jeśli ogranicza co miesiąc, tracisz najlepsze dni.
- Rabaty sumują się: tygodniowy + last-minute + promocja kanału mogą zbić cenę poniżej floor. Audytuj razem.
- Diagnoza po 30 dniach: obłożenie >90% = za tanio; <60% przy dobrej jakości = za drogo. Cel miesięczny ok. 75–85%. Jeśli minimum cenowe działa przez >21 z najbliższych 30 dni: obniż bazę ok. 5%.

## 2. Minimalny pobyt
- Dynamiczny wg sezonu i terminu. Szczyt: wyższe minimum (premium dni wypełniają dłuższe pobyty). Poza sezonem: niskie, by łapać środek tygodnia i 1 noc.
- Kaskada na wydarzenia: długie minimum daleko, potem długość wydarzenia, 1 noc w ostatnim tygodniu.
- Luki 1–2 noce: skrócone minimum + ok. 20% rabatu; przy lukach blisko przyjazdu przetestuj premię zamiast rabatu.
- Stałe długie minimum chowa ofertę przed krótkimi wyszukiwaniami; stałe 2 noce latem tnie tygodnie i mnoży sprzątania.
- Najpierw poluzuj minimum, dopiero potem tnij cenę (łatwiej cofnąć).
- Wąskie gardło = sprzątanie → podnieś minimum, nie cenę.

## 3. Termin do przyjazdu (lead time)
- Trzymaj bazę do ok. 14–21 dni przed przyjazdem, potem schodź etapami (np. 3–4 noce ok. 15 dni, 2 noce <14 dni, 1 noc w ostatnim tygodniu).
- Premia za rezerwacje z dużym wyprzedzeniem (60+ dni). Najgłębsze zniżki dopiero w ostatnim tygodniu.
- Unikaj rabatów na cały kalendarz (uczą gości czekać).
- Reaguj 14–21 dni wcześniej niż „reaktywni” zarządcy.
- Trend = ok. 3 tygodnie z rzędu w wielu zakresach dat; pojedynczy słaby tydzień to szum. Efekt zmiany oceniaj po 7–10 dniach.

## 4. Sezon pośredni i poza sezonem
- Najpierw napraw ofertę (zdjęcia 23–28, opis, udogodnienia), potem tnij cenę.
- Rabaty tygodniowe/miesięczne zamiast cięcia ceny za noc (przykładowe widełki: tygodniowy 10–15% szczyt, 15–20% sezon pośredni, 20–25% poza sezonem; miesięczny 20–25 / 30–35 / 35–40%). Siatka 3×3 (długość × sezon), liczona od progu opłacalności.
- Wcześniejsze promocje i early-bird na wolne okresy, 3 za 2, pakiety, goście powracający, program lojalnościowy, oferta bezpośrednia.
- Zmiana reguł i grupy docelowej na początku każdego sezonu; sezony definiuj z danych z zeszłego roku, nie z kalendarza.
- Nie panikuj ze zniżkami; schodź tylko tyle, ile potrzeba do sprzedaży.

## 5. Wydarzenia i święta
- Nadpisania cen na konkretne daty ustawiaj 90–120 dni wcześniej, włącznie z dniami sąsiednimi; najpierw sprawdź pacing, czy algorytm czegoś nie widzi.
- Minimum pobytu = długość wydarzenia (np. 3 noce). 1 noc na wielodniowym wydarzeniu blokuje droższe pobyty.
- Brak standardowej premii: przykłady 64%–200%+; kalibruj na własnej historii i cenach konkurencji.
- Ceny ustaw wcześnie (uczestnicy planują z wyprzedzeniem). Polubownie zatwierdzaj ręcznie szczyty, resztę zostaw automatowi.
- Zadbaj o obsadę sprzątania z wyprzedzeniem (np. 14 dni przed świętem).
- Mierz: ADR i obłożenie okresu vs ten sam termin rok wcześniej, pacing, recenzje.

## 6. Kanały, prowizje, spójność cen
- Prowizja Booking dla apartamentów ok. 10–15% (hotele 15–20%); Genius −1–3% prowizji, ale gość dostaje ≥10% zniżki.
- Ceń „od netto”: cena brutto = cel netto ÷ (1 − prowizja). Przykład: 18% prowizji, 200 zł netto wymaga ok. 244 zł brutto.
- Porównuj kanały po net ADR i net RevPAR. Opłata kartą przy rezerwacji bezpośredniej ok. 3% vs 10–15% prowizji OTA.
- Parytet zależy od umowy. Sprawdź warunki Booking.com, zanim ustawisz różne ceny w kanałach. Nie opieraj się na samych artykułach.
- Darmowa anulacja zwiększa widoczność na Booking; oferuj też tańszą stawkę bezzwrotną. Odwołane noce przeceniaj od razu.
- Jedno źródło prawdy: system rezerwacji/channel manager z dwukierunkową synchronizacją API (nie iCal). Wyłącz automaty cen w OTA, zanim włączysz własny silnik.
- Audyt: porównaj ceny w kanałach dla 10+ zakresów dat z 90 dni, kontroluj stare promocje, spot-check 5–10 dat tygodniowo, równoległy rok 1–2 tygodnie przed przejściem.

## 7. Konkurencja (comp set)
- Ten sam obszar (ok. 0,8 km), liczba sypialni/osób, udogodnienia, jakość, jedna grupa podróżnych. Nie średnia dla miasta.
- Przeglądaj w szczycie i poza nim, nie jeden zrzut. Zwracaj uwagę na minimum pobytu i anulacje konkurentów.
- Obiekty znikające z dostępności mogą sygnalizować okazję do podwyżki w krótkim oknie rezerwacji.
- Nie kopiuj konkurencji; opieraj pozycję na własnych atutach.

## 8. Rytm pracy i pomiar
- Co poniedziałek: kalendarz 30/60/90 dni, pacing vs rok temu, audyt konkurencji, restrykcje, diagnoza „cena czy widoczność” dla każdej niesprzedanej daty.
- Co miesiąc 20–30 min: obłożenie, ADR, RevPAR, lead time, ALOS, net ADR; audyt zestawu konkurencji.
- Co kwartał: limity (min/max), profile sezonowe, baza.
- Dziennik zmian: co, kiedy, dlaczego, wynik. Przeglądaj każde nadpisanie po zamknięciu okna rezerwacji.
- Test A/B: jedna zmienna, dopasowane grupy, 4–6 tygodni, bez nakładania, z oceną RevPAR, lead time, anulacji, ALOS. Przy jednym obiekcie: przed/po na porównywalnych okresach.
- Półautomat: stałe daty automatycznie, szczyty i święta do zatwierdzenia.

## 9. Pułapki
- Ocena po samym obłożeniu lub samym ADR; stare ceny bazowe; nakładające się nadpisania; długie minimum na krótkie wydarzenie; ceny wydarzeń ustawione za późno; podwyżka bez poprawy oferty; zmiana kilku rzeczy naraz; rabaty bez pilnowania floor; ignorowanie sprzątania.
- Rynki o małej podaży, kontrakty o stałej cenie i słabo konwertujące ogłoszenia: dynamiczne ceny działają słabo.

## 10. Priorytety dla mikroKlimat
1. Policzyć floor (koszt doby) i ustalić min/max.
2. Podłączyć rezerwacje z Booking.com (historia 2025/2026) i policzyć RevPAR, ADR, ALOS, okno rezerwacji, net ADR.
3. Pacing tydzień po tygodniu vs rok temu.
4. Sezon z danych (czerwiec–lipiec dopiero po zebraniu danych).
5. Dynamiczne minimum (luki, szczyt, poza sezonem) i rabaty za długość pobytu, bo konkurenci je dają, a mikroKlimat ma stałe 3 noce.
6. Kalendarz wydarzeń + nadpisania 90–120 dni wcześniej.
7. Test w cieniu 2 tygodnie, potem A/B 4–6 tygodni na części apartamentów.
8. Pogoda jako hipoteza do sprawdzenia, nie reguła.

## Źródła
hello.pricelabs.co/blog: dynamic-pricing-software-for-hosts, airbnb-pricing, vacation-rental-kpis, dynamic-pricing-reporting-rental-management, vacation-rental-pricing-metrics, vacation-rental-demand-trends-pivot-revenue-strategy, dynamic-minimum-stay-rules, airbnb-pricing-software-off-peak-pms, memorial-day-rental-host-strategy-guide, shoulder-season-pricing-strategy, event-pricing-for-airbnb, vacation-rentals-for-major-local-events, increase-off-season-vacation-rental-bookings, measure-channel-performance-vacation-rentals, dynamic-vs-manual-pricing-vacation-rentals, vacation-rental-base-price-guide, ab-testing-vacation-rental-pricing, pricing-rentals-with-confidence, automate-daily-pricing-rule-control, short-term-rental-pricing-sop, airbnb-revenue-estimator-dynamic-pricing, how-to-set-up-dynamic-pricing-in-pricelabs, identifying-airbnb-competition, airbnb-pricing-strategy-setup-checklist, pricing-discrepancies-between-bookingcom-and-airbnb, booking-com-commission-cancellation-pricing, price-it-right-airbnb-pricing-strategy, what-is-dynamic-pricing-for-vacation-rentals, extended-stay-pricing, vacation-rental-pricing-tool, best-pricing-tool-for-airbnb, multi-ota-rate-automation, pricelabs-automated-pricing-multiple-otas, smart-pricing-tools-for-short-term-rental-cancellations, custom-overrides, category/dynamic-pricing (część nazw skrócona przy zapisie w Projekcie).
