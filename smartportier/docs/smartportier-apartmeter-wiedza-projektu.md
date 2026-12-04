# SmartPortier / Apartmeter: pełna wiedza o projekcie i prototypie (stan: 2026-12-04, wersja v12)

Dokument zbiorczy z sesji budowy prototypu narzędzia cen. Uzupełnia `claude/staylyzer-platforma-narzedzi-plan.md` (plan platformy) i `claude/zasady-analizy-danych-i-wnioskow.md` (zasady statystyczne). Jeśli coś się nie zgadza, ważniejszy jest ten dokument dla szczegółów prototypu, a dokument zasad dla metod liczenia.

## 1. Kontekst

- Właściciel: Kamil Bławat, apartamenty mikroKlimat w Jastarni. Pierwsze narzędzie platformy „SmartPortier" (hub darmowych narzędzi po polsku dla małych hoteli i apartamentów) nazywa się **Apartmeter** (analiza cen i konkurencji).
- Zasilanie danymi: własny kolektor **StayLyzer** (repo https://github.com/kamilesik/StayLyzer, klon roboczy był w /home/claude/staylyzer). Dane z Booking.com przez Xotelo.
- Dane demo: jednorazowy skan **tylko Booking.com**, 11 obiektów z Jastarni, dni przyjazdu **1 kwietnia – 31 października 2027**, skan z **2026-12-04**, ceny w EUR przeliczone na zł kursem **4,4418**. Surowe pliki: `data/monthscan/sezon2027-04.json … sezon2027-10.json` w repo StayLyzer.
- Obiekt własny w demo: mikroKlimat II (Apartament 1), id `g815488-d15847702`. Przykładowy konkurent: Wydma Las, id `g815488-d26578160`. Test: okres 13.08–12.09.2027 (przełom sierpnia i września, gdy u Kamila min. pobyt zmienia się z 7 na 3 noce).
- Wersja demo jest darmowa i opisana banerem: analizujemy wyłącznie Booking.com; użytkownik zaczyna od adresu swojego obiektu na Tripadvisor (przez Tripadvisor pobieramy dane), więc obiekt musi mieć tam stronę i być w Booking.com. W demo działa tylko dla 11 obiektów z Jastarni.

## 2. Artefakt (prototyp)

- Typ: Design canvas. Slug **6bd166e1-3fee-4905-a018-dc6851619902**, URL https://claude.ai/artifact/EKChhYwJ6qdUsC7Dhr36z5, tytuł „SmartPortier: prototyp strony". Ostatnia opublikowana wersja: **1796384795-061d (v12)**. Historia v7–v12 w tej sesji: v7 okresy/sezonowość, v8 diagnoza na osobnej stronie, v9 porównanie z jednym konkurentem, v10 mapa dostępności i kompaktowy panel okresu, v11 stałe wysokości kafelków, minimalny pobyt „od N nocy", suwaki długości pobytu nad sekcjami, v12 poprawka wykresu długości pobytu i porównań na wspólnych dniach.
- Pliki w artefakcie: `project/Main.dc.html` (strona główna hubu, bez zmian), `project/Narzedzie.dc.html` (narzędzie, ok. 196 tys. znaków z danymi), `project/canvas.json` (bez zmian).
- Format `.dc.html`: znaczniki `<x-dc>`, `<sc-for list="{{x}}" as="c">`, `<sc-if value="{{x}}" hint-placeholder-val="...">`; w szablonie tylko dziury `{{kropkowa.ścieżka}}` (żadnych wyrażeń); logika w `class Component extends DCLogic` z `renderVals()`, `setState`, obsługa `onClick="{{fn}}"`, `onInput`, `onChange`. Tekst SVG `<text>` z dziurami nie renderuje się, więc etykiety danych są elementami HTML pozycjonowanymi nad SVG (grid.pp, xlabels.pp, lGrid, lX, lLabels).
- Publikacja: `publish_files` w trybie patch, `as` = `project/Narzedzie.dc.html`, plik musi leżeć w katalogu roboczym (/home/claude), nie w /tmp; `base_version` = aktualna wersja z `get_artifact`; bez `shared_live` (read = owner). Odczyt źródła z artefaktu: `list_files` + `read_file` (to jest źródło prawdy, bo generatory w /tmp znikają razem z sesją).
- Podgląd wizualny: emulator (skill artifact-emulator). Testowa kopia ze stanem początkowym „raport" (zamiana `step`, `ownId`, `comps`, `from`, `to`, `unlocked`, `los` w konstruktorze) w katalogu `project/`. Błędy konsoli „`<rect> attribute x: Expected length "{{r.x}}"`" to nieszkodliwy szum przebiegu z placeholderami. Do klikania w emulatorze używać `locator(...).evaluate("b=>b.click()")`.
- Test logiki bez przeglądarki: harness w węźle z atrapą `DCLogic`, wyciągnięcie skryptu z HTML i `eval`, wywołanie `renderVals()` dla kombinacji stanu (setup, diag, report; jeden i dwóch konkurentów; różne `los`).
- Narzędzia/generator (tymczasowe, w /tmp, mogą nie przetrwać): łańcuch `gen_narz6.py → patch7 → … → gen_narz12.py` zapisujący HTML z placeholderem `__DATA__`, który podmieniano na `tooldata4.json` (dane narzędzia). Przy wznowieniu pracy bezpiecznie jest zacząć od odczytu opublikowanego `Narzedzie.dc.html`.

## 3. Przebieg użytkownika (kroki)

`link` (adres Tripadvisor) → `confirm` (potwierdzenie obiektu) → `scan` (animacja) → `setup` (punkt 1 okres analizy, punkt 2 „Opowiedz nam o swoim obiekcie", przycisk „Przeanalizuj") → `diag` (diagnoza własnego obiektu) → `comp` (wybór **jednego** konkurenta) → `loading` → `report` (raport „Ty kontra konkurent"). Okruszki: 1. Obiekt, 2. Dane, 3. Diagnoza, 4. Konkurent, 5. Raport.

### Okres analizy
- Domyślnie jeden przycisk „31 dni" + data początku (lub wybór miesiąca z listy zamiast wielu przycisków dat, żeby nie mnożyć przycisków przy całym roku). Panel kompaktowy: jedna linia („Okres analizy", „31 dni", „od", lista miesięcy, „lub data", pole daty), pod spodem „Analizujemy: 13 sierpnia – 12 września 2027" i jedna linijka objaśnienia. Zmiana daty przelicza cały raport.
- Wybór daty tylko w sezonie 2027 (od 1 kwietnia do 1 października, tak żeby 31 dni mieściło się w skanie). Dla roku 2026 komunikat wyjaśnia, że dane obejmują sezon 2027.
- „Sezonowo": obiekt otwarty od–do wskazywane miesiącami (zamiast „Mam przerwę w roku"); dni poza sezonem są szare „zamknięte" i nie wchodzą do statystyk własnych.
- Pytanie o min. pobyt: „Czy masz wymaganą minimalną długość pobytu?". Pytanie „Co jest teraz dla Ciebie ważniejsze?" zostało usunięte.

### Diagnoza własnego obiektu
- Czytelny nagłówek z wyraźnie widocznym okresem i krótkim zdaniem (średnia cena, zakres, min. pobyt, oferta w X z N dni).
- Kafelek ceny z wyraźnie oznaczoną **najniższą** (zielony „▼ NAJNIŻSZA CENA") i **najwyższą** (pomarańczowy „▲ NAJWYŻSZA CENA") ceną z datami.
- Dostępne terminy: tekst „Tyle dni jest aktualnie wolnych w Twoim obiekcie na Booking.com na pobyt N nocy. Brak oferty: 15.08. …" + pasek dni (zielony oferta na tę długość, żółty tylko inny pobyt, różowy brak). Zależy od wybranej długości pobytu.
- Minimalny pobyt „od N nocy" (najkrótszy w okresie), w opisie zmiany z datami; nie zależy od wybranej długości pobytu.
- Rabaty za dłuższy pobyt (względem pobytu minimalnego tego samego dnia).
- Usunięto kafelek „Wolne apartamenty ~1,0 średnio" (mało wartościowy) i analizę dni tygodnia (niemiarodajna dla 31 dni).
- Wyjaśnienie, jak liczona jest cena za dzień przy długich pobytach (średnia z nocy; patrz dokument zasad, pkt 6).

### Wybór konkurenta
- Jeden konkurent na start (tekst „Wybierz konkurenta"); wielu konkurentów (6–10) w płatnym raporcie. Kod wieloobiektowy (kalendarz z przyciskami, „Obiekty w skrócie", mapa cen, macierz, pasmo konkurencji) został zachowany w gałęzi `multi`, a nowy widok `duel` włącza się, gdy `usable.length===1`.

### Raport „Ty kontra konkurent" (widok duel)
Kolejność sekcji: pasek metadanych („mikroKlimat II vs Wydma Las · … · pobyt N nocy · 2 osoby · Booking.com", przycisk „Zmień konkurentów") → werdykt → panel okresu → suwak długości pobytu → 3 kafelki KPI → **„Ty kontra X: najważniejsze wskaźniki"** (4 kafelki: Twoja cena vs X [mediana, %], Typowa różnica za noc [zł], Drożej · podobnie · taniej [liczba dni + pasek], Dni bez oferty [Ty · konkurent]) → **„Porównanie wszystkich metryk"** (tabela) → wykres cen dzień po dniu (dwie linie, różowe tło dni bez Twojej oferty) → **„Kalendarze cen obok siebie"** (wspólna skala kolorów, zielona ramka najtańszy dzień, pomarańczowa najdroższy) → **„Mapa dostępności apartamentów"** → **„Kalendarz różnic"** (procent drożej/taniej, pod spodem ceny Ty / on) → „Czy długi pobyt jest tańszy?" (indeks względem 7 nocy w tym samym dniu) → zalecenia z poziomem pewności → „Co jeszcze możemy sprawdzić?" (oferta płatna) → stopka.

Tabela „Porównanie wszystkich metryk": najniższa cena (z datą), najwyższa cena (z datą), rozstęp cen (zł i %), średnia cena za noc (przy przełomie miesięcy osobno dla każdego miesiąca), ceny za noc przy 2/3/5/7/14 nocach, rabat za dłuższy pobyt, minimalny pobyt, dni z ofertą na wybraną długość. Kolumna „Różnica": pomarańczowy drożej, zielony taniej, „≈ tak samo" poniżej 2%.

Wspólny stan długości pobytu (`los`, 2/3/5/7/14): przyciski „Długość pobytu" nad tabelą, kalendarzem cen, mapą dostępności, kalendarzem różnic i wykresami; zmiana w jednym miejscu zmienia wszystkie.

## 4. Model danych narzędzia (`tooldata4.json`)

- `props[]`: `{id, name, own, active, p, q, f}`; `active` = obiekt ma jakąkolwiek ofertę w sezonie 2027 w Booking.com (nieaktywne są pomijane z komunikatem).
- `p[dzień][9 długości]`: cena za noc w zł dla długości `LS=[1,2,3,4,5,6,7,10,14]` nocy; 0/brak = brak oferty na tę długość. Dzień = indeks od 1.04.2027 (`NDAY` dni).
- `f[dzień]`: liczba wolnych apartamentów ze sondy dla pobytu 7 nocy, obcięta do 8.
- `q`: pole pomocnicze skanu, nieużywane w raporcie v12 (znaczenia nie spisano w tej sesji; sprawdzić w generatorze danych StayLyzer).
- Minimalny pobyt w danym dniu = najkrótsza długość z ofertą (`minDay`).
- Pomocnicze funkcje: `stats(o,a,b,L,skip)`, `cardOf`, `buildCal`, `hasOffer`, `minDay`, `msSegs/msBig/msList/msRange`, `niceAxis`, `isClosed` (zamknięcie sezonowe liczone miesiącami), `dd` (DD.MM), `dlong` (np. „środa 1 września"), `MG` (miesiące w dopełniaczu, indeks od 0), `MN` (miesiące w mianowniku, indeks od 1), `median`, `mean`, `nl(n)` (odmiana „noc/noce/nocy").

## 5. Ograniczenia demo (powiedzieć użytkownikowi lub trzymać w pamięci)

- Dane to jednorazowa migawka; brak skanu na żywo (wymaga serwera pośredniczącego, bo Xotelo nie ma CORS).
- Tylko Booking.com, 2 osoby, tylko 11 obiektów z Jastarni i sezon 2027.
- Liczba wolnych apartamentów tylko dla pobytu 7 nocy i z limitem 8.
- Dane z formularza „Opowiedz nam o swoim obiekcie" nie są zapisywane (brak backendu).
- Informacje o obiekcie z Tripadvisor (zdjęcie, ocena, adres) nie są pobierane. Rozważane: Tripadvisor Content API (klucz API + serwer pośredniczący) — decyzja niepodjęta.
- Brak weryfikacji wielkości/standardu porównywanych obiektów.

## 6. Decyzje i preferencje Kamila (dla przyszłych iteracji)

- Interfejs po polsku, nowoczesny, czytelny, bez zagęszczania danych w nagłówkach; zwięzłe panele (nie zajmować strony).
- Wyraźnie pokazywać analizowany okres i oznaczać najniższą/najwyższą cenę.
- Jeden konkurent w darmowej wersji; więcej w płatnym raporcie; ale zachować w kodzie wersję wieloobiektową.
- Metryki mają faktycznie coś porównywać, a nie tylko średnia; nie zawalać tabeli (stąd zestaw: min z datą, max z datą, rozstęp, średnie miesięczne).
- Kalendarz/mapa dostępności „SUPER": zostawić i rozwijać; suwak długości pobytu nad każdą sekcją.
- Nie odsyłać do panelu Booking.com; podawać, co sam wpisał.
- Na razie „zostawiamy tak jak jest" (stan v12). Dalsze prace dopiero na jego sygnał.

## 7. Dalsze kroki do rozważenia (nie zlecone)

- Serwer pośredniczący (np. Cloudflare Worker) i skan na żywo; cache.
- Tripadvisor Content API do karty potwierdzenia obiektu.
- Zapis formularza i leadów (webhook Make.com → arkusz + e-mail), bramka e-mail dla pełnego raportu.
- Sonda dostępności dla innych długości (3, 14 nocy) — koszt wielokrotności zapytań.
- Analiza w segmentach (wykrywanie skoków ceny/zmian min. pobytu) przy okresach dłuższych niż miesiąc.
- Ręczna weryfikacja oferty 14 nocy od 19.08 do 2.09 na Booking.com (hipoteza droższej jednostki, 875 zł).
- Wskaźniki do dodania, gdy będzie więcej danych: tempo wyprzedaży (skany cykliczne), alerty zmian cen konkurenta, indeks pozycji cenowej w paśmie 6–10 konkurentów, imprezy/święta na osi czasu.
