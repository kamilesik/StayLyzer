# SmartPortier / Apartmeter / StayLyzer: przekazanie projektu do Claude Code

> **Dokument historyczny, stan z 4.12.2026.** Aktualne zasady są w `CLAUDE.md` w katalogu głównym.

Stan na **2026-12-04**. Wersja bazowa: tag git `wersja-bazowa` (nazwa: „SmartPortier wersja bazowa v16”).
Właściciel: **Kamil Bławat** (apartamenty mikroKlimat, Jastarnia; kontakt przez repo `kamilesik/staylyzer`). Język pracy: **polski**.

Ten plik jest punktem wejścia. Zbiera wszystko, co powstało w czatach, w Projekcie „DYNAMIT” na claude.ai, w pamięci Claude i w artefakcie, tak żeby można było kontynuować pracę w Claude Code bez dostępu do tamtych miejsc.

---

## 1. Czym jest projekt (jednym akapitem)

Trzy powiązane rzeczy:

1. **StayLyzer**: kolektor cen konkurencji (Python + GitHub Actions) zasilany darmowym, nieoficjalnym API **Xotelo** (dane z TripAdvisor/Booking.com), z panelem w przeglądarce (GitHub Pages). Zastępuje stary system w Google Sheets + Apps Script („mikroKlimat - Monitoring konkurencji”). Monitoruje sezon **majówka–październik 2027** dla mikroKlimatu i konkurentów w Jastarni.
2. **SmartPortier**: planowany hub darmowych (potem płatnych) narzędzi po polsku dla małych hoteli i apartamentów. Nazwa wybrana przez Kamila. Strona główna hubu = prototyp `prototyp/Main.dc.html`.
3. **Apartmeter**: pierwsze narzędzie SmartPortier (magnes na klientów): raport „Ty kontra konkurent” z analizą cen na Booking.com. Prototyp = `prototyp/Narzedzie.dc.html`, działa na jednorazowym skanie 11 obiektów z Jastarni (1.04–31.10.2027).

Cel biznesowy: hub → darmowy raport → e-mail → demo/rozmowa → produkty płatne (monitoring cykliczny, alerty). Start na polskim rynku, potem zagranica. Dodatkowo Kamil chce sam korzystać z narzędzia do dynamicznych cen w mikroKlimat (9 apartamentów; rezerwacje głównie przez własną stronę twojmikroklimat.pl i część przez Booking.com; sezon tylko majówka–koniec października).

---

## 2. Gdzie co leży (mapa repozytorium)

| Ścieżka | Zawartość |
|---|---|
| `README.md` | opis kolektora StayLyzer i uruchomienia na GitHub Actions |
| `config.yml` | obiekty, strefy częstotliwości skanów, limity |
| `staylyzer/` | `collector.py`, `export.py`, `monthscan.py` (skan miesiąca/sezonu), `demo_report.py` |
| `.github/workflows/` | `collect.yml` (codzienny kolektor), `monthscan.yml` (zlecany skan), `pages.yml` (publikacja `docs/`) |
| `scans/requests/*.json` | zlecenia skanów miesiąca (wyzwalają `monthscan.yml`) |
| `data/monthscan/sezon2027-04…10.json` | **surowe dane skanu sezonu 2027** (źródło danych dla Apartmetera) |
| `data/obs/2026-12.csv`, `data/fx.csv`, `data/coverage.json`, `data/runs.csv` | dane codziennego kolektora, kursy, zasięg, log przebiegów |
| `docs/` | panel GitHub Pages: `index.html` (panel), `raport.html`, `demo.html` (makieta raportu „po pierwszym skanie”), `data.json` |
| **`smartportier/prototyp/Main.dc.html`** | strona główna SmartPortier (v16, patrz pkt 5) |
| **`smartportier/prototyp/Narzedzie.dc.html`** | narzędzie Apartmeter (stan v12, ok. 200 tys. znaków, dane wbudowane) |
| `smartportier/prototyp/canvas.json` | układ „tablicy” (Design canvas) z artefaktu |
| `smartportier/prototyp/mikroklimat-cennik-stary-raport.html` | wcześniejszy raport „Cennik mikroKlimat” (HTML, stan sprzed prac nad narzędziem) |
| `smartportier/docs/` | zbiór dokumentów wiedzy (pkt 8) |
| `smartportier/dane-demo/tooldata4.json` | dane narzędzia w formacie wstrzykiwanym do `Narzedzie.dc.html` (zmienna `D`) |
| `smartportier/narzedzie-generator/` | archiwum skryptów, którymi powstawał prototyp (nieaktualne jako źródło, patrz pkt 6) |

