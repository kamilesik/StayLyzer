// Test dostępu do panelu klienta: kod klienta otwiera tylko jego panel, kod administratora wszystko. node test_panel.mjs (bez sieci).
import assert from "node:assert/strict";
import {webcrypto, createHash} from "node:crypto";
globalThis.crypto ??= webcrypto;
const worker = (await import("./worker.js")).default;
const hash = t => createHash("sha256").update(t).digest("hex");
const PLIKI = {
  "klienci/mikroklimat/dostep.json": JSON.stringify({kody_sha256: [hash("kod-klienta-1")]}),
  "klienci/mikroklimat/panel.json": JSON.stringify({klient: "mikroklimat"}),
  "klienci/inny/panel.json": JSON.stringify({klient: "inny"}),
  "klienci/mikroklimat/skrot.json": JSON.stringify({klient: "mikroklimat", nazwa: "mikroKlimat", uwagi: []}),
  "klienci/inny/skrot.json": JSON.stringify({klient: "inny", nazwa: "Inny", uwagi: []}),
  "monitoring/panel.json": JSON.stringify({miejscowosci: []}),
  "klienci/mikroklimat/kalendarz-2027.json": JSON.stringify({klient: "mikroklimat", dni: []}),
  "klienci/mikroklimat/konkurencja/tempo.json": JSON.stringify({klient: "mikroklimat", odczyty: []}),
  "silnik/symulator_panel.py": "def symuluj(p):\n    return {}\n",
};
let zapisane = null;
const wyzwolone = [];
globalThis.fetch = async (url, init = {}) => {
  const m = String(url).match(/contents\/(.+)$/);
  if (m && m[1].endsWith("ustawienia.json")) {
    if (init.method === "PUT") { zapisane = JSON.parse(init.body); return new Response("{}", {status: 201}); }
    return zapisane ? new Response(JSON.stringify({sha: "abc", content: zapisane.content})) : new Response("{}", {status: 404});
  }
  if (m && m[1] === "klienci") return new Response(JSON.stringify([{type: "dir", name: "mikroklimat"}, {type: "dir", name: "inny"},
    {type: "dir", name: "_wzory"}, {type: "file", name: "x.md"}]));
  if (String(url).includes("/dispatches")) { wyzwolone.push(JSON.parse(init.body).inputs); return new Response(null, {status: 204}); }
  if (m && PLIKI[m[1]]) return new Response(PLIKI[m[1]]);
  return new Response("{}", {status: 404});
};
const env = {KOD: "admin", GH_TOKEN: "x"};
const zapytaj = async (sciezka, kod) => worker.fetch(new Request("https://p.example" + sciezka, {headers: kod ? {"X-Kod": kod} : {}}), env, {});
assert.equal((await zapytaj("/panel/mikroklimat", "kod-klienta-1")).status, 200);
assert.equal((await (await zapytaj("/panel/mikroklimat", " kod-klienta-1 ")).json()).klient, "mikroklimat");
assert.equal((await zapytaj("/panel/inny", "kod-klienta-1")).status, 401, "kod klienta nie otwiera innego panelu");
assert.equal((await zapytaj("/konsola/monitoring", "kod-klienta-1")).status, 401, "kod klienta nie otwiera konsoli");
assert.equal((await zapytaj("/panel/mikroklimat", "zly")).status, 401);
assert.equal((await zapytaj("/panel/mikroklimat")).status, 401);
assert.equal((await zapytaj("/panel/mikroklimat", "admin")).status, 200, "administrator widzi każdy panel");
assert.equal((await zapytaj("/panel/inny", "admin")).status, 200);
// tempo sprzedaży konkurencji: kod klienta tak, kod innego klienta nie
assert.equal((await (await zapytaj("/panel/mikroklimat/tempo", "kod-klienta-1")).json()).klient, "mikroklimat");
assert.equal((await zapytaj("/panel/inny/tempo", "kod-klienta-1")).status, 401);
// kalendarz cen 2027: kod klienta i administrator; inne nazwy plików nie wychodzą
assert.equal((await (await zapytaj("/panel/mikroklimat/kalendarz-2027", "kod-klienta-1")).json()).klient, "mikroklimat");
assert.equal((await zapytaj("/panel/mikroklimat/kalendarz-2027", "admin")).status, 200);
assert.equal((await zapytaj("/panel/inny/kalendarz-2027", "kod-klienta-1")).status, 401);
assert.notEqual((await zapytaj("/panel/mikroklimat/dostep", "kod-klienta-1")).status, 200, "dowolny plik nie wychodzi");
// ustawienia cen: zapis i odczyt kodem klienta, walidacja zakresów, brak dostępu do cudzych ustawień
const wyslij = (sciezka, kod, body) => worker.fetch(new Request("https://p.example" + sciezka, {method: "POST",
  headers: {"X-Kod": kod, "Content-Type": "application/json"}, body: JSON.stringify(body)}), env, {});
