// Test logowania zbieracza tokenem OIDC GitHuba: node test_zbieracz.mjs (bez sieci, klucz generowany lokalnie).
import assert from "node:assert/strict";
import {webcrypto} from "node:crypto";
globalThis.crypto ??= webcrypto;
const {sprawdzTokenGithuba} = await import("./worker.js");

const b64u = b => Buffer.from(b).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const para = await crypto.subtle.generateKey({name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256"}, true, ["sign", "verify"]);
const jwk = {...(await crypto.subtle.exportKey("jwk", para.publicKey)), kid: "k1"};
const klucze = async () => ({keys: [jwk]});
const teraz = 1_800_000_000;

async function token(dane, kid = "k1", klucz = para.privateKey) {
  const g = b64u(JSON.stringify({alg: "RS256", kid})), d = b64u(JSON.stringify(dane));
  const podpis = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", klucz, new TextEncoder().encode(g + "." + d));
  return g + "." + d + "." + b64u(new Uint8Array(podpis));
}
const dobre = {iss: "https://token.actions.githubusercontent.com", aud: "smartportier", repository: "kamilesik/smartportier-dane", exp: teraz + 300};

assert.equal((await sprawdzTokenGithuba(await token(dobre), teraz, klucze)).repository, "kamilesik/smartportier-dane");
const zle = async (dane, opis, kid, klucz) => assert.rejects(sprawdzTokenGithuba(await token(dane, kid, klucz), teraz, klucze), new RegExp(opis));
await zle({...dobre, repository: "ktos/inny"}, "obce repozytorium");
await zle({...dobre, aud: "inny"}, "zły odbiorca");
await zle({...dobre, iss: "https://evil"}, "zły wystawca");
await zle({...dobre, exp: teraz - 1}, "token wygasł");
await zle(dobre, "nieznany klucz", "k2");
const obca = await crypto.subtle.generateKey({name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256"}, true, ["sign"]);
await zle(dobre, "zły podpis", "k1", obca.privateKey);
// podmieniona treść przy dobrym podpisie
const t = (await token(dobre)).split(".");
t[1] = b64u(JSON.stringify({...dobre, repository: "kamilesik/staylyzer", exp: teraz + 9999}));
await assert.rejects(sprawdzTokenGithuba(t.join("."), teraz, klucze), /zły podpis/);
await assert.rejects(sprawdzTokenGithuba("abc", teraz, klucze), /format/);
console.log("test_zbieracz: OK");

// Kalendarz: przerwy, które dopytujemy osobnym zapytaniem (API ucina dni po wzroście minimalnego pobytu)
const {podejrzanePrzerwy} = await import("./worker.js");
const kal = {"2027-08-01": [900, 7], "2027-08-05": [900, 7], "2027-08-09": [900, 3], "2027-08-20": [900, 7]};
assert.deepEqual(podejrzanePrzerwy(kal, "2027-08-01", "2027-08-31"), ["2027-08-10", "2027-08-21"]);
assert.deepEqual(podejrzanePrzerwy({"2027-05-24": [556, 3]}, "2027-05-01", "2027-05-31"), ["2027-05-25"]);
console.log("Przerwy w kalendarzu: OK");