---

## 3. Co wiem o właścicielu i jego decyzjach

Zebrane z rozmów i z pamięci (wszystko to Kamil powiedział sam):

- Zbudował stary monitoring w Arkuszach Google (zebrano 40 937 cen, 82 629 testów liczby pokoi, 5 704 ceny wg długości pobytu, 2 966 sprawdzeń rynku w ~4 miesiące). Arkusz: „mikroKlimat - Monitoring konkurencji” (na Google Drive właściciela; identyfikatora i adresu nie zapisujemy w publicznym repo). Jest bliski limitu 10 mln komórek, stąd nowe narzędzie.
- Nowe narzędzie ma być **darmowe**, z dashboardem po polsku, działać w tle jak arkusz, być jak najprostsze; Xotelo jako źródło akceptuje (ryzyko zdefiniowane w pkt 9).
- Konkurenci lato 2027: własny obiekt + dotychczasowych 8 konkurentów minus dwóch bez ofert (Willa Cove, Apart Morze) plus Dom Zdrojowy i Hotel Jastarnia. W `config.yml` są też Apartamenty Białe Piaski i Apartamenty Zatoka.
- Pensjonat otwarty **tylko od majówki do końca października**; rezerwacje na sezon są przyjmowane od grudnia–stycznia. Monitorować wyłącznie sezon, nie święta/sylwester.
- Minimalny pobyt mikroKlimatu: w sezonie **7 nocy**, a od 1 września **3 noce** (to celowo wybrany okres testowy 13.08–12.09.2027).
- Chce panelu, w którym sam wybiera obiekty do monitoringu (dodawanie/usuwanie bez utraty danych).
- Plan docelowy: strategia cen proponowana z danych + raporty; wprowadzanie cen automatycznie na stronie własnej i Booking.com (na razie tylko tryb rekomendacji).
- Marka: platforma **SmartPortier** (smartportier.pl/.ai/.com wyglądały na wolne; **nie zweryfikowano ani nie kupiono**), narzędzie cen **Apartmeter**. Wcześniej rozważane nazwy: StayLyzer (nazwa repo i kolektora), RateLyzer, StayRatio, StayQuant, kluczyk.pl (zajęte). Domen nie kupiono (stan wiedzy z czatów).
- Wzorce, które Kamil chciał mieć na uwadze: Lodgify Tools (tools.lodgify.com: hub narzędzi, wynik za bramką e-mail, demo), POSitive Hotel (modułowość), Szpiegomat.pl (polski standard prostej strony).
- Moduły inne niż raport cen na start tylko jako opis + „Wkrótce” (+ zapis zainteresowania). Budowa dopiero po sygnale popytu: AI do odpowiedzi na e-maile gości, automatyczne wiadomości (Booking), automatyczne ceny, kalkulatory (prowizja Booking vs bezpośrednio, próg rentowności), generator opisu obiektu, audyt oferty.
- Narzędzie cen: **tylko Booking.com**, jeden okres do 31 dni od wybranej daty, **jeden konkurent** w wersji darmowej (więcej w płatnym raporcie), użytkownik zaczyna od linku Tripadvisor; w wersji demo działa tylko dla 11 obiektów z Jastarni (komunikat o tym w UI).
- Preferencje wizualne/komunikacyjne: bardzo prosto, czytelnie, profesjonalnie; mało tekstu, dużo grafiki/ikon; strona główna to „wizytówka”; wyraźnie zaznaczyć „wersja podstawowa za darmo”; nie odsyłać użytkownika do panelu Booking, tylko podawać, co sam wpisał.
- Nie lubi: długich opisów, zawijających się tytułów, nierównych kafelków, rysunków zamiast ikon (domki w kroku 2 zamieniono na budynki hotelowe).

---

## 4. Stan prototypu: Apartmeter (`Narzedzie.dc.html`, v12)