assert.deepEqual(await (await zapytaj("/panel/mikroklimat/ustawienia", "kod-klienta-1")).json(), {});
let r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {poziom: "odwazny",
  skladniki: {pogoda: {stan: "wylaczony"}, dzien_tygodnia: {stan: "zasada", wartosci: {pt: 8, sob: 12}}, zly: {stan: "auto"}}});
assert.equal(r.status, 400, "nieznany składnik odrzucony");
r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {poziom: "odwazny",
  skladniki: {pogoda: {stan: "wylaczony"}, dzien_tygodnia: {stan: "zasada", wartosci: {pt: 8, sob: 12}}},
  typy: {ap4: {cena_bazowa: 450, cena_min: 300, cena_max: 1200, baza_zrodlo: "v2"}}});
assert.equal(r.status, 200);
const u = await (await zapytaj("/panel/mikroklimat/ustawienia", "kod-klienta-1")).json();
assert.equal(u.poziom, "odwazny"); assert.equal(u.kto, "klient"); assert.equal(u.typy.ap4.baza_zrodlo, "v2");
assert.equal(u.skladniki.dzien_tygodnia.wartosci.sob, 12);
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {typy: {ap4: {cena_min: 900, cena_max: 500}}})).status, 400);
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {skladniki: {sezon: {stan: "zasada", wartosci: {lip: 500}}}})).status, 400);
assert.equal((await wyslij("/panel/inny/ustawienia", "kod-klienta-1", {poziom: "ostrozny"})).status, 401, "cudze ustawienia niedostępne");
// top 5 konkurentów i zestaw porównania w strategii
r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {przypnij: [], wyklucz: ["111"], top5: ["222", "333", "111"]}});
assert.equal(r.status, 200);
assert.deepEqual((await r.json()).ustawienia.konkurencja.top5, ["222", "333"], "wykluczony nie trafia do top 5");
r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {top3: ["444"]}});
assert.deepEqual((await r.json()).ustawienia.konkurencja.top5, ["444"], "stary zapis top3 przyjęty jako top5");
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {top5: ["1111", "2222", "3333", "4444", "5555", "6666"]}})).status, 400, "najwyżej 5");
r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {poziom: "zalecany", zestaw_konkurencji: "top5"});
assert.equal(r.status, 200); assert.equal((await r.json()).ustawienia.zestaw_konkurencji, "top5");
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {zestaw_konkurencji: "wszyscy"})).status, 400);
assert.equal((await wyslij("/panel/inny/ustawienia", "admin", {poziom: "ostrozny"})).status, 200, "administrator może zmienić");
// ekran Start: lista obiektów zależy od kodu
const lista = async kod => (await zapytaj("/panel", kod)).json();
assert.deepEqual((await lista("admin")).obiekty.map(o => o.klient), ["mikroklimat", "inny"]);
assert.equal((await lista("admin")).admin, true);
assert.deepEqual((await lista("kod-klienta-1")).obiekty.map(o => o.klient), ["mikroklimat"], "wspólnik widzi tylko swój obiekt");
assert.equal((await lista("kod-klienta-1")).admin, false);
assert.equal((await zapytaj("/panel", "zly")).status, 401);
assert.equal((await zapytaj("/panel")).status, 401);
// wybór konkurencji: osobny zapis nie kasuje strategii, zmiana zleca przeliczenie, walidacja id i limitów
r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {przypnij: ["2509546"], wyklucz: ["265822"], nazwy: {"2509546": "Córka Rybaka", "1": "x"}}});
assert.equal(r.status, 200); assert.equal((await r.json()).przeliczenie, true);
assert.deepEqual(wyzwolone.at(-1), {tryb: "cena-bazowa"});
let u2 = await (await zapytaj("/panel/mikroklimat/ustawienia", "kod-klienta-1")).json();
assert.equal(u2.poziom, "ostrozny", "strategia została"); assert.deepEqual(u2.konkurencja.nazwy, {"2509546": "Córka Rybaka"});
const ile = wyzwolone.length;
r = await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {poziom: "zalecany"});
assert.equal(r.status, 200); assert.equal(wyzwolone.length, ile, "zmiana strategii nie przelicza konkurencji");
u2 = await (await zapytaj("/panel/mikroklimat/ustawienia", "kod-klienta-1")).json();
assert.deepEqual(u2.konkurencja.przypnij, ["2509546"], "konkurencja została po zapisie strategii");
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {przypnij: ["abc"]}})).status, 400);
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {przypnij: ["123", "456"], wyklucz: ["123"]}})).status, 400);
assert.equal((await wyslij("/panel/mikroklimat/ustawienia", "kod-klienta-1", {konkurencja: {przypnij: Array.from({length: 11}, (_, i) => String(1000 + i))}})).status, 400);
assert.equal((await zapytaj("/panel/inny/szukaj?q=abc", "kod-klienta-1")).status, 401, "wyszukiwarka tylko w swoim panelu");
// zmiany zestawu konkurencji: zapis przez workflow (wejście zmiany w base64), bez zapisu pliku przez API
wyzwolone.length = 0;
r = await wyslij("/panel/mikroklimat/zestawy-zmiany", "kod-klienta-1", {"4": {dodaj: ["123456"], usun: ["x"], filtry: {ocena_min: 12}}});
assert.equal(r.status, 200);
assert.equal(wyzwolone.length, 1); assert.equal(wyzwolone[0].etap, "zmiany"); assert.equal(wyzwolone[0].klient, "mikroklimat");
const zz = JSON.parse(decodeURIComponent(escape(atob(wyzwolone[0].zmiany))));
assert.deepEqual(zz["4"].dodaj, ["123456"]); assert.deepEqual(zz["4"].usun, []); assert.equal(zz["4"].filtry.ocena_min, 10); assert.equal(zz.kto, "klient");
assert.equal((await wyslij("/panel/inny/zestawy-zmiany", "kod-klienta-1", {"4": {dodaj: []}})).status, 401);
console.log("test_panel: OK");

