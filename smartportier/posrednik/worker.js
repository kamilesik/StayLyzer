// SmartPortier: pośrednik strony „Analiza obiektu” (Cloudflare Worker, bezpłatny plan wystarcza).
//
// Strona jest statyczna, a analiza działa w GitHub Actions w prywatnym repozytorium. Pośrednik trzyma token
// GitHub (sekret GH_TOKEN) i robi tylko te rzeczy:
//   GET  /szukaj?q=nazwa     podpowiedzi obiektów z Booking.com (DataCrawler)
//   POST /szybko             {id, od, do, miasto?, miasto_id?} → kalendarz obiektu + rynek miejscowości (kilka sekund)
//   POST /szybko/pobyty      {id, przyjazd, noce[]} → cena za noc i wolne pokoje dla konkretnych pobytów (rabaty)
//   GET  /dc/<ścieżka>       test DataCrawler (RapidAPI, sekret RAPIDAPI_KEY), np. /dc/searchDestination?query=…
//   POST /analiza            {obiekt, konkurenci[], od, do, tryb?, nowe?}  → uruchamia workflow „Analiza na żądanie”,
//                            zwraca id; jeśli ta sama analiza ma dane młodsze niż SWIEZE_GODZIN (24), zwraca ją od
//                            razu ({gotowe: true, czas}); nowe: true = zawsze sprawdź na nowo
//                            (tryb "sam" = tylko własny obiekt, bez konkurencji)
//   GET  /panel/<id>/przeliczanie  postęp przeliczania zestawu i kalendarzy klienta
//   GET  /status/<id>        postęp (ile obiektów zeskanowano) albo gotowe podsumowanie
//   GET  /raport/<id>        pełny raport HTML
//   POST /monitoring/<id>    dopisuje obiekty analizy do codziennego zbierania cen ({usun: true} = wyłącza)
//   GET  /monitoring         lista monitorowanych obiektów (config.yml) dla strony Monitoring
//   POST /monitoring         {wlacz[], wylacz[], dodaj[{klucz, nazwa}]} → zmiana listy (workflow monitoring.yml)
//   POST /proba              {obiekt, kandydaci[], od, do} → szybka próba: kto już sprzedaje ten termin i za ile
//   GET  /proba/<id>         wynik próby albo {stan: "w_toku"}
//   GET  /zbieracz/<ścieżka> dostęp do DataCrawlera dla codziennego zbieracza w GitHub Actions (bez kodu dostępu:
//                            token OIDC GitHuba z repozytorium smartportier-dane, nagłówek Authorization: Bearer …)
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

// ---- Konsola administratora: monitoring Booking.com (dane prywatne w smartportier-dane) ----
async function konsolaMonitoring(env, req) {
  const [txt, r] = await Promise.all([
    plik(env, "monitoring/panel.json"),
    gh(env, `repos/${DANE}/actions/workflows/monitoring-booking.yml/runs?per_page=5`)]);
  if (!txt) return json(env, req, {blad: "Brak danych monitoringu. Pierwszy odczyt jeszcze się nie zapisał."}, 404);
  const przebiegi = r.ok ? (await r.json()).workflow_runs.map(w => ({
    kiedy: w.created_at, status: w.status, wynik: w.conclusion, tryb: (w.display_title || "").slice(0, 80)})) : [];
  return json(env, req, {...JSON.parse(txt), przebiegi});
}

// Panel klienta: na razie z kodem administratora; logowanie klientów (Cloudflare Access) dojdzie przed udostępnieniem.
async function sha256(t) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return Array.from(new Uint8Array(h), b => b.toString(16).padStart(2, "0")).join("");
}