Pełny opis (przebieg kroków, układ raportu, zachowanie okresu, diagnozy, widoku `duel`, model danych, funkcje pomocnicze) jest w **`smartportier/docs/smartportier-apartmeter-wiedza-projektu.md`**. Reguły liczenia statystyk w **`smartportier/docs/zasady-analizy-danych-i-wnioskow.md`**; przeczytaj go przed każdą zmianą metryk lub wniosków (błędy z przełomu miesięcy: wspólne dni, wskaźniki dzienne, mediana, „brak oferty ≠ zajęte”).

Skrót:
- Przebieg: link Tripadvisor → potwierdzenie obiektu → skan (animacja) → dane o obiekcie → diagnoza → wybór **jednego** konkurenta → raport „Ty kontra konkurent”.
- Dane: wbudowane w plik (zmienna `D`, ok. 58 tys. znaków JSON, 11 obiektów × dni 1.04–31.10.2027 × 9 długości pobytu `LS=[1,2,3,4,5,6,7,10,14]`), kurs EUR→zł **4,4418**, skan z **2026-12-04**.
- Obiekt własny w demo: mikroKlimat II (Apartament 1) `g815488-d15847702`; przykładowy konkurent: Wydma Las `g815488-d26578160`.
- Raport: werdykt, panel okresu, wspólny suwak długości pobytu (2/3/5/7/14) nad każdą sekcją, kafelki wskaźników, tabela porównania metryk (min/max z datą, rozstęp, średnie miesięczne, ceny za 2/3/5/7/14 nocy, rabat, minimalny pobyt, dni z ofertą), wykres dzień po dniu, kalendarze cen obok siebie, mapa dostępności, kalendarz różnic, „Czy długi pobyt jest tańszy?” (indeks względem 7 nocy w tym samym dniu), zalecenia z poziomem pewności.
- Kod wieloobiektowy (6–10 konkurentów, wersja płatna) jest zachowany; widok `duel` włącza się, gdy użyteczny jest jeden konkurent.

**Znane ograniczenia demo**: jednorazowa migawka (brak skanu na żywo), tylko Booking.com i 2 osoby, tylko 11 obiektów z Jastarni i sezon 2027, liczba wolnych apartamentów tylko dla 7 nocy i z limitem 8, formularz „Opowiedz nam o swoim obiekcie” niczego nie zapisuje, brak danych z Tripadvisor (zdjęcie, ocena), brak weryfikacji porównywalności obiektów.

---

## 5. Stan prototypu: strona główna (`Main.dc.html`, v16)

Zmiany po v12 (nie są opisane w starszych dokumentach):

- **Hero:** zielona plakietka „Wersja podstawowa: za darmo”; nagłówek **„Porównaj swoje ceny z konkurentem”** (wcześniej „Zobacz, jak Twoje ceny wypadają na tle konkurenta.”, zawijał się w 3 linie); jedno zdanie opisu: „Podaj link do obiektu z Tripadvisor. Raport gotowy w minutę.”; **4 kafelki z ilustracjami** 2×2 (Ceny dzień po dniu, Dni bez oferty, Dostępność, Konkretne zalecenia); przyciski „Sprawdź swoje ceny za darmo” (→ `Narzedzie.dc.html`) i „Jak to działa” (→ `#jak`); mikrotekst „Bez karty płatniczej. Po polsku.”
- **Karta „Przykładowy raport”** (po prawej): prawdziwe dane, wniosek „Do końca sierpnia ceny podobne, od września jesteś o 15–39% droższy.” (zdanie o 3 dniach bez oferty usunięto), legenda, wykres SVG cen za 7 nocy mikroKlimat II vs Wydma Las 13.08–12.09.2027 (Ty 502 zł, Konkurent 360 zł, +15% do +39%, linia 1 września: min. pobyt 7→3 noce), zalecenie „przetestuj niższą cenę w wolnych terminach”.
- **„Raport w trzech krokach”** (podtytuł „Bez arkuszy i bez zgadywania.”): 3 karty z ilustracjami SVG: (1) pole linku + karta obiektu, (2) **dwa budynki hotelowe „Ty” (niebieski) i „Konkurent” (zielony)** z plakietką „vs”, (3) mini wykres z „+11%” i ptaszkiem; opis kroku 3 podkreśla „Wersja podstawowa za darmo”.
- **„Narzędzia dla Twojego obiektu”** (podtytuł „Więcej modułów już wkrótce.”): 6 kart z ilustracją, kategorią, plakietką „Dostępne · za darmo” / „Wkrótce”, tytułem, opisem i CTA; niedostępne wyszarzone (tło `#ECEDF0`, grayscale, opacity .5).
- Sekcje niżej: „dlaczego”, formularz zapisu e-mail (nie zapisuje danych), FAQ, stopka.
- Sprawdzone wizualnie tylko na szerokości laptopa; **widoku mobilnego nie sprawdzano**.

