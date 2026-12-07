// SmartPortier: pośrednik strony „Analiza obiektu” (Cloudflare Worker, bezpłatny plan wystarcza).
//
// Strona jest statyczna, a analiza działa w GitHub Actions w prywatnym repozytorium. Pośrednik trzyma token
// GitHub (sekret GH_TOKEN) i robi tylko te rzeczy:
//   GET  /dc/<ścieżka>       test DataCrawler (RapidAPI, sekret RAPIDAPI_KEY), np. /dc/searchDestination?query=…
//   POST /analiza            {obiekt, konkurenci[], od, do, tryb?, nowe?}  → uruchamia workflow „Analiza na żądanie”,
//                            zwraca id; jeśli ta sama analiza ma dane młodsze niż SWIEZE_GODZIN (24), zwraca ją od
//                            razu ({gotowe: true, czas}); nowe: true = zawsze sprawdź na nowo
//                            (tryb "sam" = tylko własny obiekt, bez konkurencji)
//   GET  /status/<id>        postęp (ile obiektów zeskanowano) albo gotowe podsumowanie
//   GET  /raport/<id>        pełny raport HTML
//   POST /monitoring/<id>    dopisuje obiekty analizy do codziennego zbierania cen ({usun: true} = wyłącza)
//   GET  /monitoring         lista monitorowanych obiektów (config.yml) dla strony Monitoring
//   POST /monitoring         {wlacz[], wylacz[], dodaj[{klucz, nazwa}]} → zmiana listy (workflow monitoring.yml)
//   POST /proba              {obiekt, kandydaci[], od, do} → szybka próba: kto już sprzedaje ten termin i za ile
//   GET  /proba/<id>         wynik próby albo {stan: "w_toku"}
// Ochrona: kod dostępu (sekret KOD, nagłówek X-Kod), dzienny limit analiz (zmienna LIMIT_DZIENNY),
// dozwolone pochodzenie strony (zmienna ORIGINS, po przecinku; puste = każde).

const DANE = "kamilesik/smartportier-dane";
const KOD_REPO = "kamilesik/staylyzer";
const KEY_RE = /^g\d+-d\d+$/;
const DATE_RE = /^20\d\d-\d\d-\d\d$/;

function cors(env, req) {
  const origin = req.headers.get("Origin") || "";
  const allowed = (env.ORIGINS || "").split(",").map(s => s.trim()).filter(Boolean);
  const ok = !allowed.length || allowed.includes(origin);
  return {
    "Access-Control-Allow-Origin": ok ? (origin || "*") : allowed[0],
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-Kod",
    "Vary": "Origin",
  };
}

function json(env, req, body, status = 200) {
  return new Response(JSON.stringify(body), {status, headers: {...cors(env, req), "Content-Type": "application/json; charset=utf-8"}});
}

async function gh(env, path, init = {}) {
  const r = await fetch("https://api.github.com/" + path, {
    ...init,
    headers: {
      "Authorization": "Bearer " + env.GH_TOKEN,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "smartportier-posrednik",
      ...(init.body ? {"Content-Type": "application/json"} : {}),
      ...(init.headers || {}),
    },
  });
  return r;
}

async function plik(env, path) {
  const r = await gh(env, `repos/${DANE}/contents/${path}`, {headers: {"Accept": "application/vnd.github.raw"}});
  return r.ok ? await r.text() : null;
}

function noweId() {
  const d = new Date().toISOString().slice(0, 10).replace(/-/g, "");
  const r = Array.from(crypto.getRandomValues(new Uint8Array(5)), b => b.toString(16).padStart(2, "0")).join("");
  return `${d}-${r}`;
}

async function analizyDzis(env) {
  const dzis = new Date().toISOString().slice(0, 10);
  const r = await gh(env, `repos/${DANE}/actions/workflows/analiza.yml/runs?created=>=${dzis}&per_page=100`);
  return r.ok ? (await r.json()).total_count : 0;
}

// Gotowa analiza tego samego obiektu, konkurencji, okresu i trybu z danymi młodszymi niż `godzin`
// (analizy/indeks.json w repozytorium danych, zapisywany po każdej analizie).
async function gotowa(env, q, godzin) {
  if (!(godzin > 0)) return null;
  let ix;
  try { ix = JSON.parse(await plik(env, "analizy/indeks.json") || "[]"); } catch (e) { return null; }
  const konk = [...q.konk].sort().join(" ");
  const granica = Date.now() - godzin * 3600e3;
  return ix.find(a => a.obiekt === q.obiekt && a.od === q.od && a.do === q.doo
    && (a.tryb === "sam") === q.sam && (q.sam || (a.konkurenci || []).join(" ") === konk)
    && Date.parse(a.czas) >= granica) || null;
}