async function kodKlienta(env, klient, podany) {
  const kod = String(podany || "").replace(/[\s"']/g, "");
  if (!kod || !/^[a-z0-9_-]{2,40}$/.test(klient)) return false;
  const txt = await plik(env, `klienci/${klient}/dostep.json`);
  if (!txt) return false;
  try { return (JSON.parse(txt).kody_sha256 || []).includes(await sha256(kod)); } catch (e) { return false; }
}

// Postęp przeliczania zestawu i kalendarzy (workflow silnik-zestawy.yml, run-name „Zestawy <klient> <etap>”) dla paska w panelu.
async function przeliczanie(env, req, klient) {
  if (!/^[a-z0-9_-]{2,40}$/.test(klient)) return json(env, req, {blad: "Zły identyfikator klienta."}, 400);
  const l = await gh(env, `repos/${DANE}/actions/workflows/silnik-zestawy.yml/runs?per_page=10&event=workflow_dispatch`);
  if (!l.ok) return json(env, req, {stan: "nieznany"});
  const run = ((await l.json()).workflow_runs || []).find(r => !String(r.display_title || "").startsWith("Zestawy ") || String(r.display_title).split(" ")[1] === klient);
  if (!run) return json(env, req, {stan: "brak"});
  const out = {stan: run.status !== "completed" ? "w_toku" : run.conclusion === "success" ? "gotowe" : "blad",
               start: run.run_started_at || run.created_at, koniec: run.status === "completed" ? run.updated_at : null};
  if (out.stan === "w_toku") {
    const j = await gh(env, `repos/${DANE}/actions/runs/${run.id}/jobs?per_page=5`);
    const kroki = j.ok ? (((await j.json()).jobs || [])[0] || {}).steps || [] : [];
    const tu = kroki.find(k => k.status !== "completed");
    Object.assign(out, {krok: kroki.filter(k => k.status === "completed").length + (tu ? 1 : 0), krokow: kroki.length, nazwa_kroku: tu ? tu.name : ""});
  }
  return json(env, req, out);
}

// Pliki danych klienta, które może czytać panel (lista zamknięta: nic poza nimi nie wychodzi z danych prywatnych).
// Pliki silnika dla symulatora cen w panelu (Pyodide liczy w przeglądarce ten sam kod co produkcja).
const PLIKI_SILNIKA = {"tempo_krzywa.py": "silnik/tempo_krzywa.py", "symulator_tempa.py": "silnik/symulator_tempa.py",
  "symulator_panel.py": "silnik/symulator_panel.py", "kalendarz_gotowy.py": "silnik/kalendarz_gotowy.py",
  "tempo_podglad.py": "silnik/tempo_podglad.py", "symulator_prawdziwy.py": "silnik/symulator_prawdziwy.py"};
async function plikSilnika(env, req, nazwa) {
  const txt = await plik(env, PLIKI_SILNIKA[nazwa]);
  if (!txt) return json(env, req, {blad: "Brak pliku silnika."}, 404);
  return new Response(txt, {headers: {...cors(env, req), "Content-Type": "text/x-python; charset=utf-8", "Cache-Control": "no-store"}});
}

const PLIKI_PANELU = {"kalendarz-2027": "kalendarz-2027.json", "kalendarz-gotowy-2027": "kalendarz-gotowy-2027.json", "analiza": "analiza/krok1.json", "zestawy": "konkurencja/zestawy.json", "tempo": "konkurencja/tempo.json", "tempo-podglad": "tempo/podglad-2027.json",
  // symulator na prawdziwych danych: daty pobytów, apartament, kanał, ceny za noc (bez danych osobowych gości)
  "symulator-dane": "tempo/symulator-dane.json"};

// Zmiany zestawu konkurencji przez klienta (silnik/zestawy.py): klienci/<id>/konkurencja/zmiany.json
// {"4": {"dodaj": [booking_id], "usun": [booking_id]}, ...}. Po zapisie przeliczenie zestawów i kalendarza cen bez zapytań do Booking.com.
async function zmianyZestawow(env, req, klient, kto) {
  if (!/^[a-z0-9_-]{2,40}$/.test(klient)) return json(env, req, {blad: "Zły identyfikator klienta."}, 400);
  const sciezka = `klienci/${klient}/konkurencja/zmiany.json`;
  const r = await gh(env, `repos/${DANE}/contents/${sciezka}`);
  const stary = r.ok ? await r.json() : null;
  const tekst = stary ? decodeURIComponent(escape(atob(stary.content.replace(/\n/g, "")))) : null;
  if (req.method === "GET") return json(env, req, tekst ? JSON.parse(tekst) : {});
  const b = await req.json().catch(() => null);
  const out = {};
  for (const [typ, z] of Object.entries(b && typeof b === "object" ? b : {})) {
    if (!/^[1-9][0-9]?$/.test(typ) || !z || typeof z !== "object") continue;
    const lista = v => [...new Set((Array.isArray(v) ? v : []).map(String).filter(x => /^[0-9]{3,12}$/.test(x)))].slice(0, 60);
    const f = z.filtry && typeof z.filtry === "object" ? z.filtry : {};
    const liczba = (v, lo, hi) => { const n = Number(v); return v === null || v === "" || v === undefined || !isFinite(n) ? null : Math.min(hi, Math.max(lo, n)); };
    const ud = [...new Set((Array.isArray(f.udogodnienia) ? f.udogodnienia : []).map(x => String(x).replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, 80)).filter(Boolean))].slice(0, 30);
    out[typ] = {dodaj: lista(z.dodaj), usun: lista(z.usun), filtry: {udogodnienia: ud, ocena_min: liczba(f.ocena_min, 0, 10), km_max: liczba(f.km_max, 0, 30)}};
  }
  // ogłoszenia dodane z wyszukiwarki Booking.com: nazwa i położenie potrzebne silnikowi, zanim sam odczyta ogłoszenie
  const nowe = {};
  for (const [id, m] of Object.entries(b && b.nowe && typeof b.nowe === "object" ? b.nowe : {}).slice(0, 60)) {
    if (!/^[0-9]{3,12}$/.test(id) || !m || typeof m !== "object") continue;
    const lat = Number(m.lat), lon = Number(m.lon);
    nowe[id] = {nazwa: String(m.nazwa || "").replace(/[\u0000-\u001f<>]/g, "").slice(0, 120), lat: isFinite(lat) ? lat : null, lon: isFinite(lon) ? lon : null,
      zdjecie: /^https:\/\/[a-z0-9.-]+\.bstatic\.com\//.test(String(m.zdjecie || "")) ? String(m.zdjecie).slice(0, 400) : ""};
  }
  if (Object.keys(nowe).length) out.nowe = nowe;
  // wyróżnione przez właściciela (lista klienta i własne): liczą się w medianie, panel pokazuje je osobno
  if (b && Array.isArray(b.wyroznione)) {
    out.wyroznione = [...new Set(b.wyroznione.map(String).filter(x => /^[0-9]{3,12}$/.test(x)))].slice(0, 60);
    const nz = b.wyroznione_nazwy && typeof b.wyroznione_nazwy === "object" ? b.wyroznione_nazwy : {};
    out.wyroznione_nazwy = Object.fromEntries(out.wyroznione.filter(id => nz[id]).map(id => [id, String(nz[id]).replace(/[\u0000-\u001f<>]/g, "").slice(0, 120)]));
  }
  if (!Object.keys(out).length && Object.keys(b || {}).length) return json(env, req, {blad: "Złe dane zmian."}, 400);
  // Zapis robi workflow (token pośrednika ma prawo tylko uruchamiać workflow, nie zapisywać plików):
  // zmiany idą jako wejście w base64, workflow zapisuje zmiany.json i od razu przelicza zestaw i kalendarz.
  const tresc = JSON.stringify({...out, zmieniono: new Date().toISOString(), kto});
  if (tresc.length > 60000) return json(env, req, {blad: "Za dużo zmian naraz."}, 400);
  const d = await gh(env, `repos/${DANE}/actions/workflows/silnik-zestawy.yml/dispatches`, {
    method: "POST", body: JSON.stringify({ref: "main", inputs: {etap: "zmiany", klient, zmiany: btoa(unescape(encodeURIComponent(tresc)))}})});
  if (!(d.ok || d.status === 204)) return json(env, req, {blad: `Nie udało się zapisać (błąd serwera ${d.status})`}, 502);
  return json(env, req, {ok: true, przeliczenie: true});
}

async function panelKlienta(env, req, klient, nazwa = "panel.json") {
  if (!/^[a-z0-9_-]{2,40}$/.test(klient)) return json(env, req, {blad: "Zły identyfikator klienta."}, 400);
  const txt = await plik(env, `klienci/${klient}/${nazwa}`);
  if (!txt) return json(env, req, {blad: "Panel tego klienta jeszcze nie jest gotowy."}, 404);
  return new Response(txt, {headers: {...cors(env, req), "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"}});
}

// Ekran Start panelu: obiekty, do których podany kod daje dostęp (administrator: wszystkie), z klienci/<id>/skrot.json.
async function listaPaneli(env, req) {
  const kod = String(req.headers.get("X-Kod") || "").replace(/[\s"']/g, "");
  if (!kod) return json(env, req, {blad: "Podaj kod dostępu.", kod_wymagany: true}, 401);
  const admin = !!env.KOD && kod === String(env.KOD).replace(/[\s"']/g, "");
  const r = await gh(env, `repos/${DANE}/contents/klienci`);
  const ids = r.ok ? (await r.json()).filter(x => x.type === "dir" && /^[a-z0-9-]{2,40}$/.test(x.name)).map(x => x.name) : [];
  const obiekty = (await Promise.all(ids.map(async id => {
    if (!admin && !await kodKlienta(env, id, kod)) return null;
    const t = await plik(env, `klienci/${id}/skrot.json`);
    return t ? JSON.parse(t) : {klient: id, nazwa: id, uwagi: []};
  }))).filter(Boolean);
  if (!obiekty.length) return json(env, req, {blad: "Nieprawidłowy kod dostępu. Sprawdź go i spróbuj jeszcze raz.", kod_wymagany: true}, 401);
  return json(env, req, {admin, obiekty});
}

// Ustawienia cen klienta (zakładka „Strategia” panelu): klienci/<id>/ustawienia.json w danych prywatnych.
// Odczyt i zapis: kod klienta (tylko jego panel) albo kod administratora. Zapis sprawdza każde pole (lista dozwolonych
// kluczy i zakresy); silnik cen bierze ustawienia przy najbliższym przeliczeniu (obsluga ustawienia → plik klienta).
const SKLADNIKI_CEN = ["sezon", "dzien_tygodnia", "rynek", "podaz", "hotele", "wydarzenia", "pogoda", "zainteresowanie", "tempo",
  "wyprzedzenie", "luki", "min_pobyt"];
// „Tempo sprzedaży i obniżki” (nowa warstwa, silnik/tempo_krzywa.py w danych prywatnych): tryb działa w każdym stanie,
// liczby tylko w „Mojej zasadzie”; jednostki dla człowieka (procenty, pkt proc., dni), silnik przycina je jeszcze raz
const TEMPO_LICZBY = {sama_max_proc: [0, 20], obnizka_max_proc: [0, 30], doplata_max_proc: [0, 30], sila_obnizek_proc: [0, 150],
  sila_doplat_proc: [0, 150], tolerancja_pp: [2, 15], dni_blisko: [7, 60], potwierdzenia: [1, 4], potwierdzenia_zawrotu: [2, 6], dni_ochrony: [0, 120]};
const TEMPO_TRYBY = ["podglad", "propozycje", "auto"];
const KLUCZE_ZASAD = {sezon: ["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paz", "lis", "gru"],
  dzien_tygodnia: ["pon", "wt", "sr", "czw", "pt", "sob", "nd"]};
function sprawdzUstawienia(b) {
  const bl = [], out = {};
  const liczba = (v, a, z, gdzie) => { if (v === null || v === "" || v === undefined) return null; const x = Number(v);
    if (!Number.isFinite(x) || x < a || x > z) { bl.push(`${gdzie}: wartość spoza zakresu ${a}–${z}`); return null; } return Math.round(x * 100) / 100; };
  if (b.poziom != null) { if (["ostrozny", "zalecany", "odwazny"].includes(b.poziom)) out.poziom = b.poziom; else bl.push("poziom: nieznana wartość"); }
  out.skladniki = {};
  for (const [id, v] of Object.entries(b.skladniki || {})) {
    if (!SKLADNIKI_CEN.includes(id) || typeof v !== "object" || !v) { bl.push(`składnik ${id}: nieznany`); continue; }
    const o = {stan: ["auto", "zasada", "wylaczony"].includes(v.stan) ? v.stan : "auto"};
    if (v.poziom && ["ostrozny", "zalecany", "odwazny"].includes(v.poziom)) o.poziom = v.poziom;
    if (id === "tempo") {
      const w = v.wartosci || {}; o.wartosci = {};
      if (w.tryb != null) { if (TEMPO_TRYBY.includes(w.tryb)) o.wartosci.tryb = w.tryb; else bl.push("tempo: nieznany tryb"); }
      if (o.stan === "zasada") {
        for (const [k, x] of Object.entries(w)) {
          if (k === "tryb") continue;
          if (k === "miesiace_wyprzedajace") {
            const l = Array.isArray(x) ? x.map(Number) : [];
            if (l.some(m => !Number.isInteger(m) || m < 1 || m > 12)) bl.push("tempo: zły miesiąc");
            o.wartosci.miesiace_wyprzedajace = [...new Set(l.filter(m => Number.isInteger(m) && m >= 1 && m <= 12))].sort((a, b) => a - b);
            continue;
          }
          if (!TEMPO_LICZBY[k]) { bl.push(`tempo: klucz ${k}`); continue; }
          const y = liczba(x, TEMPO_LICZBY[k][0], TEMPO_LICZBY[k][1], `tempo.${k}`); if (y != null) o.wartosci[k] = y;
        }
        if ((o.wartosci.potwierdzenia_zawrotu ?? 3) < (o.wartosci.potwierdzenia ?? 2)) bl.push("tempo: zawrócenie wymaga co najmniej tylu odczytów co zwykła zmiana");
      }
      if (!Object.keys(o.wartosci).length) delete o.wartosci;
      out.skladniki[id] = o;
      continue;
    }
    if (o.stan === "zasada") {
      const kl = KLUCZE_ZASAD[id];
      if (!kl) { bl.push(`składnik ${id}: nie ma własnej zasady`); continue; }
      o.wartosci = {};
      for (const [k, x] of Object.entries(v.wartosci || {})) { if (!kl.includes(k)) { bl.push(`składnik ${id}: klucz ${k}`); continue; }
        const y = liczba(x, -50, 100, `${id}.${k}`); if (y != null) o.wartosci[k] = y; }
      if (!Object.keys(o.wartosci).length) { bl.push(`składnik ${id}: własna zasada bez wartości`); continue; }
    }
    out.skladniki[id] = o;
  }
  out.typy = {};
  for (const [id, v] of Object.entries(b.typy || {}).slice(0, 12)) {
    if (!/^[a-z0-9_-]{1,20}$/.test(id) || typeof v !== "object" || !v) { bl.push(`typ ${id}: zły identyfikator`); continue; }
    const t = {cena_bazowa: liczba(v.cena_bazowa, 50, 20000, `${id}.cena_bazowa`), cena_min: liczba(v.cena_min, 50, 20000, `${id}.cena_min`),
      cena_max: liczba(v.cena_max, 50, 50000, `${id}.cena_max`), min_pobyt: liczba(v.min_pobyt, 1, 30, `${id}.min_pobyt`),
      baza_zrodlo: ["cennik", "v2", "v1"].includes(v.baza_zrodlo) ? v.baza_zrodlo : "cennik"};
    if (t.cena_min && t.cena_max && t.cena_min > t.cena_max) bl.push(`${id}: cena minimalna wyższa niż maksymalna`);
    out.typy[id] = t;
  }
  const oc = b.ostatnia_chwila || {};
  out.ostatnia_chwila = {stan: ["auto", "zasada", "wylaczony"].includes(oc.stan) ? oc.stan : "wylaczony",
    dni: liczba(oc.dni, 1, 30, "ostatnia_chwila.dni"), rabat: liczba(oc.rabat, 0, 50, "ostatnia_chwila.rabat")};
  if (b.konkurencja != null) {
    const k = b.konkurencja, ID = /^\d{3,12}$/;
    const ids = (v, n, gdzie) => { const l = (Array.isArray(v) ? v : []).map(String);
      if (l.some(x => !ID.test(x))) bl.push(`${gdzie}: zły identyfikator obiektu`);
      if (l.length > n) bl.push(`${gdzie}: najwyżej ${n} obiektów`); return [...new Set(l.filter(x => ID.test(x)))].slice(0, n); };
    out.konkurencja = {przypnij: ids(k.przypnij, 10, "konkurencja.przypnij"), wyklucz: ids(k.wyklucz, 40, "konkurencja.wyklucz"), nazwy: {}};
    for (const [i, n] of Object.entries(k.nazwy || {}))
      if (out.konkurencja.przypnij.includes(i)) out.konkurencja.nazwy[i] = String(n || "").replace(/[\n\r<>]/g, " ").slice(0, 100);
    if (out.konkurencja.przypnij.some(x => out.konkurencja.wyklucz.includes(x))) bl.push("konkurencja: ten sam obiekt dodany i wykluczony");
    // top 5 (gwiazdka): osobne linie na wykresach panelu i tryb „top 5” ceny rynkowej; nie zmienia zestawu konkurencji.
    // „top3” to zapis sprzed zmiany na top 5 (8.12.2026), przyjmujemy go jako top5.
    const t5 = k.top5 ?? k.top3;
    if (t5 != null) out.konkurencja.top5 = ids(t5, 5, "konkurencja.top5").filter(x => !out.konkurencja.wyklucz.includes(x));
  }
  // cena rynkowa: z kim porównujemy (obsluga/cena_rynkowa.py w danych prywatnych)
  if (b.zestaw_konkurencji != null) { if (["auto", "top5", "top3", "konkurencja", "rynek"].includes(b.zestaw_konkurencji)) out.zestaw_konkurencji = b.zestaw_konkurencji === "top3" ? "top5" : b.zestaw_konkurencji;
    else bl.push("zestaw_konkurencji: nieznana wartość"); }
  const dp = b.dlugi_pobyt || {};
  out.dlugi_pobyt = {7: liczba(dp[7], 0, 50, "dlugi_pobyt.7"), 14: liczba(dp[14], 0, 50, "dlugi_pobyt.14"), 28: liczba(dp[28], 0, 60, "dlugi_pobyt.28")};
  return {ustawienia: out, bledy: bl};
}

async function ustawieniaKlienta(env, req, klient, kto) {
  if (!/^[a-z0-9_-]{2,40}$/.test(klient)) return json(env, req, {blad: "Zły identyfikator klienta."}, 400);
  const sciezka = `klienci/${klient}/ustawienia.json`;
  const r = await gh(env, `repos/${DANE}/contents/${sciezka}`);
  const stary = r.ok ? await r.json() : null;
  const tekst = stary ? decodeURIComponent(escape(atob(stary.content.replace(/\n/g, "")))) : null;
  if (req.method === "GET") return json(env, req, tekst ? JSON.parse(tekst) : {});
  const b = await req.json().catch(() => null);
  if (!b || typeof b !== "object" || JSON.stringify(b).length > 20000) return json(env, req, {blad: "Złe dane ustawień."}, 400);
  const {ustawienia: nowe, bledy} = sprawdzUstawienia(b);
  if (bledy.length) return json(env, req, {blad: "Nie zapisano: " + bledy.slice(0, 5).join("; ")}, 400);
  // zakładka Konkurencja wysyła tylko {konkurencja}, Strategia wszystko poza konkurencją: drugiej części nie ruszamy
  const stare = tekst ? JSON.parse(tekst) : {};
  const tylkoKonk = Object.keys(b).length === 1 && b.konkurencja != null;
  const ustawienia = tylkoKonk ? {...stare, konkurencja: nowe.konkurencja}
    : {...nowe, ...(b.konkurencja == null && stare.konkurencja ? {konkurencja: stare.konkurencja} : {})};
  // każda zmiana konkurencji (też top 5) przelicza cenę bazową i cenę rynkową z ostatniego skanu (bez zapytań do Booking.com)
  const zmianaKonk = JSON.stringify(stare.konkurencja || null) !== JSON.stringify(ustawienia.konkurencja || null);
  ustawienia.zmieniono = new Date().toISOString(); ustawienia.kto = kto;
  const tresc = JSON.stringify(ustawienia, null, 1) + "\n";
  const w = await gh(env, `repos/${DANE}/contents/${sciezka}`, {method: "PUT", body: JSON.stringify({
    message: `Ustawienia cen ${klient} (panel, ${kto})`, content: btoa(unescape(encodeURIComponent(tresc))), ...(stary ? {sha: stary.sha} : {})})});
  if (!w.ok) return json(env, req, {blad: `Nie udało się zapisać (GitHub ${w.status}). Spróbuj za chwilę.`}, 502);
  // nowy wybór konkurencji: przelicz cenę bazową z konkurencji, dopisz nowe obiekty do monitoringu, odśwież panel (~2 min)
  let przeliczenie = false;
  if (zmianaKonk) {
    const d = await gh(env, `repos/${DANE}/actions/workflows/monitoring-booking.yml/dispatches`, {
      method: "POST", body: JSON.stringify({ref: "main", inputs: {tryb: "cena-bazowa"}})});
    przeliczenie = d.ok || d.status === 204;
  }
  return json(env, req, {ok: true, ustawienia, przeliczenie});
}

async function konsolaZmiana(env, req) {
  const b = await req.json().catch(() => ({}));
  const czysc = (x, n) => String(x || "").replace(/[\n\r]/g, " ").trim().slice(0, n);
  let inputs;
  if (b.tryb === "przelacz") {
    const id = String(b.booking_id || "");
    if (!/^\d{3,10}(,\d{3,10})*$/.test(id)) return json(env, req, {blad: "Zły identyfikator obiektu."}, 400);
    inputs = {tryb: "przelacz", booking_id: id, aktywny: b.aktywny ? "true" : "false"};
  } else if (b.tryb === "czestotliwosc") {
    const id = String(b.booking_id || "");
    if (!/^\d{3,10}(,\d{3,10})*$/.test(id)) return json(env, req, {blad: "Zły identyfikator obiektu."}, 400);
    if (!["czesto", "srednio", "rzadko"].includes(b.czestotliwosc)) return json(env, req, {blad: "Zła częstotliwość."}, 400);
    inputs = {tryb: "czestotliwosc", booking_id: id, czestotliwosc: b.czestotliwosc};
  } else if (b.tryb === "dodaj") {
    const miejscowosc = czysc(b.miejscowosc, 40).toLowerCase();
    if (!/^[a-z0-9_-]{2,40}$/.test(miejscowosc)) return json(env, req, {blad: "Zły identyfikator miejscowości."}, 400);
    const nazwy = czysc(b.nazwy, 3000);
    if (!nazwy) return json(env, req, {blad: "Podaj nazwy obiektów."}, 400);
    const rola = ["konkurent", "wlasny", "odniesienie"].includes(b.rola) ? b.rola : "konkurent";
    inputs = {tryb: "dodaj", miejscowosc, nazwy, rola, nazwa_miejscowosci: czysc(b.nazwa_miejscowosci, 60)};
  } else if (b.tryb === "panel") {
    inputs = {tryb: "panel"};
  } else return json(env, req, {blad: "Nieznana operacja."}, 400);
  const r = await gh(env, `repos/${DANE}/actions/workflows/monitoring-booking.yml/dispatches`, {
    method: "POST", body: JSON.stringify({ref: "main", inputs})});
  if (!r.ok && r.status !== 204) return json(env, req, {blad: "Nie udało się zlecić zmiany.", kod: r.status}, 502);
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

// ===== DataCrawler (RapidAPI booking-com15): szybka analiza jednego obiektu, bez GitHub Actions =====
const DC_HOST = env => env.RAPIDAPI_HOST || "booking-com15.p.rapidapi.com";

// Uwaga: żadnego wspólnego stanu między zapytaniami (kolejki, liczniki). Cloudflare nie pozwala jednemu zapytaniu
// czekać na obietnicę z innego, a przerwane zapytanie zostawiało licznik zajęty: wszystkie kolejne POST-y wisiały
// (7.12.2026, błąd 1101 bez nagłówków CORS = „Failed to fetch” w przeglądarce). Liczbę zapytań naraz ograniczamy
// w obrębie jednego zapytania (poKolei), a przy 429 ponawiamy.
async function poKolei(lista, n, fn) { const wyn = new Array(lista.length); let i = 0;
  await Promise.all(Array.from({length: Math.min(n, lista.length)}, async () => { while (i < lista.length) { const k = i++; wyn[k] = await fn(lista[k], k); } }));
  return wyn; }

// Zapytanie do DataCrawlera z pamięcią podręczną Cloudflare (te same parametry = ta sama odpowiedź przez `ttl` sekund).
async function dcGet(env, sciezka, params, ttl = 0) {
  const q = new URLSearchParams(params).toString();
  const url = `https://${DC_HOST(env)}/api/v1/hotels/${sciezka}?${q}`;
  const klucz = new Request(`https://cache.smartportier/dc/${sciezka}?${q}`);
  const cache = caches.default;
  if (ttl) { const hit = await cache.match(klucz); if (hit) return await hit.json(); }
  // limit zapytań na sekundę w RapidAPI: przy 429 ponawiamy po chwili (do 4 razy)
  let r;
  for (let proba = 0; ; proba++) {
    r = await fetch(url, {headers: {"x-rapidapi-key": env.RAPIDAPI_KEY, "x-rapidapi-host": DC_HOST(env)}});
    if (r.status !== 429 || proba >= 4) break;
    await new Promise(ok => setTimeout(ok, 700 * (proba + 1) + Math.random() * 400));
  }
  if (!r.ok) throw new Error(`DataCrawler ${sciezka}: ${r.status}`);
  const j = await r.json();
  if (j.status === false) throw new Error(`DataCrawler ${sciezka}: ${j.message || "błąd"}`);
  if (ttl) await cache.put(klucz, new Response(JSON.stringify(j), {headers: {"Cache-Control": `max-age=${ttl}`}}));
  return j;
}

// GET /szukaj?q=nazwa → obiekty z Booking.com (podpowiedzi przy wpisywaniu).
// Jeden obiekt bywa wystawiony w kilku ogłoszeniach (np. z powodów księgowych): ta sama nazwa i to samo miejsce.
// Takie ogłoszenia łączymy w jedną podpowiedź, a id to lista "id1,id2" (wolne apartamenty liczymy razem).
const normNazwa = t => String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/\b(ii|iii|iv|2|3|4)\b/g, "").replace(/[^a-z0-9]+/g, " ").trim();
const odlKm = (a, b) => { const r = Math.PI / 180, x = (b.lon - a.lon) * r * Math.cos((a.lat + b.lat) * r / 2), y = (b.lat - a.lat) * r;
  return 6371 * Math.hypot(x, y); };
function polaczOgloszenia(lista) {
  const wyn = [];
  for (const o of lista) {
    const ten = wyn.find(w => normNazwa(w.nazwa) === normNazwa(o.nazwa) && w.lat != null && o.lat != null && odlKm(w, o) < 0.3);
    if (ten) { ten.id += "," + o.id; ten.ogloszenia += 1; } else wyn.push({...o, ogloszenia: 1});
  }
  return wyn;
}
async function szukaj(env, req, q) {
  q = String(q || "").trim().slice(0, 80);
  if (q.length < 3) return json(env, req, {obiekty: []});
  const j = await dcGet(env, "searchDestination", {query: q}, 7 * 86400);
  const obiekty = polaczOgloszenia((j.data || []).filter(x => x.dest_type === "hotel").slice(0, 10).map(x => ({
    id: String(x.dest_id), nazwa: x.name, miejsce: [x.city_name, x.region].filter(Boolean).join(", "),
    miasto: x.city_name, miasto_id: String(x.city_ufi || ""), lat: x.latitude, lon: x.longitude, zdjecie: x.image_url}))).slice(0, 8);
  // wpisana sama miejscowość: Booking.com zwraca wtedy miasto zamiast obiektów, więc podpowiadamy, co dopisać
  const miasta = (j.data || []).filter(x => x.dest_type === "city").slice(0, 3).map(x => ({nazwa: x.name, obiektow: x.nr_hotels || x.hotels || null}));
  return json(env, req, {obiekty, miasta});
}

const kwota = x => x && x.value != null ? +x.value : null;

// "123" albo "123,456" (kilka ogłoszeń jednego obiektu) → lista id, najwyżej 4
const ID_RE = /^\d{3,12}(,\d{3,12}){0,3}$/;
const listaId = v => String(v || "").replace(/\s/g, "");

const dodajDni = (iso, n) => { const d = new Date(iso + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const dniMiedzy = (a, b) => Math.round((Date.parse(b + "T12:00:00Z") - Date.parse(a + "T12:00:00Z")) / 864e5);

// Kalendarz jednego ogłoszenia w oknie {dzień: [cena, min. pobyt]}. API ucina dni, gdy rośnie minimalny pobyt
// (8.12.2026: mikroKlimat w oknie 1–31.05 bez 25–31.05, a zapytanie od 25.05 miało ceny i 8 wolnych apartamentów).
// Dlatego przerwę do końca okna albo przerwę, po której min. pobyt jest dłuższy, dopytujemy osobnym zapytaniem od jej
// początku (najwyżej 3 razy). Zwykła sprzedaż (ten sam min. pobyt po obu stronach) nie kosztuje dodatkowych zapytań.
// Tak samo robi zbieracz monitoringu (monitoring/zbieracz.py kalendarz_okna w smartportier-dane).
function kalendarzZOdpowiedzi(j, a, z) {
  const k = {}, mp = {};
  for (const o of (j.data && j.data.lengthsOfStay) || []) for (const [d, v] of Object.entries(o)) if (v) mp[d] = v;
  for (const o of (j.data && j.data.avDates) || []) for (const [d, v] of Object.entries(o)) if (d >= a && d <= z && v > 0) k[d] = [Math.round(v), mp[d] || null];
  return k;
}
export function podejrzanePrzerwy(k, a, z) {
  const wynik = []; let pop = null;
  for (let d = a; d <= z; ) {
    if (k[d]) { pop = k[d]; d = dodajDni(d, 1); continue; }
    const start = d;
    while (d <= z && !k[d]) d = dodajDni(d, 1);
    if (pop) { const po = d <= z ? k[d] : null; if (!po || (po[1] || 0) > (pop[1] || 0)) wynik.push(start); }
  }
  return wynik;
}
async function kalendarzOkna(env, h, a, z) {
  const pobierz = od => dcGet(env, "getAvailability", {hotel_id: h, min_date: od, max_date: z, currency_code: "PLN"}, 6 * 3600);
  const k = kalendarzZOdpowiedzi(await pobierz(a), a, z), sprawdzone = new Set();
  for (let i = 0; i < 3; i++) {
    const start = podejrzanePrzerwy(k, a, z).find(s => !sprawdzone.has(s));
    if (!start) break;
    sprawdzone.add(start);
    for (const [d, v] of Object.entries(kalendarzZOdpowiedzi(await pobierz(start), start, z))) if (!k[d]) k[d] = v;
  }
  return k;
}

// POST /szybko {id, od, do, miasto?, miasto_id?} → kalendarz obiektu (cena za noc przy minimalnym pobycie, minimalny
// pobyt, wolne dni) + rynek miejscowości w typowym terminie (ile obiektów wolnych, rozkład cen). Kilka sekund.
async function szybko(env, req) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak klucza RapidAPI w pośredniku."}, 501);
  const b = await req.json().catch(() => ({}));
  const id = listaId(b.id), ids = id.split(",");
  const od = DATE_RE.test(b.od || "") ? b.od : null, doo = DATE_RE.test(b.do || "") ? b.do : null;
  if (!ID_RE.test(id) || !od || !doo || doo < od) return json(env, req, {blad: "Wybierz obiekt z listy i poprawny okres."}, 400);
  if (dniMiedzy(od, doo) > 366) return json(env, req, {blad: "Najdłuższy okres to rok."}, 400);
  const t0 = Date.now();
  // kalendarz: po miesiącu na zapytanie (dłuższe zakresy API ucina), równolegle, pamięć 6 godzin
  // Kawałki = pełne miesiące kalendarzowe (od 1. do ostatniego dnia), potem obcinamy do okresu. Dłuższe zakresy API
  // potrafi zwrócić niepełne (7.12.2026: mikroKlimat II maj–wrzesień w jednym zapytaniu bez lipca), a okna zaczynające
  // się w środku miesiąca dawały inne wyniki niż pełny miesiąc. Pełne miesiące są też wspólne w pamięci podręcznej dla
  // wszystkich narzędzi.
  const kawalki = [];
  for (let m = od.slice(0, 7) + "-01"; m <= doo; ) { const nast = dodajDni(m.slice(0, 7) + "-28", 4).slice(0, 7) + "-01"; kawalki.push([m < od ? od : m, dodajDni(nast, -1)]); m = nast; }
  // przy kilku ogłoszeniach jednego obiektu: dzień ma ofertę, jeśli ma ją którekolwiek ogłoszenie; cena = najtańsze z nich
  const zadania = ids.flatMap(h => kawalki.map(([a, z]) => [h, a, z]));
  const odp = await poKolei(zadania, 4, async ([h, a, z]) => ({h, k: await kalendarzOkna(env, h, a, z)}));
  const ceny = {}, minp = {};   // [dzień][ogłoszenie]
  for (const {h, k} of odp) {
    for (const [d, [v, m]] of Object.entries(k)) if (d >= od && d <= doo) { (ceny[d] = ceny[d] || {})[h] = v; if (m) (minp[d] = minp[d] || {})[h] = m; }
  }
  const dni = [];
  for (let d = od; d <= doo; d = dodajDni(d, 1)) {
    const c = Object.entries(ceny[d] || {}).filter(([, v]) => v > 0).sort((p, q) => p[1] - q[1]);
    const dz = {d, cena: c.length ? c[0][1] : null, min: c.length ? (minp[d] || {})[c[0][0]] || null : null};
    if (ids.length > 1) dz.ogloszen = c.length;
    dni.push(dz);
  }
  // Kalendarz API to cena bazowa z cennika właściciela (przed promocjami, bez VAT i opłaty klimatycznej; sprawdzone
  // 7.12.2026: 898 zł = cena z cennika w rozbiciu getRoomList). Kamil: pokazujemy ją z VAT, bo VAT płaci gość.
  // Stawkę VAT bierzemy z wyceny pierwszego terminu z ofertą (pozycja „VAT” / cena po promocjach). Cena bez VAT: cena_cennik.
  // narzut = wszystkie podatki i opłaty (VAT + opłata klimatyczna), tyle dolicza Booking.com w swoim kalendarzu.
  const pierwszy = dni.find(x => x.cena && x.min);
  let narzut = null, vat = null;
  if (pierwszy) {
    try {
      const listy = await Promise.all(ids.map(h => dcGet(env, "getRoomList", {hotel_id: h, arrival_date: pierwszy.d,
        departure_date: dodajDni(pierwszy.d, pierwszy.min), adults: 2, room_qty: 1, currency_code: "PLN", languagecode: "pl"}, 6 * 3600)));
      const pb = listy.flatMap(j => ((j.data && j.data.block) || []).map(bl => bl.product_price_breakdown || {}))
        .filter(x => kwota(x.all_inclusive_amount) && kwota(x.gross_amount))
        .sort((p, q) => kwota(p.all_inclusive_amount) - kwota(q.all_inclusive_amount))[0];
      if (pb) {
        const g = kwota(pb.gross_amount), n = kwota(pb.all_inclusive_amount) / g;
        if (n >= 1 && n < 1.5) narzut = Math.round(n * 1000) / 1000;
        const v = (pb.items || []).filter(x => x.kind === "charge" && /VAT/i.test(`${x.name} ${x.details}`))
          .reduce((a, x) => a + (kwota(x.item_amount) || 0), 0) / g;
        if (v > 0 && v < 0.3) vat = Math.round(v * 1000) / 1000;
      }
    } catch (e) { /* bez VAT: kalendarz zostaje w cenach z cennika */ }
  }
  if (vat) dni.forEach(x => { if (x.cena) { x.cena_cennik = x.cena; x.cena = Math.round(x.cena * (1 + vat)); } });
  // rynek: termin w środku okresu (najbliższy dzień z ofertą), pobyt = najczęstszy minimalny pobyt obiektu
  let rynek = null;
  const zOferta = dni.filter(x => x.cena);
  if (b.miasto_id && zOferta.length) {
    const czeste = {}; zOferta.forEach(x => czeste[x.min] = (czeste[x.min] || 0) + 1);
    const noce = +Object.entries(czeste).sort((p, q) => q[1] - p[1])[0][0] || 3;
    const srodek = dodajDni(od, Math.floor(dniMiedzy(od, doo) / 2));
    const t = zOferta.reduce((p, q) => Math.abs(dniMiedzy(srodek, q.d)) < Math.abs(dniMiedzy(srodek, p.d)) ? q : p);
    try {
      const [f, m, sh] = await Promise.all([
        dcGet(env, "getFilter", {dest_id: b.miasto_id, search_type: "city", arrival_date: t.d, departure_date: dodajDni(t.d, noce),
                                 adults: 2, room_qty: 1}, 6 * 3600),
        b.miasto ? dcGet(env, "searchDestination", {query: b.miasto}, 7 * 86400) : Promise.resolve(null),
        wyszukaj(env, String(b.miasto_id), t.d, noce, 1).catch(() => null)]);
      const fd = f.data || {}, cen = (fd.filters || []).find(x => x.field === "price") || {};
      const miasto = m && (m.data || []).find(x => String(x.dest_id) === String(b.miasto_id));
      // wolnych: liczba z wyników wyszukiwania Booking.com (dokładna); getFilter bywa o 3–5 niżej, więc jest tylko zapasem
      rynek = {przyjazd: t.d, noce, wolnych: liczbaZMeta(sh) ?? (fd.availabilityInfo || {}).totalAvailableNotAutoextended ?? null,
               wszystkich: miasto ? (miasto.nr_hotels || miasto.hotels || null) : null,
               ceny: cen.histogram ? {od: +cen.min, do: +cen.max, histogram: cen.histogram, waluta: cen.currency} : null,
               cena_obiektu: t.cena};
    } catch (e) { rynek = {blad: e.message}; }
  }
  return json(env, req, {id, od, do: doo, dni, narzut, vat, rynek, czas: new Date().toISOString(), ms: Date.now() - t0});
}

// POST /szybko/pobyty {id, przyjazd, noce: [n…]} → dla każdego pobytu: wszystkie wolne apartamenty (getRoomList, ~1–2 s)
// z ceną taką, jak widzi gość na Booking.com (z rabatami, podatkami i opłatami), oraz ceną za noc bez opłat (do rabatów).
// Kilka ogłoszeń jednego obiektu ("id1,id2") liczymy razem. Sprawdzone ręcznie 7.12.2026: 6 496,70 zł = Booking.com.
async function pobyty(env, req) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak klucza RapidAPI w pośredniku."}, 501);
  const b = await req.json().catch(() => ({}));
  const id = listaId(b.id), ids = id.split(","), przyjazd = DATE_RE.test(b.przyjazd || "") ? b.przyjazd : null;
  const noce = [...new Set((Array.isArray(b.noce) ? b.noce : []).map(Number).filter(n => n >= 1 && n <= 28))].slice(0, 4);
  const osob = Math.max(1, Math.min(8, Math.round(+b.osob || 2)));   // liczba dorosłych gości (domyślnie 2)
  if (!ID_RE.test(id) || !przyjazd || !noce.length) return json(env, req, {blad: "Złe parametry."}, 400);
  const wyn = await Promise.all(noce.map(async n => {
    try {
      const listy = await Promise.all(ids.map(h => dcGet(env, "getRoomList", {hotel_id: h, arrival_date: przyjazd,
        departure_date: dodajDni(przyjazd, n), adults: osob, room_qty: 1, currency_code: "PLN", languagecode: "pl"}, 6 * 3600)));
      // room_id = rodzaj apartamentu (u małych obiektów zwykle jeden konkretny apartament), room_count = ile wolnych
      // sztuk tego rodzaju (= lista „Select an Apartment” i „We have N left” na Booking.com, sprawdzone 7.12.2026).
      // Wyjątek: pierwszy blok odpowiedzi ma room_count zawyżony o 1 (5 z 5 sprawdzonych obiektów), więc go korygujemy.
      // Z kilku taryf bierzemy najtańszą.
      // Korekta dotyczy rodzaju z pierwszego bloku we wszystkich jego taryfach (16.07.2027 mikroKlimat II: dwie taryfy, obie room_count 2, wolny 1).
      const apt = {};
      listy.forEach((j, i) => { const bloki = (j.data && j.data.block) || [], pierwszy = bloki.length ? bloki[0].room_id : null; bloki.forEach(bl => {
        const sztuk = Math.max(1, (+bl.room_count || 1) - (bl.room_id === pierwszy ? 1 : 0));
        const pb = bl.product_price_breakdown || {}, razem = kwota(pb.all_inclusive_amount) ?? kwota(pb.gross_amount);
        if (razem == null) return;
        // taryfy dla mniejszej liczby osób (np. cena dla 1 osoby) API zwraca także przy zapytaniu o 4 dorosłych:
        // gość nie może ich zarezerwować, więc je pomijamy (Białe Piaski 21.07.2027: „pokój dwuosobowy” 4109 zł przy 4 osobach)
        if (+bl.max_occupancy && +bl.max_occupancy < osob) return;
        const k = ids[i] + ":" + bl.room_id, bez = kwota(pb.gross_amount) ?? razem;
        if (apt[k]) apt[k].sztuk = Math.max(apt[k].sztuk, sztuk);
        const pokoj = (j.data && j.data.rooms && j.data.rooms[bl.room_id]) || {};
        if (!apt[k] || razem < apt[k].razem) apt[k] = {nazwa: String(bl.room_name || bl.name_without_policy || "Apartament").trim(), sztuk: apt[k] ? apt[k].sztuk : sztuk,
          m2: +bl.room_surface_in_m2 || null, sypialni: ((pokoj.apartment_configuration || []).flatMap(c => c.room_details || [])
            .filter(r => r.room_type === "Bedroom").length) || null, odwolanie: !!bl.refundable,
          udog: udogZListy((pokoj.facilities || []).map(f => f.name)),
          ogloszenie: ids[i], razem: Math.round(razem), bez_oplat: Math.round(bez), osob: bl.max_occupancy || null,
          baza: Math.round(kwota(pb.strikethrough_amount) ?? bez),
          // promocje właściciela (np. „Wczesna rezerwacja”) i podatki/opłaty (VAT, opłata klimatyczna)
          promocje: (pb.items || []).filter(x => x.kind === "discount").map(x => ({nazwa: x.name, kwota: Math.round(kwota(x.item_amount) || 0)})),
          podatki: (pb.items || []).filter(x => x.kind === "charge").map(x => ({nazwa: x.details || x.name, kwota: Math.round(kwota(x.item_amount) || 0)})),
          genius: bl.genius_discount_percentage || 0};
      }); });
      const lista = Object.values(apt).sort((p, q) => p.razem - q.razem);
      const t = lista[0];
      return {noce: n, wolnych: lista.reduce((a, x) => a + x.sztuk, 0), rodzajow: lista.length, apartamenty: lista,
              razem: t ? t.razem : null, cena: t ? Math.round(t.bez_oplat / n) : null, cena_gosc: t ? Math.round(t.razem / n) : null,
              oplaty: t ? t.razem - t.bez_oplat : null, baza: t ? t.baza : null, promocje: t ? t.promocje : [],
              podatki: t ? t.podatki : [], genius: t ? t.genius : null,
              m2: t ? t.m2 : null, osob: t ? t.osob : null, sypialni: t ? t.sypialni : null, odwolanie: t ? t.odwolanie : null,
              udog: t ? t.udog : {}};
    } catch (e) { return {noce: n, blad: e.message}; }
  }));
  return json(env, req, {id, przyjazd, osob, pobyty: wyn});
}

// Kluczowe udogodnienia (Kamil, 7.12.2026: Jastarnia). Rozpoznajemy je po polskich nazwach z Booking.com
// (languagecode=pl; identyfikatory udogodnień powtarzają się między grupami, więc nazwy są pewniejsze).
const UDOG = [
  ["klimatyzacja", "Klimatyzacja", /klimatyzac/i], ["parking", "Parking", /parking/i], ["basen", "Basen", /basen/i],
  ["zmywarka", "Zmywarka", /zmywark/i], ["pralka", "Pralka", /pralk/i], ["balkon", "Balkon lub taras", /balkon|taras/i],
  ["morze", "Widok na morze", /widok na morze/i], ["plac", "Plac zabaw", /plac zabaw/i]];
const udogZListy = nazwy => { const o = {}; for (const [k, , re] of UDOG) if (nazwy.some(n => re.test(n) && !/^brak/i.test(n))) o[k] = true; return o; };

// POST /szybko/profil {id} → profil obiektu z Booking.com: kluczowe udogodnienia, zasady (zwierzęta, dzieci, parking),
// oceny w kategoriach i według typu gościa. Kilka ogłoszeń: udogodnienia sumujemy, oceny ważymy liczbą opinii.
// 3 zapytania na ogłoszenie, pamięć 30 dni (oceny 1 dzień, te same klucze co /szybko/opinie).
const TYPY = {family_with_young_children: "Rodziny z małymi dziećmi", family: "Rodziny", couple: "Pary", young_couple: "Młode pary",
  solo_traveller: "Osoby podróżujące samotnie", group: "Grupy", with_friends: "Grupy znajomych"};
async function profil(env, req) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak klucza RapidAPI w pośredniku."}, 501);
  const b = await req.json().catch(() => ({}));
  const id = listaId(b.id), ids = id.split(",");
  if (!ID_RE.test(id)) return json(env, req, {blad: "Złe parametry."}, 400);
  const miesiac = 30 * 86400;
  const dane = await Promise.all(ids.map(h => Promise.all([
    dcGet(env, "getHotelFacilities", {hotel_id: h, languagecode: "pl"}, miesiac).catch(() => null),
    dcGet(env, "getHotelPolicies", {hotel_id: h, languagecode: "pl"}, miesiac).catch(() => null),
    dcGet(env, "getHotelReviewScores", {hotel_id: h, languagecode: "pl"}, 86400).catch(() => null)])));
  const nazwy = [], zasady = {}; let wszystkich = 0;
  const typy = {}, kat = {}; let suma = 0, opinii = 0;
  for (const [f, p, o] of dane) {
    const t = ((f && f.data && f.data.facilities) || []).flatMap(x => (x.instances || []).map(i => i.title));
    nazwy.push(...t); wszystkich = Math.max(wszystkich, t.length);
    for (const x of (p && p.data && p.data.policy) || []) {
      const tekst = ((x.content || []).find(c => c.languagecode === "pl") || (x.content || [])[0] || {}).text || "";
      if (x.type === "POLICY_HOTEL_PETS") zasady.zwierzeta = /nie są akceptowane|niedozwolone|nie są dozwolone/i.test(tekst) ? false : /akceptowane|dozwolone/i.test(tekst) ? true : null;
      if (x.type === "POLICY_CHILDREN") { const m = tekst.match(/całkowita liczba gości to (\d+)/i); if (m) zasady.max_gosci = Math.max(zasady.max_gosci || 0, +m[1]); }
      if (x.type === "POLICY_HOTEL_PARKING") zasady.parking = tekst.trim().slice(0, 160);
    }
    for (const s of (o && o.data && o.data[0] && o.data[0].score_breakdown) || []) {
      const n = +s.count || 0; if (!n) continue;
      if (s.customer_type === "total") {
        suma += +s.average_score * n; opinii += n;
        for (const q of s.question || []) if (q.localized_question !== "WiFi") { const k = q.localized_question; (kat[k] = kat[k] || {s: 0, n: 0}); kat[k].s += +q.score * n; kat[k].n += n; }
      } else if (TYPY[s.customer_type]) { const k = TYPY[s.customer_type]; (typy[k] = typy[k] || {s: 0, n: 0}); typy[k].s += +s.average_score * n; typy[k].n += n; }
    }
  }
  const sr = o => Math.round(o.s / o.n * 10) / 10;
  return json(env, req, {udog: udogZListy(nazwy), udogodnien: wszystkich, zasady,
    ocena: opinii ? Math.round(suma / opinii * 10) / 10 : null, opinii,
    kategorie: Object.entries(kat).map(([nazwa, v]) => ({nazwa, ocena: sr(v)})),
    typy: Object.entries(typy).filter(([, v]) => v.n >= 3).map(([nazwa, v]) => ({nazwa, ocena: sr(v), opinii: v.n}))});
}

// POST /szybko/opinie {id} → ocena z Booking.com (ogólna i w kategoriach), najnowsze opinie i zdjęcia obiektu.
// Kilka ogłoszeń jednego obiektu: ocena = średnia ważona liczbą opinii, opinie ze wszystkich ogłoszeń. 2–3 zapytania, pamięć 1 dzień.
// Opinie: average_score w API jest w skali 0–4 (4 = 10 na Booking.com), więc mnożymy przez 2,5. Bez imion autorów.
const puste = t => !t || /^[\s\-–.,!]*$|^(nic|brak|nie ma|none|nothing|n\/a|-+)[\s.!]*$/i.test(String(t).trim()) ||
  /^(nothing|nic |nic$|nie było|nie mam|wszystko|wszytko|naprawdę wszystko|brak uwag|brak minus|bez zarzutu|alles|all good|no complaints|everything was)/i.test(String(t).trim());
async function opinie(env, req) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak klucza RapidAPI w pośredniku."}, 501);
  const b = await req.json().catch(() => ({}));
  const id = listaId(b.id), ids = id.split(",");
  if (!ID_RE.test(id)) return json(env, req, {blad: "Złe parametry."}, 400);
  const dzien = 86400;
  const [oceny, recenzje, zdj] = await Promise.all([
    Promise.all(ids.map(h => dcGet(env, "getHotelReviewScores", {hotel_id: h, languagecode: "pl"}, dzien).catch(() => null))),
    Promise.all(ids.map(h => dcGet(env, "getHotelReviews", {hotel_id: h, sort_option_id: "sort_recent_desc", page_number: 1, languagecode: "pl"}, dzien).catch(() => null))),
    dcGet(env, "getHotelPhotos", {hotel_id: ids[0]}, 7 * dzien).catch(() => null)]);
  let suma = 0, opinii = 0; const kat = {};
  for (const o of oceny) {
    const t = ((o && o.data && o.data[0] && o.data[0].score_breakdown) || []).find(x => x.customer_type === "total");
    if (!t || !t.count) continue;
    suma += +t.average_score * t.count; opinii += t.count;
    for (const q of t.question || []) { const k = q.localized_question; (kat[k] = kat[k] || {s: 0, n: 0}); kat[k].s += q.score * (q.count || t.count); kat[k].n += q.count || t.count; }
  }
  const najnowsze = recenzje.flatMap(r => (r && r.data && r.data.result) || []).map(x => ({
    data: String(x.date || "").slice(0, 10), ocena: Math.round(+x.average_score * 25) / 10, tytul: x.title || "",
    plusy: puste(x.pros) ? "" : String(x.pros).trim().slice(0, 600), minusy: puste(x.cons) ? "" : String(x.cons).trim().slice(0, 600),
    jezyk: x.languagecode || "", kraj: x.countrycode || "", pobyt: x.stayed_room_info ? x.stayed_room_info.num_nights : null,
    odpowiedz: !!x.hotelier_response})).sort((p, q) => q.data.localeCompare(p.data));
  return json(env, req, {
    ocena: opinii ? Math.round(suma / opinii * 10) / 10 : null, opinii,
    kategorie: Object.entries(kat).filter(([k]) => k !== "WiFi").map(([nazwa, v]) => ({nazwa, ocena: Math.round(v.s / v.n * 10) / 10})),
    najnowsze: najnowsze.slice(0, 12),
    zdjecia: ((zdj && zdj.data) || []).slice(0, 6).map(x => x.url)});
}

// Lista wolnych obiektów w miejscowości dla pobytu (searchHotels, 20 na stronę). Pierwsza strona podaje też liczbę
// „N obiektów” dokładnie taką, jak Booking.com w wynikach wyszukiwania (sprawdzone 7/7 razy 7.12.2026).
const wyszukaj = (env, miasto_id, przyjazd, noce, strona, ttl = 6 * 3600, sort = null) => dcGet(env, "searchHotels", {dest_id: miasto_id, search_type: "CITY",
  arrival_date: przyjazd, departure_date: dodajDni(przyjazd, noce), adults: 2, room_qty: 1, page_number: strona,
  currency_code: "PLN", languagecode: "pl", ...(sort ? {sort_by: sort} : {})}, ttl);
// pierwsza strona wyników z liczbą wolnych obiektów; gdy w pamięci jest odpowiedź bez tej liczby (Sopot 4.09.2027: „–”), pytamy jeszcze raz bez pamięci
async function wyszukajZLiczba(env, miasto_id, przyjazd, noce) {
  const j = await wyszukaj(env, miasto_id, przyjazd, noce, 1);
  return liczbaZMeta(j) != null ? j : await wyszukaj(env, miasto_id, przyjazd, noce, 1, 0).catch(() => j);
}
const liczbaZMeta = j => { const t = ((j && j.data && j.data.meta) || []).map(x => x.title).join(" "); const m = t.replace(/\s/g, "").match(/(\d+)obiekt/); return m ? +m[1] : null; };

// Etykiety z wyników wyszukiwania: typ i metraż lokalu, odznaki i komunikaty widoczne dla gościa.
function etykiety(h, p) {
  const uklad = String(p.recommendedUnitsConfigurationLabel || "").replace(/<[^>]+>/g, ""), opis = String(h.accessibilityLabel || "");
  const m2 = uklad.match(/(\d+)\s*m²/), zost = opis.match(/(?:Już tylko|Zostało tylko|Tylko)\s+(\d+)/i);
  const typ = /pokój hotelowy|hotel/i.test(uklad) ? "hotel" : /prywatny pokój|pokój/i.test(uklad) ? "pokoj" : /studio/i.test(uklad) ? "studio"
    : /dom|domek|willa/i.test(uklad) ? "dom" : /apartament/i.test(uklad) ? "apartament" : null;
  const sypialni = uklad.match(/(\d+)\s*sypial/);
  return {typ, m2: m2 ? +m2[1] : null, sypialni: sypialni ? +sypialni[1] : null, preferowany: p.isPreferredPlus ? "Preferowany Plus" : p.isPreferred ? "Preferowany" : null,
    mobilna: ((p.priceBreakdown && p.priceBreakdown.benefitBadges) || []).some(x => /mobile/i.test(x.identifier || "")),
    zostalo: zost ? +zost[1] : null, zostalo_cena: /w tej cenie/i.test(opis), darmowe_odwolanie: /bezpłatne odwołanie/i.test(opis)};
}

// POST /szybko/kandydaci {miasto_id, przyjazd, noce, lat?, lon?, wyklucz?} → wolne obiekty w miejscowości do porównania,
// od najbliższych (3 strony = do 60 obiektów, 3 zapytania).
async function kandydaci(env, req) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak klucza RapidAPI w pośredniku."}, 501);
  const b = await req.json().catch(() => ({}));
  const przyjazd = DATE_RE.test(b.przyjazd || "") ? b.przyjazd : null, noce = Math.max(1, Math.min(28, +b.noce || 0));
  if (!/^-?\d{1,12}$/.test(String(b.miasto_id || "")) || !przyjazd || !noce) return json(env, req, {blad: "Złe parametry."}, 400);
  const wyklucz = new Set(listaId(b.wyklucz).split(","));
  // 3 strony wyników jak w wyszukiwarce + 1 strona hoteli od największej liczby gwiazdek (hotele konkurują głównie standardem)
  const strony = await Promise.all([...[1, 2, 3].map(s => (s === 1 ? wyszukajZLiczba(env, String(b.miasto_id), przyjazd, noce) : wyszukaj(env, String(b.miasto_id), przyjazd, noce, s)).catch(() => null)),
    wyszukaj(env, String(b.miasto_id), przyjazd, noce, 1, 6 * 3600, "class_descending").catch(() => null)]);
  const ja = b.lat != null && b.lon != null ? {lat: +b.lat, lon: +b.lon} : null;
  const widziane = new Set(), obiekty = [];
  for (const j of strony) for (const h of (j && j.data && j.data.hotels) || []) {
    const p = h.property || {}, id = String(h.hotel_id || p.id);
    if (widziane.has(id) || wyklucz.has(id)) continue; widziane.add(id);
    const cena = p.priceBreakdown && p.priceBreakdown.grossPrice ? Math.round(p.priceBreakdown.grossPrice.value) : null;
    obiekty.push({id, nazwa: p.name, lat: p.latitude, lon: p.longitude,
      km: ja && p.latitude != null ? Math.round(odlKm(ja, {lat: p.latitude, lon: p.longitude}) * 100) / 100 : null,
      ocena: p.reviewScore || null, opinii: p.reviewCount || 0, zdjecie: (p.photoUrls || [])[0] || null,
      uklad: String(p.recommendedUnitsConfigurationLabel || "").replace(/<[^>]+>/g, "").trim(),
      gwiazdki: p.accuratePropertyClass || p.propertyClass || 0, cena_pobyt: cena, cena_noc: cena ? Math.round(cena / noce) : null,
      ...etykiety(h, p)});
  }
  obiekty.sort((p, q) => (p.km ?? 99) - (q.km ?? 99));
  return json(env, req, {przyjazd, noce, wolnych: liczbaZMeta(strony[0]), obiekty});
}

// POST /szybko/rynek {miasto_id, miasto?, terminy: [{przyjazd, noce}], histogram?} → dla każdego terminu liczba wolnych
// obiektów tak, jak pokazuje ją wyszukiwarka Booking.com (searchHotels, 1 zapytanie), opcjonalnie rozkład cen (getFilter,
// +1 zapytanie) oraz liczba wszystkich ogłoszeń w miejscowości. Najwyżej 12 terminów naraz.
async function rynekTerminy(env, req) {
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak klucza RapidAPI w pośredniku."}, 501);
  const b = await req.json().catch(() => ({}));
  const miasto_id = String(b.miasto_id || "");
  const terminy = (Array.isArray(b.terminy) ? b.terminy : []).filter(t => t && DATE_RE.test(t.przyjazd || "") && +t.noce >= 1 && +t.noce <= 28).slice(0, 12);
  if (!/^-?\d{1,12}$/.test(miasto_id) || !terminy.length) return json(env, req, {blad: "Złe parametry."}, 400);
  const [m, ...wyn] = await Promise.all([
    b.miasto ? dcGet(env, "searchDestination", {query: String(b.miasto).slice(0, 60)}, 7 * 86400).catch(() => null) : Promise.resolve(null),
    ...terminy.map(async t => {
      const noce = +t.noce;
      try {
        const [sh, f] = await Promise.all([wyszukajZLiczba(env, miasto_id, t.przyjazd, noce),
          b.histogram ? dcGet(env, "getFilter", {dest_id: miasto_id, search_type: "city", arrival_date: t.przyjazd,
            departure_date: dodajDni(t.przyjazd, noce), adults: 2, room_qty: 1}, 6 * 3600).catch(() => null) : Promise.resolve(null)]);
        const cen = f ? ((f.data || {}).filters || []).find(x => x.field === "price") || {} : {};
        return {przyjazd: t.przyjazd, noce, wolnych: liczbaZMeta(sh),
                ceny: cen.histogram ? {od: +cen.min, do: +cen.max, histogram: cen.histogram, waluta: cen.currency} : null};
      } catch (e) { return {przyjazd: t.przyjazd, noce, blad: e.message}; }
    })]);
  const miasto = m && (m.data || []).find(x => String(x.dest_id) === miasto_id);
  return json(env, req, {miasto_id, wszystkich: miasto ? (miasto.nr_hotels || miasto.hotels || null) : null, terminy: wyn});
}

// ===== Zbieracz w GitHub Actions: logowanie tokenem OIDC GitHuba (bez dodatkowych sekretów) =====
// Workflow z uprawnieniem id-token: write prosi GitHuba o podpisany token (JWT) z odbiorcą "smartportier".
// Sprawdzamy podpis kluczem publicznym GitHuba, wystawcę, odbiorcę, termin ważności i repozytorium.
const OIDC_ISS = "https://token.actions.githubusercontent.com";
const OIDC_AUD = "smartportier";
const OIDC_REPO = [DANE, KOD_REPO];
const ZBIERACZ_SCIEZKI = ["getAvailability", "searchDestination", "searchHotels", "getFilter", "getRoomList",
  "getHotelFacilities", "getHotelPolicies", "getHotelReviewScores", "getHotelPhotos"];

const b64url = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(s.length / 4) * 4, "=")), c => c.charCodeAt(0));

