# Pośrednik strony „Analiza obiektu” (Cloudflare Worker)

Strona analizy jest statyczna. Uruchomienie analizy wymaga tokenu GitHub, którego nie można umieścić na
stronie, więc trzyma go ten mały pośrednik. Bezpłatny plan Cloudflare (100 000 zapytań dziennie) wystarcza.

## Konfiguracja (ok. 10 minut, raz)

1. **Token GitHub**: GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token.
   - Repository access: *Only select repositories* → `StayLyzer` i `smartportier-dane`.
   - Permissions: **Actions: Read and write**, **Contents: Read-only**.
   - Wygaśnięcie: np. 1 rok. Skopiuj token.
2. **Cloudflare**: załóż bezpłatne konto na dash.cloudflare.com → Workers & Pages → Create → Worker
   (Hello World) → nazwa `smartportier-posrednik` → Deploy → Edit code → wklej całą zawartość `worker.js`
   → Deploy.
3. W Workerze: Settings → Variables and Secrets:
   - `GH_TOKEN` (Secret): token z punktu 1,
   - `KOD` (Secret): kod dostępu do wersji demonstracyjnej (np. 6 cyfr); strona zapyta o niego raz,
   - `LIMIT_DZIENNY` (Text): `10` (najwyżej tyle analiz dziennie),
   - `SWIEZE_GODZIN` (Text, opcjonalnie): `24` (ta sama analiza z młodszymi danymi pokazuje się od razu; 0 = wyłączone),
   - `RAPIDAPI_KEY` (Secret, opcjonalnie): klucz RapidAPI do testu DataCrawlera (`GET /dc/...`). Wdrożenie przez wrangler nie usuwa sekretów.
   - `LIMIT_PROB` (Text, opcjonalnie): `40` (najwyżej tyle szybkich sprawdzeń konkurencji dziennie),
   - `ORIGINS` (Text): na razie puste.
4. Adres Workera (np. `https://smartportier-posrednik.<konto>.workers.dev`) wpisz w stronie analizy
   (`narzedzia/analiza/index.html`, stała `POSREDNIK`).

Albo z wiersza poleceń: `npx wrangler deploy`, potem `npx wrangler secret put GH_TOKEN` i `... KOD`.

**Aktualizacje kodu wdrażają się same**: workflow `.github/workflows/worker.yml` wdraża `worker.js` po każdej zmianie w `smartportier/posrednik/` na main (sekret repozytorium `CLOUDFLARE_API_TOKEN`, token z szablonu „Edit Cloudflare Workers”). Sekrety i zmienne ustawione w panelu Cloudflare zostają bez zmian (`keep_vars = true`).

## Przeniesienie na własny serwer

Strona zna tylko adres pośrednika i cztery adresy (`POST /analiza`, `GET /status/<id>`, `GET /raport/<id>`,
`POST /monitoring/<id>`, nagłówek `X-Kod`). Serwer, który odpowiada tak samo, zastępuje Workera bez zmian
w stronie: wystarczy zbudować ją z nowym adresem (`tools/build_analiza.py --posrednik https://...`).
Na serwerze analiza może działać bez GitHub Actions (te same polecenia `python -m staylyzer.analiza`).

## Koszty i limity

- Jedna analiza: obiekt + 6 konkurentów, czerwiec–wrzesień co 2 dni, 3 i 7 nocy, 2 i 4 osoby ≈ 7 × 244 ≈ 1700
  zapytań do Xotelo, ok. 5–8 minut (po 3 obiekty naraz) i ok. 25 minut działania GitHub Actions
  (prywatne repozytorium: 2000 bezpłatnych minut miesięcznie).
- „Dodaj do stałego monitoringu” dopisuje obiekty do `config.yml` (limit `max_properties`).