async function start(env, req) {
  const b = await req.json().catch(() => ({}));
  const obiekt = String(b.obiekt || "");
  const konk = (Array.isArray(b.konkurenci) ? b.konkurenci : []).map(String).filter(k => KEY_RE.test(k)).slice(0, 12);
  const od = DATE_RE.test(b.od || "") ? b.od : "2027-06-01";
  const doo = DATE_RE.test(b.do || "") ? b.do : "2027-09-30";
  const sam = b.tryb === "sam";       // tylko własny obiekt: bez konkurencji i bez silnika cen
  if (!KEY_RE.test(obiekt)) return json(env, req, {blad: "Wybierz obiekt z listy podpowiedzi."}, 400);
  if (!sam && konk.length < 3) return json(env, req, {blad: "Wybierz co najmniej 3 obiekty konkurencji."}, 400);
  const godzin = parseFloat(env.SWIEZE_GODZIN || "24");
  if (!b.nowe) {          // świeży gotowy wynik tej samej analizy: pokazujemy od razu, bez skanu i bez limitu
    const hit = await gotowa(env, {obiekt, konk, od, doo, sam}, godzin);
    if (hit) return json(env, req, {id: hit.id, gotowe: true, czas: hit.czas, obiektow: sam ? 1 : konk.length + 1});
  }
  const limit = parseInt(env.LIMIT_DZIENNY || "10", 10);
  if (await analizyDzis(env) >= limit)
    return json(env, req, {blad: "Na dziś wykorzystano limit analiz. Spróbuj jutro."}, 429);
  const id = noweId();
  const r = await gh(env, `repos/${DANE}/actions/workflows/analiza.yml/dispatches`, {
    method: "POST",
    body: JSON.stringify({ref: "main", inputs: {
                            ...(sam ? {id, obiekt, konkurenci: "", od, do: doo, tryb: "sam"}
                                    : {id, obiekt, konkurenci: konk.join(" "), od, do: doo}),
                            swieze: b.nowe ? "0" : String(godzin)},
                          return_run_details: true}),
  });
  if (!r.ok && r.status !== 204) return json(env, req, {blad: "Nie udało się uruchomić analizy.", kod: r.status}, 502);
  let run = null;
  try { run = (await r.json()).workflow_run_id || null; } catch (e) { /* starsze API: 204 bez treści */ }
  return json(env, req, {id, run, obiektow: sam ? 1 : konk.length + 1});
}


async function status(env, req, id, runId) {
  if (!/^[A-Za-z0-9-]{6,40}$/.test(id)) return json(env, req, {blad: "Złe id"}, 400);
  const pods = await plik(env, `analizy/${id}/podsumowanie.json`);
  if (pods) return json(env, req, {stan: "gotowe", podsumowanie: JSON.parse(pods)});
  if (!runId) {   // starsze API nie zwraca numeru uruchomienia: szukamy po nazwie „Analiza <id>” (run-name)
    const l = await gh(env, `repos/${DANE}/actions/workflows/analiza.yml/runs?per_page=20`);
    const hit = l.ok ? ((await l.json()).workflow_runs || []).find(x => x.display_title === `Analiza ${id}`) : null;
    if (!hit) return json(env, req, {stan: "w_toku", etap: "kolejka"});
    runId = hit.id;
  }
  const r = await gh(env, `repos/${DANE}/actions/runs/${runId}/jobs?per_page=50`);
  if (!r.ok) return json(env, req, {stan: "w_toku"});
  const jobs = (await r.json()).jobs || [];
  const skan = jobs.filter(j => j.name.startsWith("skan"));
  const done = skan.filter(j => j.status === "completed").length;
  const failed = jobs.some(j => j.name === "obiekty" && j.conclusion === "failure")
    || jobs.some(j => j.name === "raport" && j.conclusion === "failure");
  const run = await (await gh(env, `repos/${DANE}/actions/runs/${runId}`)).json();
  if (failed || (run.status === "completed" && run.conclusion !== "success"))
    return json(env, req, {stan: "blad", blad: "Analiza nie powiodła się. Spróbuj ponownie albo napisz do nas."});
  const etap = !skan.length ? "obiekty" : done < skan.length ? "skan" : "raport";
  return json(env, req, {stan: "w_toku", etap, zeskanowano: done, obiektow: skan.length});
}

async function raport(env, req, id) {
  if (!/^[A-Za-z0-9-]{6,40}$/.test(id)) return new Response("Złe id", {status: 400});
  const html = await plik(env, `analizy/${id}/raport.html`);
  if (!html) return new Response("Raport jeszcze nie jest gotowy.", {status: 404, headers: cors(env, req)});
  return new Response(html, {headers: {...cors(env, req), "Content-Type": "text/html; charset=utf-8"}});
}