async function kluczeGithuba(odswiez = false) {
  const klucz = new Request("https://cache.smartportier/oidc/jwks");
  if (!odswiez) { const hit = await caches.default.match(klucz); if (hit) return await hit.json(); }
  const r = await fetch(OIDC_ISS + "/.well-known/jwks", {headers: {"User-Agent": "smartportier-posrednik"}});
  if (!r.ok) throw new Error("Brak kluczy GitHub OIDC: " + r.status);
  const j = await r.json();
  await caches.default.put(klucz, new Response(JSON.stringify(j), {headers: {"Cache-Control": "max-age=3600"}}));
  return j;
}

// Zwraca dane tokenu (claims) albo rzuca błąd. teraz = sekundy (do testów).
export async function sprawdzTokenGithuba(token, teraz = Math.floor(Date.now() / 1000), pobierzKlucze = kluczeGithuba) {
  const czesci = String(token || "").split(".");
  if (czesci.length !== 3) throw new Error("zły format tokenu");
  const naglowek = JSON.parse(new TextDecoder().decode(b64url(czesci[0])));
  const dane = JSON.parse(new TextDecoder().decode(b64url(czesci[1])));
  if (naglowek.alg !== "RS256") throw new Error("zły algorytm");
  let jwk = ((await pobierzKlucze()).keys || []).find(k => k.kid === naglowek.kid);
  if (!jwk) jwk = ((await pobierzKlucze(true)).keys || []).find(k => k.kid === naglowek.kid);
  if (!jwk) throw new Error("nieznany klucz");
  const klucz = await crypto.subtle.importKey("jwk", {kty: jwk.kty, n: jwk.n, e: jwk.e, alg: "RS256", ext: true},
    {name: "RSASSA-PKCS1-v1_5", hash: "SHA-256"}, false, ["verify"]);
  const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", klucz, b64url(czesci[2]),
    new TextEncoder().encode(czesci[0] + "." + czesci[1]));
  if (!ok) throw new Error("zły podpis");
  if (dane.iss !== OIDC_ISS) throw new Error("zły wystawca");
  if ((Array.isArray(dane.aud) ? !dane.aud.includes(OIDC_AUD) : dane.aud !== OIDC_AUD)) throw new Error("zły odbiorca");
  if (!(dane.exp > teraz) || (dane.nbf && dane.nbf > teraz + 60)) throw new Error("token wygasł");
  if (!OIDC_REPO.includes(dane.repository)) throw new Error("obce repozytorium");
  return dane;
}

