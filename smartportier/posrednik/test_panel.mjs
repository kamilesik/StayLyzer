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
  "monitoring/panel.json": JSON.stringify({miejscowosci: []}),
};
let zapisane = null;
globalThis.fetch = async (url, init = {}) => {
  const m = String(url).match(/contents\/(.+)$/);
  if (m && m[1].endsWith("ustawienia.json")) {
    if (init.method === "PUT") { zapisane = JSON.parse(init.body); return new Response("{}", {status: 201}); }
    return zapisane ? new Response(JSON.stringify({sha: "abc", content: zapisane.content})) : new Response("{}", {status: 404});
  }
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
assert.equal((await wyslij("/panel/inny/ustawienia", "admin", {poziom: "ostrozny"})).status, 200, "administrator może zmienić");
console.log("test_panel: OK");