async function monitoring(env, req, id) {
  if (!/^[A-Za-z0-9-]{6,40}$/.test(id)) return json(env, req, {blad: "Złe id"}, 400);
  const b = await req.json().catch(() => ({}));
  if (b.usun) {     // wyłączenie: usuwa obiekty dodane z tej analizy (obiekty z innych analiz zostają)
    const r = await gh(env, `repos/${KOD_REPO}/actions/workflows/monitoring.yml/dispatches`, {
      method: "POST", body: JSON.stringify({ref: "main", inputs: {usun_grupe: "analiza-" + id}})});
    if (!r.ok && r.status !== 204) return json(env, req, {blad: "Nie udało się wyłączyć monitoringu.", kod: r.status}, 502);
    return json(env, req, {ok: true, usuniete: true});
  }
  const ob = await plik(env, `analizy/${id}/obiekty.json`);
  if (!ob) return json(env, req, {blad: "Nie ma takiej analizy."}, 404);
  const o = JSON.parse(ob);
  const all = [o.wlasny, ...o.konkurenci];
  const r = await gh(env, `repos/${KOD_REPO}/actions/workflows/monitoring.yml/dispatches`, {
    method: "POST",
    body: JSON.stringify({ref: "main", inputs: {
      klucze: all.map(x => x.key).join(" "),
      nazwy: all.map(x => `${x.key}=${String(x.name).replace(/[;=\n]/g, " ")}`).join("; "),
      grupa: "analiza-" + id}}),
  });
  if (!r.ok && r.status !== 204) return json(env, req, {blad: "Nie udało się dodać do monitoringu.", kod: r.status}, 502);
  return json(env, req, {ok: true, obiektow: all.length});
}

async function monitoringLista(env, req) {
  const r = await gh(env, `repos/${KOD_REPO}/contents/config.yml`, {headers: {"Accept": "application/vnd.github.raw"}});
  if (!r.ok) return json(env, req, {blad: "Nie udało się odczytać listy obiektów."}, 502);
  const txt = await r.text();
  const lim = txt.match(/^max_properties:\s*(\d+)/m);
  const blok = (txt.split(/^properties:\s*$/m)[1] || "").split(/^\S/m)[0];
  const pole = (s, k) => { const m = s.match(new RegExp(`\\b${k}:\\s*("(?:[^"\\\\]|\\\\.)*"|[^,}]+)`)); if (!m) return null;
    const v = m[1].trim(); return v.startsWith('"') ? JSON.parse(v) : v; };
  const obiekty = [];
  for (const l of blok.split("\n")) {
    const m = l.match(/^\s+- \{(.*)\}/); if (!m) continue;
    const klucz = pole(m[1], "key"); if (!klucz) continue;
    obiekty.push({nazwa: pole(m[1], "name"), klucz, rola: pole(m[1], "role"), grupa: pole(m[1], "grupa"),
                  aktywny: pole(m[1], "aktywny") !== "false"});
  }
  return json(env, req, {limit: lim ? +lim[1] : 25, obiekty});
}

async function monitoringZmiana(env, req) {
  const b = await req.json().catch(() => ({}));
  const lista = x => (Array.isArray(x) ? x : []).map(String).filter(k => KEY_RE.test(k)).slice(0, 30);
  const dodaj = (Array.isArray(b.dodaj) ? b.dodaj : []).filter(x => x && KEY_RE.test(String(x.klucz))).slice(0, 10);
  const inputs = {wlacz: lista(b.wlacz).join(" "), wylacz: lista(b.wylacz).join(" "),
                  klucze: dodaj.map(x => x.klucz).join(" "),
                  nazwy: dodaj.map(x => `${x.klucz}=${String(x.nazwa || "").replace(/[;=\n]/g, " ").slice(0, 80)}`).join("; "),
                  grupa: dodaj.length ? "strona-monitoring" : ""};
  if (!inputs.wlacz && !inputs.wylacz && !inputs.klucze) return json(env, req, {blad: "Brak zmian."}, 400);
  const r = await gh(env, `repos/${KOD_REPO}/actions/workflows/monitoring.yml/dispatches`, {
    method: "POST", body: JSON.stringify({ref: "main", inputs})});
  if (!r.ok && r.status !== 204) return json(env, req, {blad: "Nie udało się zapisać zmian.", kod: r.status}, 502);
  return json(env, req, {ok: true});
}