// GET /zbieracz/<ścieżka>?… → odpowiedź DataCrawlera bez zmian (+ ile zapytań zostało w planie).
async function zbieracz(env, req, sciezka, query) {
  const auth = req.headers.get("Authorization") || "";
  try { await sprawdzTokenGithuba(auth.replace(/^Bearer\s+/i, "")); }
  catch (e) { return json(env, req, {blad: "Brak dostępu: " + e.message}, 401); }
  if (!env.RAPIDAPI_KEY) return json(env, req, {blad: "Brak sekretu RAPIDAPI_KEY w Cloudflare."}, 501);
  if (!ZBIERACZ_SCIEZKI.includes(sciezka)) return json(env, req, {blad: "Niedozwolona ścieżka"}, 400);
  const host = DC_HOST(env);
  let r;
  for (let proba = 0; ; proba++) {
    r = await fetch(`https://${host}/api/v1/hotels/${sciezka}?${query}`,
      {headers: {"x-rapidapi-key": env.RAPIDAPI_KEY, "x-rapidapi-host": host}});
    if (r.status !== 429 || proba >= 4) break;
    await new Promise(ok => setTimeout(ok, 700 * (proba + 1) + Math.random() * 400));
  }
  const body = await r.text();
  return new Response(body, {status: r.status, headers: {"Content-Type": "application/json; charset=utf-8",
    "X-Pozostalo": r.headers.get("x-ratelimit-requests-remaining") || "",
    "X-Limit": r.headers.get("x-ratelimit-requests-limit") || ""}});
}