---

## 6. Jak kontynuować w Claude Code (ważne, praktyczne)

**Format `.dc.html`.** Oba pliki to strony typu „Design canvas” z claude.ai: znaczniki `<x-dc>`, `<sc-for list="{{x}}" as="c">`, `<sc-if value="{{x}}" ...>`, w szablonie wyłącznie dziury `{{kropkowa.ścieżka}}` (bez wyrażeń), logika w `class Component extends DCLogic` (`renderVals()`, `setState`, `onClick="{{fn}}"`). Do ich wyrenderowania potrzebne jest środowisko uruchomieniowe artefaktu (dc-runtime), którego **nie ma w tym repozytorium**. Szczegóły i pułapki (np. `<text>` SVG z dziurami nie renderuje się; etykiety danych robić jako elementy HTML nad SVG) są w `smartportier-apartmeter-wiedza-projektu.md`, pkt 2.

Dwie drogi:
1. **Dalej jako artefakt na claude.ai** (najmniej pracy, podgląd działa): artefakt „SmartPortier: prototyp strony”, slug `6bd166e1-3fee-4905-a018-dc6851619902`, URL https://claude.ai/artifact/EKChhYwJ6qdUsC7Dhr36z5, ostatnia wersja `1796390747-83bd` (v16 strony głównej). Pliki w repo są kopią tej wersji. Publikacja: narzędzie `publish_files` w trybie patch, `as` = `project/Main.dc.html` lub `project/Narzedzie.dc.html`, `base_version` = bieżąca wersja z `get_artifact`; instrukcje typu pobrać `read_file` ze ścieżką `SKILL.md` przy otwartym artefakcie. Plik musi być w katalogu roboczym, nie w `/tmp`.
2. **Przepisanie na zwykły statyczny HTML/JS** (do wdrożenia na GitHub Pages / własnej domenie, bo artefakt nie jest „stroną produkcyjną”). Format dc jest cienki: szablon z dziurami + jedna klasa logiki, więc konwersja jest wykonalna, ale **nie została zrobiona ani sprawdzona**. To naturalny pierwszy krok produkcyjny.

**Generatory.** `smartportier/narzedzie-generator/` to ocalałe skrypty ze ścieżki `/tmp` (łańcuch `gen_narz6 → … → gen_narz12.py`, łatki `patch11/12.py`, testy węzłowe `t11.js`/`t12.js`, skrypt podglądu `look9.py`, łatka strony głównej v16). Odnoszą się do ścieżek `/tmp/narz_v3.html` itd., które nie istnieją poza tamtą sesją. **Źródłem prawdy jest `prototyp/Narzedzie.dc.html`**, nie generatory; zmiany rób bezpośrednio w pliku (testy logiki: harness w Node z atrapą `DCLogic`, wyciągnięcie najdłuższego `<script>`, `eval`, wywołanie `renderVals()` dla kombinacji stanu).

**Dane.** `smartportier/dane-demo/tooldata4.json` powstał ze skanu `data/monthscan/sezon2027-*.json`. Skrypt budujący go z tych surowych plików nie przetrwał (był ad hoc w sesji). Jeśli trzeba odświeżyć dane narzędzia, odtwórz transformację według modelu w pkt 4 dokumentu wiedzy (p[dzień][długość], f[dzień], `active`) i sprawdź 1–2 wartości ręcznie na surowych JSON.

**Pierwsze rzeczy do zrobienia (sugestia, nie zlecone):**
1. Sprawdzić stronę główną na telefonie (szerokości 360–414 px).
2. Zdecydować o wdrożeniu: artefakt vs statyczny HTML (pkt wyżej), domena SmartPortier.
3. Serwer pośredniczący z cache dla Xotelo (np. Cloudflare Worker), bo Xotelo nie ma CORS: bez tego nie ma skanu na żywo.
4. Zapis leadów i formularza: webhook Make.com → arkusz + e-mail (Kamil zna Make.com), bramka e-mail dla pełnego raportu; zgoda marketingowa osobno i niezaznaczona (RODO).
5. Tripadvisor Content API do karty potwierdzenia obiektu (klucz API + serwer): **decyzja niepodjęta**.
6. Uzupełnić dokumenty o ewentualne zmiany po tej wersji bazowej.