async function proba(env, req) {
  const b = await req.json().catch(() => ({}));
  const keys = [String(b.obiekt || ""), ...(Array.isArray(b.kandydaci) ? b.kandydaci : []).map(String)]
    .filter(k => KEY_RE.test(k)).filter((k, i, a) => a.indexOf(k) === i).slice(0, 25);
  const od = DATE_RE.test(b.od || "") ? b.od : null, doo = DATE_RE.test(b.do || "") ? b.do : null;
  if (keys.length < 2 || !od || !doo) return json(env, req, {blad: "Brak obiektów albo dat do sprawdzenia."}, 400);
  const dzis = new Date().toISOString().slice(0, 10);
  const l = await gh(env, `repos/${DANE}/actions/workflows/proba.yml/runs?created=>=${dzis}&per_page=1`);
  if (l.ok && (await l.json()).total_count >= parseInt(env.LIMIT_PROB || "40", 10))
    return json(env, req, {blad: "Na dziś wykorzystano limit sprawdzeń. Spróbuj jutro."}, 429);
  const id = noweId();
  const r = await gh(env, `repos/${DANE}/actions/workflows/proba.yml/dispatches`, {
    method: "POST", body: JSON.stringify({ref: "main", inputs: {id, klucze: keys.join(" "), od, do: doo}})});
  if (!r.ok && r.status !== 204) return json(env, req, {blad: "Nie udało się uruchomić sprawdzenia.", kod: r.status}, 502);
  return json(env, req, {id});
}

async function probaWynik(env, req, id) {
  if (!/^[A-Za-z0-9-]{6,40}$/.test(id)) return json(env, req, {blad: "Złe id"}, 400);
  const t = await plik(env, `proby/${id}.json`);
  return t ? json(env, req, {stan: "gotowe", wynik: JSON.parse(t)}) : json(env, req, {stan: "w_toku"});
}

// Test DataCrawler (RapidAPI booking-com15): GET /dc/<ścieżka>?<parametry> → api/v1/hotels/<ścieżka>.
// Tylko odczyt i tylko z kodem dostępu; klucz w sekrecie RAPIDAPI_KEY (nie trafia do przeglądarki).
async function dataCrawler(env, req, sciezka, query) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak sekretu RAPIDAPI_KEY w Cloudflare."}, 501);
  if (!/^[A-Za-z]{3,40}$/.test(sciezka)) return json(env, req, {blad: "Zła ścieżka"}, 400);
  const host = env.RAPIDAPI_HOST || "booking-com15.p.rapidapi.com";
  const t0 = Date.now();
  const r = await fetch(`https://${host}/api/v1/hotels/${sciezka}?${query}`,
    {headers: {"x-rapidapi-key": env.RAPIDAPI_KEY, "x-rapidapi-host": host}});
  const body = await r.text();
  let dane; try { dane = JSON.parse(body); } catch (e) { dane = body.slice(0, 2000); }
  return json(env, req, {status: r.status, ms: Date.now() - t0, limit: r.headers.get("x-ratelimit-requests-remaining"), dane},
              r.ok ? 200 : 502);
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, {headers: cors(env, req)});
    const url = new URL(req.url);
    const p = url.pathname.replace(/\/+$/, "").split("/").filter(Boolean);
    if (p[0] === "raport" && p[1]) return raport(env, req, p[1]);   // link otwierany w nowej karcie
    if (env.KOD) {
      const czysty = v => String(v || "").replace(/[\s"']/g, "");   // spacje, nowe linie i cudzysłowy nie mają znaczenia
      const podany = czysty(req.headers.get("X-Kod"));
      if (podany !== czysty(env.KOD))
        return json(env, req, {blad: podany ? "Nieprawidłowy kod dostępu. Sprawdź go i spróbuj jeszcze raz." : "Podaj kod dostępu.",
                               kod_wymagany: true}, 401);
    }
    try {
      if (req.method === "POST" && p[0] === "analiza") return await start(env, req);
      if (req.method === "GET" && p[0] === "status" && p[1]) return await status(env, req, p[1], url.searchParams.get("run"));
      if (req.method === "POST" && p[0] === "monitoring" && p[1]) return await monitoring(env, req, p[1]);
      if (req.method === "GET" && p[0] === "monitoring" && !p[1]) return await monitoringLista(env, req);
      if (req.method === "POST" && p[0] === "monitoring" && !p[1]) return await monitoringZmiana(env, req);
      if (req.method === "GET" && p[0] === "kod") return json(env, req, {ok: true});
      if (req.method === "GET" && p[0] === "dc" && p[1]) return await dataCrawler(env, req, p[1], url.searchParams.toString());
      if (req.method === "POST" && p[0] === "proba" && !p[1]) return await proba(env, req);
      if (req.method === "GET" && p[0] === "proba" && p[1]) return await probaWynik(env, req, p[1]);
    } catch (e) {
      return json(env, req, {blad: "Błąd pośrednika: " + e.message}, 500);
    }
    return json(env, req, {blad: "Nieznany adres"}, 404);
  },
};