export default {
  async fetch(req, env) {
    if (req.method === "OPTIONS") return new Response(null, {headers: cors(env, req)});
    const url = new URL(req.url);
    const p = url.pathname.replace(/\/+$/, "").split("/").filter(Boolean);
    if (p[0] === "raport" && p[1]) return raport(env, req, p[1]);   // link otwierany w nowej karcie
    if (req.method === "GET" && p[0] === "zbieracz" && p[1]) return zbieracz(env, req, p[1], url.searchParams.toString());
    // Panel klienta z własnym kodem klienta: w danych prywatnych klienci/<id>/dostep.json {"kody_sha256": [...]}.
    // Taki kod otwiera tylko panel tego klienta (nie konsolę ani narzędzia).
    if (req.method === "GET" && p[0] === "panel" && !p[1]) return await listaPaneli(env, req);
    if (p[0] === "panel" && p[1] && await kodKlienta(env, p[1], req.headers.get("X-Kod"))) {
      if (req.method === "GET" && !p[2]) return await panelKlienta(env, req, p[1]);
      if (req.method === "GET" && PLIKI_PANELU[p[2]] && !p[3]) return await panelKlienta(env, req, p[1], PLIKI_PANELU[p[2]]);
      if (req.method === "GET" && p[2] === "silnik" && PLIKI_SILNIKA[p[3]] && !p[4]) return await plikSilnika(env, req, p[3]);
      // wyszukiwarka obiektów do dodania jako konkurencja (zakładka Konkurencja)
      if (req.method === "GET" && p[2] === "szukaj" && !p[3]) return await szukaj(env, req, url.searchParams.get("q"));
      if (p[2] === "ustawienia" && !p[3] && ["GET", "POST"].includes(req.method)) return await ustawieniaKlienta(env, req, p[1], "klient");
      if (p[2] === "zestawy-zmiany" && !p[3] && ["GET", "POST"].includes(req.method)) return await zmianyZestawow(env, req, p[1], "klient");
      if (req.method === "GET" && p[2] === "przeliczanie" && !p[3]) return await przeliczanie(env, req, p[1]);
    }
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
      if (req.method === "GET" && p[0] === "panel" && p[1] && !p[2]) return await panelKlienta(env, req, p[1]);
      if (req.method === "GET" && p[0] === "panel" && p[1] && PLIKI_PANELU[p[2]] && !p[3])
        return await panelKlienta(env, req, p[1], PLIKI_PANELU[p[2]]);
      if (req.method === "GET" && p[0] === "panel" && p[1] && p[2] === "silnik" && PLIKI_SILNIKA[p[3]] && !p[4])
        return await plikSilnika(env, req, p[3]);
      if (req.method === "GET" && p[0] === "panel" && p[1] && p[2] === "szukaj" && !p[3]) return await szukaj(env, req, url.searchParams.get("q"));
      if (p[0] === "panel" && p[1] && p[2] === "ustawienia" && !p[3] && ["GET", "POST"].includes(req.method))
        return await ustawieniaKlienta(env, req, p[1], "administrator");
      if (p[0] === "panel" && p[1] && p[2] === "zestawy-zmiany" && !p[3] && ["GET", "POST"].includes(req.method))
        return await zmianyZestawow(env, req, p[1], "administrator");
      if (req.method === "GET" && p[0] === "panel" && p[1] && p[2] === "przeliczanie" && !p[3]) return await przeliczanie(env, req, p[1]);
      if (req.method === "GET" && p[0] === "konsola" && p[1] === "monitoring") return await konsolaMonitoring(env, req);
      if (req.method === "POST" && p[0] === "konsola" && p[1] === "monitoring") return await konsolaZmiana(env, req);
      if (req.method === "GET" && p[0] === "szukaj") return await szukaj(env, req, url.searchParams.get("q"));
      if (req.method === "POST" && p[0] === "szybko" && !p[1]) return await szybko(env, req);
      if (req.method === "POST" && p[0] === "szybko" && p[1] === "pobyty") return await pobyty(env, req);
      if (req.method === "POST" && p[0] === "szybko" && p[1] === "opinie") return await opinie(env, req);
      if (req.method === "POST" && p[0] === "szybko" && p[1] === "profil") return await profil(env, req);
      if (req.method === "POST" && p[0] === "szybko" && p[1] === "kandydaci") return await kandydaci(env, req);
      if (req.method === "POST" && p[0] === "szybko" && p[1] === "rynek") return await rynekTerminy(env, req);
      if (req.method === "GET" && p[0] === "dc" && p[1]) return await dataCrawler(env, req, p[1], url.searchParams.toString());
      if (req.method === "POST" && p[0] === "proba" && !p[1]) return await proba(env, req);
      if (req.method === "GET" && p[0] === "proba" && p[1]) return await probaWynik(env, req, p[1]);
    } catch (e) {
      return json(env, req, {blad: "Błąd pośrednika: " + e.message}, 500);
    }
    return json(env, req, {blad: "Nieznany adres"}, 404);
  },
};