---

## 7. Dane i skany (StayLyzer)

- Skan sezonu 2027 wykonano 2026-12-04 przez workflow `monthscan.yml` na zleceniach z `scans/requests/`; wszystkie obiekty, pełny zestaw długości pobytu i liczby apartamentów; wyniki w `data/monthscan/`.
- Wcześniejsze skany testowe: `lipiec2027-apartamenty/pokoje/test.json`.
- Kolektor codzienny (`collect.yml`) zbiera dla `config.yml` ceny w strefach częstotliwości zależnych od odległości terminu; waluta EUR (Xotelo nie obsługuje PLN, panel przelicza kursem NBP).
- Dane z API: portal, kod, cena za pokój za noc. Brak: polityki anulacji, opłat dodatkowych, typu pokoju, liczby wolnych pokoi. `chk_out` musi być przed miesiącem kalendarzowym po `chk_in` (praktycznie 28–30 nocy). Xotelo zwraca ceny na terminy ≥360 dni do przodu.
- Zapytania kosztują: nie zwiększać liczby długości pobytu/liczby osób bez przeliczenia budżetu zapytań (patrz `smartportier/docs/architektura-nowego-narzedzia-monitoringu.md`).

---

## 8. Dokumenty wiedzy (kopie z Projektu DYNAMIT na claude.ai)

W `smartportier/docs/`:

| Plik | O czym |
|---|---|
| `smartportier-apartmeter-wiedza-projektu.md` | pełna wiedza o prototypie Apartmeter i projekcie (stan v12; ten plik `HANDOFF.md` uzupełnia go o stronę główną v13–v16) |
| `zasady-analizy-danych-i-wnioskow.md` | **zasady statystyczne i checklista przed publikacją metryk** |
| `staylyzer-platforma-narzedzi-plan.md` | plan platformy: wzorce (Lodgify, POSitive Hotel), rynek PL, architektura hubu, lejek, fazy 0–4, ryzyka |
| `architektura-nowego-narzedzia-monitoringu.md` | audyt starego systemu, luki w danych, wyniki testów API, architektura docelowa (SQLite, planista, tryby uruchomienia), plan wdrożenia |
| `revenue-management-playbook.md` | playbook zarządzania cenami (synteza ~45 artykułów PriceLabs; źródło marketingowe, deklarowanych zysków nie powtarzać jako fakt) |

---

## 9. Ryzyka i otwarte kwestie

- **Xotelo** jest nieoficjalne i darmowe, bez limitów, regulaminu i gwarancji ciągłości; plan B: adapter dostawcy, płatne API. Warunki użytkowania danych TripAdvisor/portali nie są sprawdzone, a przed publicznym udostępnieniem trzeba je sprawdzić (to nie jest porada prawna).
- „Brak oferty” ≠ „zajęte” (wyprzedane, min. pobyt, zamknięta sprzedaż, brak oferty dla liczby gości). W UI pisać „prawdopodobnie zajęte”.
- Porównywalność obiektów (wielkość, standard) nie jest weryfikowana.
- RODO: zgody, polityka prywatności, regulamin, zastrzeżenie, że ceny to dane z publicznych portali.
- Nazwy/domeny/znaki towarowe SmartPortier, Apartmeter: nie zweryfikowano (TMview).
- Prototyp jest zamkniętym demo na danych z Jastarni; do rzeczywistych klientów brakuje backendu (skan na żywo, zapis leadów).
- Wiedza z konkurencji PL (Hotres, Smoobu, PriceLabs PL itd.) pochodzi z kilku wyszukiwań, nie z pełnego audytu.

---

## 10. Kolejność czytania dla nowej sesji w Claude Code

1. Ten plik (`HANDOFF.md`) i `CLAUDE.md` w katalogu głównym.
2. `smartportier/docs/zasady-analizy-danych-i-wnioskow.md` (zanim zmienisz jakąkolwiek liczbę w raporcie).
3. `smartportier/docs/smartportier-apartmeter-wiedza-projektu.md` (szczegóły prototypu).
4. Dopiero potem kod: `smartportier/prototyp/*.dc.html`, `staylyzer/*.py`, `config.yml`.
