# Apartmeter / SmartPortier: zasady analizy danych i wyciągania wniosków (2026-12-04)

Cel dokumentu: żeby żadne narzędzie z tej platformy (prototyp, wersja produkcyjna, raporty PDF, e-maile) nie pokazywało błędnych statystyk i wniosków. Spisane na podstawie błędów, które realnie wyszły w prototypie na danych z Jastarni (mikroKlimat II vs Wydma Las, okres 13.08–12.09.2027, przełom sierpnia i września).

## 0. Najważniejsza zasada

**Porównuj tylko to, co jest porównywalne: ten sam dzień przyjazdu, ta sama długość pobytu, te same obiekty.** Nigdy nie porównuj średniej z jednego zestawu dni ze średnią z innego zestawu dni. Pierwsze pytanie przy każdej liczbie: „z których dni przyjazdu ona pochodzi i czy druga liczba pochodzi z tych samych dni?".

## 1. Zbiór dni musi być wspólny (błąd, który wyszedł)

**Błąd 1: wykres „Czy długi pobyt jest tańszy?"** liczył dla każdej długości pobytu średnią z dni, w których istnieje oferta na tę długość. U właściciela min. pobyt wynosił 7 nocy do 31.08 i 3 noce od 1.09. Oferty na 3 i 5 nocy istniały więc tylko od 1 września (502 zł za noc), a na 7 i 14 nocy także w sierpniu (853 zł). Średnie: 3–5 nocy ≈ 502 zł, 7 nocy ≈ 675 zł. Wniosek „cena rośnie o 27% przy dłuższym pobycie" był fałszywy: to różnica sezonu, nie długości pobytu.

**Zasada:** długości pobytu porównuje się **w obrębie tego samego dnia przyjazdu**. Metoda w prototypie: dla każdego dnia, w którym są ceny dla L i dla pobytu referencyjnego (7 nocy), liczymy cena(L) / cena(7) × 100, potem średnia z tych wskaźników (minimum 3 dni; pod wykresem podawać liczbę dni). Przełom miesięcy nie zaburza wyniku, bo sezon skraca się w liczniku i mianowniku. Pobyt referencyjny: 7 nocy; jeśli ma < 3 dni, wybierz długość z największą liczbą dni.

**Błąd 2: tabela „Cena za noc, 5 nocy: Ty 502 zł vs konkurent 692 zł (▼ 27% taniej)".** Właściciel miał ceny z 12 dni (wrzesień), konkurent z całego okresu (28–31 dni), więc różnica wynikała z sezonu. **Zasada:** średnie dwóch obiektów liczymy **tylko ze wspólnych dni**, w których oba mają cenę. Gdy wspólnych dni jest mniej niż dni któregokolwiek obiektu, pokazujemy „ze wspólnych dni: N". Gdy jeden obiekt nie ma oferty na tę długość: „brak oferty", bez procentu różnicy. Gdy nie ma wspólnych dni: „brak wspólnych dni", bez procentu.

## 2. Przełom miesięcy i sezonów

