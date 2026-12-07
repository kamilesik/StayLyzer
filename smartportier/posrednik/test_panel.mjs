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
globalThis.fetch = async url => {
  const m = String(url).match(/contents\/(.+)$/);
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
console.log("test_panel: OK");