// „Tempo sprzedaży i obniżki”: tryb w każdym stanie, liczby w zakresach, nieznane klucze odrzucone
{
  const post = async b => worker.fetch(new Request("https://p.example/panel/mikroklimat/ustawienia", {method: "POST", headers: {"X-Kod": "admin"}, body: JSON.stringify(b)}), env, {});
  let r = await post({skladniki: {tempo: {stan: "auto", wartosci: {tryb: "propozycje", obnizka_max_proc: 5}}}});
  assert.equal(r.status, 200);
  assert.deepEqual((await r.json()).ustawienia.skladniki.tempo, {stan: "auto", wartosci: {tryb: "propozycje"}}, "w stanie auto tylko tryb");
  r = await post({skladniki: {tempo: {stan: "zasada", wartosci: {tryb: "auto", obnizka_max_proc: 15, sama_max_proc: 5, miesiace_wyprzedajace: [8, 7, 7], dni_ochrony: 45}}}});
  assert.equal(r.status, 200);
  assert.deepEqual((await r.json()).ustawienia.skladniki.tempo.wartosci, {tryb: "auto", obnizka_max_proc: 15, sama_max_proc: 5, miesiace_wyprzedajace: [7, 8], dni_ochrony: 45});
  assert.equal((await post({skladniki: {tempo: {stan: "zasada", wartosci: {obnizka_max_proc: 90}}}})).status, 400, "ponad 30% odrzucone");
  assert.equal((await post({skladniki: {tempo: {stan: "zasada", wartosci: {cokolwiek: 1}}}})).status, 400, "nieznany klucz odrzucony");
  assert.equal((await post({skladniki: {tempo: {stan: "auto", wartosci: {tryb: "szalony"}}}})).status, 400, "nieznany tryb odrzucony");
  assert.equal((await post({skladniki: {tempo: {stan: "zasada", wartosci: {potwierdzenia: 4, potwierdzenia_zawrotu: 2}}}})).status, 400);
  console.log("tempo w ustawieniach: OK");
}

// symulator cen: pliki silnika tylko z listy i tylko z kodem
assert.equal((await zapytaj("/panel/mikroklimat/silnik/symulator_panel.py", "kod-klienta-1")).status, 200);
assert.match(await (await zapytaj("/panel/mikroklimat/silnik/symulator_panel.py", "admin")).text(), /def symuluj/);
assert.equal((await zapytaj("/panel/mikroklimat/silnik/symulator_panel.py")).status, 401, "bez kodu nie ma silnika");
assert.notEqual((await zapytaj("/panel/mikroklimat/silnik/..%2Fklienci%2Fmikroklimat%2Fdostep.json", "kod-klienta-1")).status, 200);
assert.notEqual((await zapytaj("/panel/mikroklimat/silnik/zestawy.py", "kod-klienta-1")).status, 200, "tylko pliki z listy");
console.log("symulator: pliki silnika OK");