- Okno analizy (np. 31 dni od dowolnej daty) często obejmuje skok cen (w Jastarni 31.08 → 1.09: 853 → 502 zł) i zmianę wymagań (min. pobyt 7 → 3 noce). **Jedna średnia z całego okna zasłania skok.**
- **Poziomy cen (średnie) pokazuj osobno dla każdego miesiąca kalendarzowego**, gdy okres obejmuje 2–3 miesiące (wiersze „Średnia cena za noc, sierpień / wrzesień", każdy ze wspólnych dni i z zakresem dat w opisie). Przy jednym miesiącu jeden wiersz.
- **Wskaźniki względne liczone dzień po dniu** (indeks ceny dnia, drożej/podobnie/taniej, mediana różnicy, rabat za dłuższy pobyt) są odporne na przełom, bo porównują ten sam dzień. Agreguj je medianą lub średnią wskaźników z dni, nigdy ilorazem dwóch średnich z różnych zbiorów dni.
- **Najniższą i najwyższą cenę zawsze podawaj z datą** („502 zł, przyjazd środa 1 września"). Procent różnicy między najniższą ceną Ty i konkurenta dotyczy zwykle różnych dni, więc to tylko orientacyjny kontekst, nie wniosek o pozycji cenowej.
- **Rozstęp cen** (najdroższy minus najtańszy dzień, w zł i %) mierzy głównie skok sezonowy w oknie, nie „zmienność". Interpretuj ostrożnie: „Twoje ceny skaczą mocniej/słabiej" tylko jako opis.
- Okno przekraczające 3 miesiące: nie dzielić na miesiące w tabeli, wystarczy jedna średnia plus wykres dzień po dniu (do ustalenia przy rozbudowie na cały sezon).
- Przy wnioskach o dłuższym okresie (cały sezon) rozważyć **wykrywanie punktów zmiany** (skok ceny >30% z dnia na dzień, zmiana min. pobytu, zmiana liczby dni bez oferty) i liczyć metryki **osobno w segmentach**, a potem opisać segmenty. Na razie nie zaimplementowane. To najbardziej uniwersalne rozwiązanie, ale podział na miesiące wystarcza do pierwszej wersji.

## 3. „Typowy dzień" = mediana (i jak to tłumaczyć)

- „Twoja cena vs konkurent: +11%" to **mediana** z dziennych wskaźników cena_Ty / cena_konkurenta − 1, liczona tylko z dni, w których oba obiekty mają cenę na wybraną długość pobytu. Mediana to środkowy wynik: w połowie dni różnica jest większa, w połowie mniejsza; nie zaburza jej pojedynczy skok. Opis w UI musi to wyjaśniać i podawać liczbę dni („mediana z 12 porównanych dni").
- Nie nazywać tego „indeksem cenowym" (właściciel uznał to za niejasne). Pokazywać procent ze znakiem i kolorem (pomarańczowy drożej, zielony taniej, neutralny gdy |różnica| < 2%).
- Próg „podobnie" w liczeniu dni drożej/podobnie/taniej: różnica poniżej 3%.
- Mediana też nie wykrywa skoku na przełomie miesięcy (dwie grupy cen). Dlatego głównymi metrykami zostają min/max z datą i średnie miesięczne; „typowy dzień" jest skrótem.

## 4. Co znaczy „brak oferty"

- **Brak oferty ≠ zajęte.** Booking.com (przez Xotelo) nie rozróżnia: wyprzedane, zablokowany kalendarz, niespełniony min. pobyt, brak oferty dla liczby gości. Język w UI: „prawdopodobnie zajęte", „możliwe, że terminy są już zajęte", nigdy „zajęte" jako fakt.
- **Dwa poziomy:** (a) brak jakiejkolwiek oferty w dniu (dla żadnej długości 1–14), (b) brak oferty na wybraną długość L (przy czym na inną jest). W kalendarzach: różowy = (a), żółty = (b) („min. N nocy"). Wskaźnik „Dni bez oferty" liczy (a). „Dni z ofertą na N nocy" liczy (b)+(a) wspólnie i podaje obok „na dowolny pobyt: X".
- **Dostępne terminy zależą od długości pobytu**: dłuższy pobyt wymaga wolnych wszystkich nocy, krótszy niż minimalny nie ma oferty. Nie pisać „to nie zależy od długości pobytu" o terminach. (Taki tekst był błędem i został usunięty.)
- Dni poza sezonem właściciela (zamknięte, np. wpisane w formularzu) nie są „brakiem oferty": wyłączamy je z liczenia statystyk własnego obiektu (funkcja isClosed) i pokazujemy szarym „zamknięte".

## 5. Minimalny pobyt

- Definicja z danych: dla dnia przyjazdu to najkrótsza długość L (z 1,2,3,4,5,6,7,10,14), dla której Booking pokazuje ofertę. Zależy od dnia przyjazdu, **nie** od tego, którą długość pobytu wybrał użytkownik w UI.
- Prezentacja: **duża wartość = najkrótszy minimalny pobyt w okresie** („od 3 nocy"), a w opisie zmiany z datami: „7 nocy (16.08–31.08), 3 noce (01.09–12.09)". Tak samo w tabeli (podpis pod wartością) i w kafelku konkurenta. Nie używać dominanty (najczęstszej wartości) jako głównej liczby, bo ukrywa zmianę.
- Segmenty liczone z dni z ofertą (dni bez oferty są pomijane, nie dzielą segmentu); funkcje msSegs/msBig/msList w kodzie.
- Gdy właściciel wpisał minimalny pobyt w formularzu: **tylko podajemy informację** („Wpisałeś: 7 nocy."). Nie wysyłamy go do panelu Booking.com („sprawdź w panelu"). Wyjątek: informacyjna notatka „W Booking.com widać u Ciebie najkrócej X" gdy różni się.
- Rekomendacje o minimum (dłuższe/krótsze niż u konkurentów) opierają się o wartość najczęstszą w okresie i są oznaczane „pewność niska (przypuszczenie)".

## 6. Cena za noc: co dokładnie jest liczbą

- Cena za noc = najlepsza oferta Booking.com (łączna kwota za pobyt) / liczba nocy, czyli **średnia z nocy pobytu**. Przeliczana z EUR na zł kursem zapisanym w danych (4,4418, skan 2026-12-04).
- Przy pobycie obejmującym przełom (np. 14 nocy od 19.08) cena za noc jest średnią z nocy sprzed i po zmianie cennika. Przypadek 875 zł (14 nocy od 19.08 do 2.09): potwierdzone, że to średnia z nocy. Hipoteza, że Booking pokazał droższą jednostkę (tańszej nie było wolnej przez wszystkie noce), jest bardzo prawdopodobna, ale typ pokoju w danych nie jest widoczny. Dlatego pod wykresami długości pobytu jest zastrzeżenie: „Wzrost ceny przy dłuższym pobycie bywa pozorny: tańszy typ pokoju może nie być wolny przez wszystkie noce".
- Cena dotyczy apartamentu dla **2 osób** (nasz apartament mieści 3–4 osoby; w płatnej wersji planowane 4+). Zastrzeżenie w UI.
- Rabat za dłuższy pobyt = średnia z (cena(L2) / cena(minimalny pobyt tego dnia) − 1) po dniach, w których oba istnieją (minimum 3 dni). To już jest porównanie w obrębie dnia i jest poprawne.

## 7. Dostępność (liczba wolnych apartamentów)

- Źródło: sonda pojemności, czyli zapytania do Booking.com o 1, 2, 3, … apartamentów naraz dla danego dnia przyjazdu; największa liczba, przy której jest oferta, to liczba wolnych jednocześnie. **W skanie demo zmierzone tylko dla pobytu na 7 nocy** (każda kolejna długość to wielokrotnie więcej zapytań) i **z limitem 8** („8+").
- W UI: dla 7 nocy mapa z liczbami; dla innych długości mapa pokazuje tylko „jest oferta" / „min. N" / „brak". Opis wyjaśnia dlaczego (zapytania).
- Duży konkurent (np. Wydma Las) ma prawie zawsze „8+", więc jego liczba wolnych jest nieznana, a mapa mało informacyjna. Nie liczyć z tego zajętości konkurenta. Zajętość własna: tylko gdy właściciel podał liczbę apartamentów i wolnych < 8: 1 − średnio wolnych / liczba apartamentów.
- To liczba apartamentów **z ofertą w Booking.com**, nie pewny stan kalendarza. Wskaźnik niezawodny dla własnego, małego obiektu, słaby dla dużych.
- Najlepszy niecapowany wskaźnik: **dni bez oferty** (nie ma limitu 8).

## 8. Liczność próby i pewność wniosków

- Zawsze podawaj liczbę dni, z których liczony jest wskaźnik („z 12 porównanych dni"). Poniżej 3 dni wskaźnika nie pokazuj (null/„–").
- Wnioski i zalecenia mają etykietę pewności (niska/średnia/wysoka); mało dni = „pewność niska (mało dni)".
- Wniosek „jesteś za drogi" tylko jako hipoteza do testu („jeśli w tych dniach zostają wolne terminy, przetestuj niższą cenę i oceń po 2–3 tygodniach tempem rezerwacji"). Jeden skan = migawka, nie trend.
- Porównywalność obiektów (wielkość, standard, typ apartamentu) nie jest weryfikowana; zastrzeżenie w stopce raportu.

## 9. Analizy, z których zrezygnowano i dlaczego

- **Dzień tygodnia** (indeks cen weekday): przy 31 dniach to po 4–5 próbek na dzień tygodnia i mieszanie sezonów, więc niemiarodajne. Usunięte z tego raportu. Można wrócić przy ≥ 8 tygodniach danych, osobno dla sezonu i poza nim, z minimum 4 próbkami na dzień.
- **Średnia cena jako jedyna metryka**: myląca na przełomie miesięcy, zastąpiona zestawem min/max (z datą) + rozstęp + średnie miesięczne.
- **„Wolne apartamenty średnio 1,0"** jako metryka kafelka: mało wartościowa, usunięta; liczby są tylko na mapie dostępności.
- **Indeks cenowy (konkurent = 100)**: zastąpiony samym procentem z opisem „typowy dzień".

## 10. Checklista przed publikacją każdej metryki/wykresu

1. Z jakich dni pochodzi licznik i mianownik? Czy ten sam zbiór dni? (jeśli nie: wspólne dni albo wskaźniki dzienne)
2. Czy okres obejmuje przełom miesięcy/sezonu/zmianę min. pobytu? (średnie miesięczne, daty zmian)
3. Czy wybrana długość pobytu zmienia sens metryki? Czy są dni „krótszy niż minimalny"?
4. Czy brak oferty jest opisany jako „prawdopodobnie zajęte", a nie fakt?
5. Czy podana jest liczba dni (n) i czy n ≥ 3?
6. Czy liczba jest z limitu pomiaru (8+) lub z jednej długości (7 nocy)? Czy tak oznaczono?
7. Czy dni zamknięte są wyłączone ze statystyk własnych?
8. Test na surowych danych: ręcznie przeliczyć 1–2 wartości (np. z data/monthscan/sezon2027-0X.json) i porównać z tym, co pokazuje UI. Sprawdzić wartości skrajne (min/max z datą).
9. Czy w tekście wniosku nie ma związku przyczynowego bez dowodu („bo", „dlatego") i czy wniosek jest zgodny z wykresem obok?
10. Test w węźle (harness z atrapą DCLogic) dla przypadków: okres przełomowy, jeden miesiąc, brak ofert własnych, brak wspólnych dni, długość pobytu < minimalny, zamknięty sezon.

## 11. Zasady prezentacji (wymagania Kamila)

- Każda sekcja zależna od długości pobytu (tabela, kalendarz cen, mapa dostępności, kalendarz różnic, wykresy) ma **u góry ten sam suwak/przyciski długości pobytu** (jeden wspólny stan).
- Kalendarze obok siebie: **kafelki o stałej wysokości**, ta sama data w tym samym rzędzie u obu obiektów; teksty w kafelkach bez zawijania (ellipsis), np. „min. 7 / nocy".
- Wspólna skala kolorów w kalendarzach cen obu obiektów (inaczej nie da się porównać).
- Kafelki wskaźników: krótkie etykiety, bez zawijania nagłówka (np. „Dni bez oferty", wartość „3 · 0", w opisie „Ty · konkurent"). Wartość w kolorze: pomarańczowy drożej, zielony taniej.
- Nie mieszać w tabeli zbyt wielu metryk. Zestaw cenowy: najniższa (data), najwyższa (data), rozstęp (zł i %), średnie miesięczne, ceny za 2/3/5/7/14 nocy, rabat za dłuższy pobyt, minimalny pobyt, dni z ofertą.
- Ton: zero poleceń „sprawdź w panelu"; informuj, co użytkownik sam wpisał.
- Wyraźnie widoczny analizowany okres (duży nagłówek „Analizujemy: 13 sierpnia – 12 września 2027").

## 12. Lista błędów z tej sesji (czego unikać)

1. Średnie dla różnych długości pobytu liczone z różnych zbiorów dni (sezon wygląda jak rabat/dopłata).
2. Porównanie średnich Ty vs konkurent z różnych zbiorów dni.
3. Stwierdzenie, że dostępność terminów nie zależy od długości pobytu.
4. Wiersz długości pobytu odfiltrowany, gdy był wybraną długością (brakowało ceny za 7 nocy).
5. Dominanta minimalnego pobytu zamiast informacji o zmianie w okresie.
6. Nazwy miesięcy: tablica MN jest indeksowana od 1 (MN[miesiąc]), błąd o jeden dawał „lipiec" zamiast „sierpień".
7. Etykiety kafelków zawijane i nierówne kafelki w kalendarzach (utrudniały porównanie).
8. Metryki bez określenia próby (np. „typowy dzień" bez wyjaśnienia mediany).
