// ===== SmartPortier: wspólny kod narzędzi 1–4 (wklejany do każdej strony przez build_narzedzia.py) =====
const POSREDNIK = "__POSREDNIK__";
const MG = ["stycznia","lutego","marca","kwietnia","maja","czerwca","lipca","sierpnia","września","października","listopada","grudnia"];
const MGS = ["sty","lut","mar","kwi","maj","cze","lip","sie","wrz","paź","lis","gru"];
const MMIA = ["Styczeń","Luty","Marzec","Kwiecień","Maj","Czerwiec","Lipiec","Sierpień","Wrzesień","Październik","Listopad","Grudzień"];
const MLOC = ["styczniu","lutym","marcu","kwietniu","maju","czerwcu","lipcu","sierpniu","wrześniu","październiku","listopadzie","grudniu"];
const wMies = m => (m === 8 ? "we " : "w ") + ["styczniu","lutym","marcu","kwietniu","maju","czerwcu","lipcu","sierpniu","wrześniu","październiku","listopadzie","grudniu"][m];
const WD = ["Pn","Wt","Śr","Cz","Pt","So","Nd"];
const WDL = ["niedziela","poniedziałek","wtorek","środa","czwartek","piątek","sobota"];
const S = {};
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const zl = v => v == null ? "–" : `${Math.round(v).toLocaleString("pl-PL")} zł`;
const pct = (a, b) => Math.round((a / b - 1) * 100);
const znak = v => v > 0 ? `+${v}%` : v < 0 ? `−${-v}%` : "0%";
const med = a => { const v = a.filter(x => x > 0).sort((x, y) => x - y); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m-1] + v[m]) / 2; };
const medZ = a => { const v = [...a].sort((x, y) => x - y); if (!v.length) return null; const m = v.length >> 1; return Math.round(v.length % 2 ? v[m] : (v[m-1] + v[m]) / 2); };   // też ujemne
const sr = a => a.length ? a.reduce((p, q) => p + q, 0) / a.length : null;
const dt = iso => new Date(iso + "T12:00");
const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const plusDni = (s, n) => { const d = dt(s); d.setDate(d.getDate() + n); return iso(d); };
const roznicaDni = (a, b) => Math.round((dt(b) - dt(a)) / 864e5);
const dataPL = s => { const d = dt(s); return `${d.getDate()} ${MG[d.getMonth()]} ${d.getFullYear()} r.`; };
const dKr = s => { const d = dt(s); return `${d.getDate()} ${MGS[d.getMonth()]}`; };
const dDl = s => { const d = dt(s); return `${WDL[d.getDay()]}, ${d.getDate()} ${MG[d.getMonth()]}`; };
const dd = s => { const d = dt(s); return `${d.getDate()}.${String(d.getMonth() + 1).padStart(2, "0")}`; };
const dM = s => { const d = dt(s); return `${d.getDate()} ${MG[d.getMonth()]}`; };
const odNocy = n => `od ${n} ${n === 1 ? "nocy" : "nocy"}`;
const ocTxt = v => (+v).toLocaleString("pl-PL", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const opTxt = n => n === 1 ? "opinia" : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? "opinie" : "opinii";
const obTxt = n => n === 1 ? "obiekt" : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? "obiekty" : "obiektów";
const dzTxt = n => n === 1 ? "1 dzień" : `${n} dni`;
const nocTxt = n => n === 1 ? "1 noc" : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? `${n} noce` : `${n} nocy`;
const kmTxt = km => km == null ? "" : km < 1 ? `${Math.round(km * 1000)} m` : `${km.toLocaleString("pl-PL", {maximumFractionDigits: 1})} km`;
const nazwaKr = n => String(n || "").split(/ [-–] /)[0];
const czystyKod = v => String(v || "").replace(/[\s"']/g, "");
const kod = () => localStorage.getItem("sp_kod") || "";
const czytaj = (k, dom) => { try { return JSON.parse(localStorage.getItem(k) || "null") ?? dom; } catch (e) { return dom; } };
const zapisz = (k, v) => localStorage.setItem(k, JSON.stringify(v));

async function api(path, body){
  const r = await fetch(POSREDNIK + path, {method: body ? "POST" : "GET", headers: {"Content-Type": "application/json", "X-Kod": kod()},
                                          body: body ? JSON.stringify(body) : undefined});
  const j = await r.json().catch(() => ({blad: "Brak odpowiedzi serwera."}));
  if (j.kod_wymagany) { localStorage.removeItem("sp_kod"); pokazKod(j.blad); }
  if (!r.ok) throw new Error(j.blad || "Błąd serwera.");
  return j;
}

// ===== sezon, terminy kontrolne i święta =====
const DZIS = iso(new Date());
// rok sezonu: od września pokazujemy już następne lato
const ROK = (() => { const d = new Date(); return d.getMonth() >= 8 ? d.getFullYear() + 1 : d.getFullYear(); })();
function wielkanoc(y){ const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25),
  g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7,
  m = Math.floor((a + 11 * h + 22 * l) / 451), mies = Math.floor((h + l - 7 * m + 114) / 31), dz = ((h + l - 7 * m + 114) % 31) + 1;
  return `${y}-${String(mies).padStart(2, "0")}-${String(dz).padStart(2, "0")}`; }
// święta w Polsce (dni wolne) i długie weekendy
function swieta(y){
  const w = wielkanoc(y), o = {};
  [[`${y}-01-01`, "Nowy Rok"], [`${y}-01-06`, "Trzech Króli"], [w, "Wielkanoc"], [plusDni(w, 1), "Poniedziałek Wielkanocny"],
   [`${y}-05-01`, "Święto Pracy"], [`${y}-05-03`, "Święto Konstytucji 3 Maja"], [plusDni(w, 49), "Zielone Świątki"], [plusDni(w, 60), "Boże Ciało"],
   [`${y}-08-15`, "Wniebowzięcie NMP"], [`${y}-11-01`, "Wszystkich Świętych"], [`${y}-11-11`, "Święto Niepodległości"],
   [`${y}-12-24`, "Wigilia"], [`${y}-12-25`, "Boże Narodzenie"], [`${y}-12-26`, "Boże Narodzenie"]].forEach(([d, n]) => o[d] = n);
  return o;
}
const SWIETA = {...swieta(ROK - 1), ...swieta(ROK), ...swieta(ROK + 1)};
// dzień przyjazdu w długi weekend: dzień wolny albo piątek/czwartek przed nim, gdy święto wypada w pn/pt
const dlugiWeekend = d => { for (let k = 0; k <= 3; k++) { const x = plusDni(d, k); if (SWIETA[x] && ![0, 6].includes(dt(x).getDay())) return SWIETA[x]; } return null; };
const najblizszaSobota = s => { const d = dt(s), wd = d.getDay(); const plus = (6 - wd + 7) % 7, minus = (wd + 1) % 7; return plusDni(s, plus <= minus ? plus : -minus); };
// terminy kontrolne sezonu: majówka, połowa czerwca, lipca i sierpnia, początek września
const TERMINY = y => [
  {id: "maj", nazwa: "Majówka", d: `${y}-04-30`},
  {id: "cze", nazwa: "Połowa czerwca", d: najblizszaSobota(`${y}-06-15`)},
  {id: "lip", nazwa: "Połowa lipca", d: najblizszaSobota(`${y}-07-15`)},
  {id: "sie", nazwa: "Połowa sierpnia", d: najblizszaSobota(`${y}-08-14`)},
  {id: "wrz", nazwa: "Początek września", d: najblizszaSobota(`${y}-09-04`)}];

// ===== kod dostępu i wybór obiektu (wspólny dla narzędzi: pamiętamy wybór w tej przeglądarce) =====
function pokazKod(msg){ if (!$("kodCard")) return; $("kodCard").hidden = false; if (msg) { $("kodErr").textContent = msg; $("kodErr").hidden = false; } $("kod").focus(); }
const KARTA_KOD = `<div class="card" id="kodCard" hidden><h2>Kod dostępu</h2>
  <p class="sub">Wersja demonstracyjna działa z kodem, który od nas otrzymasz. Wpisz go raz, zapamiętamy go w tej przeglądarce.</p>
  <div class="go"><input id="kod" inputmode="numeric" autocomplete="off" style="max-width:220px;font:inherit;font-size:17px;padding:12px 14px;border:1.5px solid var(--line);border-radius:12px"><button class="btn btn-dark" id="kodBtn">Dalej</button></div>
  <p class="warn" id="kodErr" hidden></p></div>`;
function podpowiedzi(input, box, naWybor, filtr = () => true){
  let t = null, nr = 0;
  input.oninput = () => { clearTimeout(t); const q = input.value.trim();
    if (q.length < 3) { box.innerHTML = ""; box.classList.remove("on"); return; }
    t = setTimeout(async () => { const n = ++nr;
      box.innerHTML = `<button type="button" disabled><small>Szukamy na Booking.com…</small></button>`; box.classList.add("on");
      try { const j = await api("/szukaj?q=" + encodeURIComponent(q)); if (n !== nr) return;
        const lis = j.obiekty.filter(filtr);
        box.innerHTML = lis.length ? lis.map((o, i) => `<button type="button" class="it" data-i="${i}">${o.zdjecie ? `<img src="${esc(o.zdjecie)}" alt="">` : ""}<span><b>${esc(o.nazwa)}</b><small>${esc(o.miejsce)}${o.ogloszenia > 1 ? ` · ${o.ogloszenia} ogłoszenia na Booking.com, liczymy je razem` : ""}</small></span></button>`).join("")
          : `<button type="button" disabled><small>${(j.miasta || []).length && !j.obiekty.length ? `„${esc(j.miasta[0].nazwa)}” to miejscowość${j.miasta[0].obiektow ? ` (${j.miasta[0].obiektow} ${obTxt(j.miasta[0].obiektow)} na Booking.com)` : ""}. Wpisz nazwę obiektu i dopisz miejscowość.` : "Nie znaleźliśmy takiego obiektu na Booking.com. Spróbuj dopisać miejscowość. Booking.com nie podpowiada obiektów, które nic nie sprzedają."}</small></button>`;
        box.querySelectorAll("[data-i]").forEach(el => el.onclick = () => { box.classList.remove("on"); naWybor(lis[+el.dataset.i]); });
      } catch (e) { if (n === nr) box.innerHTML = `<button type="button" disabled><small class="warn">${esc(e.message)}</small></button>`; } }, 350); };
}
// ===== jeden obiekt w kilku ogłoszeniach =====
// Właściciel bywa wystawiony na Booking.com w kilku ogłoszeniach (np. z powodów księgowych). Liczymy je jako jeden obiekt
// i nigdy nie pokazujemy drugiego ogłoszenia jako konkurenta. Rozpoznajemy je po tym samym słowie w nazwie i położeniu do 100 m.
const OGOLNE = new Set(["apartamenty","apartament","apartments","apartment","apart","pokoje","pokoj","pokoje goscinne","villa","willa","vila","dom","domy","domki","domek",
  "hotel","pensjonat","resort","rezydencja","osrodek","house","guest","studio","the","noclegi","kwatery","ii","iii"]);
const normN = t => String(t || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ł/g, "l").replace(/[^a-z0-9]+/g, " ").trim();
const slowoNazwy = t => normN(nazwaKr(t)).split(" ").find(w => w.length >= 4 && !OGOLNE.has(w)) || null;
const siostra = (ob, o) => { if (!ob || !o || ob.lat == null || o.lat == null) return false;
  const a = slowoNazwy(ob.nazwa), b = slowoNazwy(o.nazwa);
  return !!a && a === b && odl(ob, o) <= 0.1; };
const mojeId = ob => String(ob.id).split(",");
const toMoje = (ob, o) => mojeId(ob).includes(String(o.id)) || siostra(ob, o);
async function dolaczOgloszenia(ob){
  if (ob.ogl_spr || !ob.miasto) return ob;
  const slowo = slowoNazwy(ob.nazwa); let nowe = [];
  if (slowo) try { const j = await api("/szukaj?q=" + encodeURIComponent(slowo + " " + ob.miasto));
    for (const o of j.obiekty) for (const id of String(o.id).split(",")) if (!mojeId(ob).includes(id) && siostra(ob, o)) nowe.push(id); } catch (e) { return ob; }
  nowe = [...new Set(nowe)];
  const wyn = {...ob, ogl_spr: 1};
  if (nowe.length) { wyn.id = [...mojeId(ob), ...nowe].join(","); wyn.ogloszenia = mojeId(wyn).length; }
  zapisz("sp_ob", wyn);
  return wyn;
}
// rysuje karty „kod” i „Twój obiekt” w elemencie #form; start(ob) uruchamia narzędzie
function wyborObiektu(start){
  $("form").innerHTML = KARTA_KOD + `<div class="card" id="obCard"><h2>Twój obiekt</h2>
    <p class="sub">Wpisz nazwę obiektu tak, jak na Booking.com, np. „Mikroklimat Jastarnia”, i wybierz go z listy.</p>
    <div class="search"><input id="obInput" placeholder="Nazwa obiektu i miejscowość" autocomplete="off"><div class="sugg" id="obSugg"></div></div></div>`;
  $("kodBtn").onclick = async () => { const k = czystyKod($("kod").value); if (!k) return; localStorage.setItem("sp_kod", k);
    try { await api("/kod"); $("kodCard").hidden = true; $("kodErr").hidden = true; $("obInput") && $("obInput").focus(); if ($("obInput") && $("obInput").value) $("obInput").oninput(); } catch (e) { /* błąd już pokazany */ } };
  $("kod").onkeydown = e => { if (e.key === "Enter") $("kodBtn").click(); };
  if (!kod()) pokazKod();
  podpowiedzi($("obInput"), $("obSugg"), o => { zapisz("sp_ob", o); uruchom(o); });
  const uruchom = async o => { $("form").hidden = true; o = await dolaczOgloszenia(o); S.ob = o; start(o); };
  // ?q=nazwa (np. z wyszukiwarki na stronie głównej): wpisujemy nazwę i od razu pokazujemy podpowiedzi
  const q = new URLSearchParams(location.search).get("q");
  if (q) { $("obInput").value = q.slice(0, 80); if (kod()) $("obInput").oninput(); return; }
  const zap = czytaj("sp_ob", null);
  if (zap && zap.id && kod()) uruchom(zap);
}
// pasek z wybranym obiektem i przyciskiem zmiany
const pasekObiektu = (ob, extra = "") => `<div class="fresh"><span>${ob.zdjecie ? `<img src="${esc(ob.zdjecie)}" alt="" style="width:34px;height:34px;border-radius:8px;object-fit:cover;vertical-align:middle;margin-right:10px">` : ""}<b style="color:var(--ink)">${esc(nazwaKr(ob.nazwa))}</b> · ${esc(ob.miasto || "")}${ob.ogloszenia > 1 ? ` · ${ob.ogloszenia} ogłoszenia liczone razem` : ""}${extra}</span><button class="btn btn-ghost-dark" onclick="localStorage.removeItem('sp_ob');location.reload()">Zmień obiekt</button></div>`;

// ===== nawigacja między narzędziami =====
const NARZEDZIA = [
  {nr: 1, sciezka: "obiekt", nazwa: "Twój obiekt w 30 sekund", krotko: "Twój obiekt"},
  {nr: 2, sciezka: "konkurencja", nazwa: "Kto jest Twoją konkurencją", krotko: "Konkurencja"},
  {nr: 3, sciezka: "cennik", nazwa: "Cennik na tle rynku", krotko: "Cennik"},
  {nr: 4, sciezka: "porownanie", nazwa: "Porównanie obiektów", krotko: "Porównanie"}];
const kroki = aktywny => `<nav class="kroki" aria-label="Narzędzia">${NARZEDZIA.map(n => `<a href="../${n.sciezka}/"${n.nr === aktywny ? ' class="on" aria-current="page"' : ""}><b>${n.nr}</b>${n.krotko}</a>`).join("")}<a href="../narzedzia/"><small>Wszystkie narzędzia</small></a></nav>`;
const dalej = (nr, tytul, opis) => { const n = NARZEDZIA.find(x => x.nr === nr);
  return `<div class="dalej"><div><b>${esc(tytul)}</b><p>${esc(opis)}</p></div><a class="btn" href="../${n.sciezka}/">${n.nr}. ${esc(n.nazwa)} →</a></div>`; };

// ===== ikony =====
const IK = {
  cena: '<path d="M20 12 12 20 4 12V4h8z"/><circle cx="8.5" cy="8.5" r="1.5"/>',
  noc: '<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>',
  kal: '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  rabat: '<path d="m5 19 14-14"/><circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>',
  wykres: '<path d="M4 19V5M4 19h16"/><path d="m7 15 4-4 3 3 5-6"/>',
  weekend: '<path d="M3 18h18M5 18V9l7-5 7 5v9"/><path d="M10 18v-5h4v5"/>',
  rynek: '<circle cx="12" cy="10" r="3"/><path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/>',
  dom: '<path d="M4 20V10l8-6 8 6v10z"/><path d="M9 20v-6h6v6"/>',
  konk: '<circle cx="8" cy="9" r="3"/><circle cx="17" cy="10" r="2.5"/><path d="M2.5 20c.6-3.4 2.8-5.5 5.5-5.5s4.9 2.1 5.5 5.5M14 15.2c.9-.5 1.9-.7 3-.7 2.3 0 4 1.8 4.5 4.5"/>',
  gwiazda: '<path d="m12 3.5 2.6 5.3 5.9.9-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/>',
  hotel: '<path d="M4 21V5l8-2v18M12 21V9l8 2v10M7 8h2M7 12h2M7 16h2M15 13h2M15 17h2"/>',
  osoby: '<circle cx="9" cy="8" r="3"/><path d="M3 20c.5-3.5 3-6 6-6s5.5 2.5 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M15.5 14.3c2.6.1 4.6 2.4 5 5.7"/>',
  zarowka: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>'};
const ik = k => `<span class="ik"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${IK[k]}</svg></span>`;
// kafelki faktów: [{ik, t: etykieta, v: duża wartość, o: opis, ton: "ok" | "uw" | ""}]
const kafleFakty = w => `<div class="fk">${w.filter(Boolean).map(x => `<div class="fk-k${x.ton ? " " + x.ton : ""}">${ik(x.ik)}<small>${esc(x.t)}</small><b>${esc(x.v)}</b>${x.o ? `<p>${esc(x.o)}</p>` : ""}</div>`).join("")}</div>`;
// wyróżniona wskazówka: duża liczba + tytuł + opis
const wskazowka = (liczba, tytul, opis, ikona = "zarowka") => `<div class="wsk">${ik(ikona)}<div class="wsk-l">${esc(liczba)}</div><div><b>${esc(tytul)}</b><p>${esc(opis)}</p></div></div>`;
const kafelki = w => w.map(x => `<div class="w">${ik(x[0])}<div><b>${esc(x[1])}</b><p>${esc(x[2])}</p></div></div>`).join("");
const zakresy = ds => { const r = []; ds.forEach(d => { const l = r[r.length - 1]; if (l && roznicaDni(l[1], d) === 1) l[1] = d; else r.push([d, d]); });
  return r.map(([p, k]) => p === k ? dd(p) : `${dd(p)}–${dd(k)}`).join(", "); };
const dniOkresu = (od, doo) => { const w = []; for (let d = od; d <= doo; d = plusDni(d, 1)) w.push(d); return w; };

// ===== wykres cen dzień po dniu: oś Y w zł, oś X z datami, dni bez oferty jako szare pasy =====
// serie: [{nazwa, kolor, szer, kropki?, przer?, ceny: {dzień: cena}}]; pasmo: {dzień: [min, max]}; znaczniki: {dzień: opis}
// skoki ceny: dni, w których cena jest co najmniej o 30% wyższa od typowej ceny z 2 tygodni wokół (mediana), najwyżej `ile`, co najmniej 5 dni od siebie
function skokiCen(ceny, ile = 5){
  const d = Object.keys(ceny).filter(k => ceny[k] > 0).sort(), wyn = [];
  const kand = d.map(k => { const okno = d.filter(x => Math.abs(roznicaDni(k, x)) <= 7 && x !== k).map(x => ceny[x]); const m = med(okno);
    return m ? {d: k, cena: ceny[k], typowa: Math.round(m), r: pct(ceny[k], m)} : null; }).filter(x => x && x.r >= 30).sort((a, b) => b.r - a.r);
  for (const k of kand) { if (wyn.length >= ile) break; if (wyn.every(w => Math.abs(roznicaDni(w.d, k.d)) >= 5)) wyn.push(k); }
  return wyn.sort((a, b) => a.d < b.d ? -1 : 1);
}
// prawdopodobny powód skoku: święto, długi weekend, weekend; inaczej wydarzenie, którego jeszcze nie znamy
const powodSkoku = (d, r = 0) => { if (d.slice(5) === "12-31" || d.slice(5) === "12-30") return "Sylwester";
  if (SWIETA[d]) return SWIETA[d]; if (dlugiWeekend(d)) return `${dlugiWeekend(d)} (długi weekend)`;
  const we = [5, 6].includes(dt(d).getDay()) ? `przyjazd w ${dt(d).getDay() === 5 ? "piątek" : "sobotę"}` : null;
  return we && r < 60 ? we : we ? `${we}, ale to za duży skok jak na zwykły weekend: najpewniej wydarzenie w okolicy` : null; };
// dymek po najechaniu na dzień wykresu (jeden na stronę)
function dymekWykresu(){
  if (window.__dymek) return; window.__dymek = true;
  const tip = document.createElement("div"); tip.className = "ch-tip"; document.body.appendChild(tip);
  document.addEventListener("mousemove", e => { const r = e.target.closest && e.target.closest("[data-tip]");
    if (!r) { tip.style.display = "none"; return; }
    tip.innerHTML = r.dataset.tip; tip.style.display = "block";
    const w = tip.offsetWidth; tip.style.left = Math.min(window.innerWidth - w - 8, e.clientX + 14) + "px"; tip.style.top = (e.clientY + 14) + "px"; });
}
function wykresCen(dni, serie, opis, {pasmo = null, znaczniki = null, H = 270, opisDnia = null, skoki = null} = {}){
  const W = 900, L = 64, R = 14, T = 16, B = 46, n = dni.length;
  const vals = [...serie.flatMap(s => Object.values(s.ceny)), ...(pasmo ? Object.values(pasmo).flat() : [])].filter(v => v > 0);
  if (!vals.length) return "";
  let ymin = Math.min(...vals), ymax = Math.max(...vals);
  const krokY = [10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000].find(k => (ymax - ymin) / k <= 5) || 2000;
  ymin = Math.max(0, Math.floor(ymin * .97 / krokY) * krokY); ymax = Math.ceil(ymax * 1.02 / krokY) * krokY; if (ymax === ymin) ymax += krokY;
  const kol = (W - L - R) / n, x = i => L + kol * (i + .5), y = v => T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin));
  const siatka = []; for (let v = ymin; v <= ymax + .1; v += krokY) siatka.push(v);
  const tla = dni.map((d, i) => {
    const wd = dt(d).getDay(), bez = !(serie[0].ceny[d] > 0);
    if (bez) return `<rect x="${(L + kol * i).toFixed(1)}" y="${T}" width="${kol.toFixed(1)}" height="${H - T - B}" fill="url(#szare)"/>`;
    if (wd === 5 || wd === 6) return `<rect x="${(L + kol * i).toFixed(1)}" y="${T}" width="${kol.toFixed(1)}" height="${H - T - B}" fill="#FBF3E6"/>`;
    return "";
  }).join("");
  const zakr = []; dni.forEach((d, i) => { if (serie[0].ceny[d] > 0) return; const l = zakr[zakr.length - 1]; if (l && l[1] === i - 1) l[1] = i; else zakr.push([i, i]); });
  const podpZakr = zakr.filter(([a, b]) => (b - a + 1) * kol >= 110).map(([a, b]) =>
    `<text x="${(L + kol * (a + b + 1) / 2).toFixed(1)}" y="${T + 18}" text-anchor="middle" class="bez">${serie.length > 1 ? "Ty: " : ""}brak oferty</text>`).join("");
  const xs = dni.map((d, i) => i).filter(i => n <= 16 || (n <= 70 ? dt(dni[i]).getDay() === 1 : n <= 200 ? dt(dni[i]).getDate() === 1 || dt(dni[i]).getDate() === 15 : dt(dni[i]).getDate() === 1));
  const etykX = xs.map(i => { const d = dt(dni[i]);
    const t = n <= 16 ? `${WD[(d.getDay() + 6) % 7].toLowerCase()} ${d.getDate()}.${String(d.getMonth() + 1).padStart(2, "0")}` : n <= 70 ? `pn ${d.getDate()} ${MGS[d.getMonth()]}` : n <= 200 ? `${d.getDate()} ${MGS[d.getMonth()]}` : MGS[d.getMonth()];
    return `<line x1="${x(i).toFixed(1)}" x2="${x(i).toFixed(1)}" y1="${H - B}" y2="${H - B + 5}" stroke="#BBB"/><text x="${x(i).toFixed(1)}" y="${H - B + 19}" text-anchor="middle">${t}</text>`; }).join("");
  let pasmoSVG = "";
  if (pasmo) { let gora = [], dol = [], segs = [];
    dni.forEach((d, i) => { const p = pasmo[d]; if (p && p[0] > 0) { gora.push([x(i), y(p[1])]); dol.push([x(i), y(p[0])]); } else if (gora.length) { segs.push([gora, dol]); gora = []; dol = []; } });
    if (gora.length) segs.push([gora, dol]);
    pasmoSVG = segs.map(([g, dl]) => `<path d="M${g.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join("L")}L${dl.reverse().map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join("L")}Z" fill="#DC2626" fill-opacity=".08"/>`).join(""); }
  const znacz = znaczniki ? dni.map((d, i) => znaczniki[d] ? `<line x1="${x(i).toFixed(1)}" x2="${x(i).toFixed(1)}" y1="${T}" y2="${H - B}" stroke="#9B5DE5" stroke-width="1" stroke-dasharray="2 3"><title>${esc(dDl(d))}: ${esc(znaczniki[d])}</title></line>` : "").join("") : "";
  const linie = serie.map(s => {
    let p = "", on = false; dni.forEach((d, i) => { const v = s.ceny[d]; if (v > 0) { p += (on ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1); on = true; } else on = false; });
    const kropki = s.kropki && n <= 120 ? dni.map((d, i) => s.ceny[d] > 0 ? `<circle cx="${x(i).toFixed(1)}" cy="${y(s.ceny[d]).toFixed(1)}" r="2.4" fill="${s.kolor}"><title>${dDl(d)}: ${zl(s.ceny[d])} (${esc(s.nazwa)})</title></circle>` : "").join("") : "";
    return `<path d="${p}" fill="none" stroke="${s.kolor}" stroke-width="${s.szer || 2}" stroke-linejoin="round" stroke-linecap="round"${s.przer ? ' stroke-dasharray="5 4"' : ""}/>${kropki}`; }).join("");
  // najechanie myszą: data, dzień tygodnia, ceny wszystkich serii, święto i dodatkowy opis dnia
  dymekWykresu();
  const najazd = dni.map((d, i) => { const w = [`<b>${esc(dDl(d))} ${dt(d).getFullYear()}</b>`,
      ...serie.map(s => `${serie.length > 1 ? `<i style="background:${s.kolor}"></i>${esc(nazwaKr(s.nazwa))}: ` : ""}${s.ceny[d] > 0 ? zl(s.ceny[d]) : "brak oferty"}`),
      (znaczniki && znaczniki[d]) ? `<span class="sw">${esc(znaczniki[d])}</span>` : "", opisDnia ? opisDnia(d) || "" : ""].filter(Boolean).join("<br>");
    return `<rect x="${(L + kol * i).toFixed(1)}" y="${T}" width="${Math.max(kol, 1).toFixed(2)}" height="${H - T - B}" fill="transparent" data-tip="${esc(w)}"/>`; }).join("");
  // podpisy skoków ceny: data nad punktem
  const skokiSVG = (skoki || []).map(k => { const i = dni.indexOf(k.d); if (i < 0) return "";
    return `<circle cx="${x(i).toFixed(1)}" cy="${y(k.cena).toFixed(1)}" r="4" fill="#fff" stroke="#DC2626" stroke-width="2"/><text x="${x(i).toFixed(1)}" y="${(y(k.cena) - 9).toFixed(1)}" text-anchor="middle" class="skok">${dt(k.d).getDate()} ${MGS[dt(k.d).getMonth()]}</text>`; }).join("");
  return `<div class="chart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(opis)}">
    <defs><pattern id="szare" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#F4F3EF"/><rect width="3" height="8" fill="#E4E2DC"/></pattern></defs>
    ${tla}
    ${siatka.map(v => `<line x1="${L}" x2="${W - R}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}" stroke="#E9E7E2"/><text x="${L - 8}" y="${(y(v) + 4).toFixed(1)}" text-anchor="end">${Math.round(v).toLocaleString("pl-PL")} zł</text>`).join("")}
    <line x1="${L}" x2="${W - R}" y1="${H - B}" y2="${H - B}" stroke="#BBB"/>
    ${pasmoSVG}${znacz}${etykX}${podpZakr}${linie}${skokiSVG}${najazd}
    <text x="${W - R}" y="${H - 6}" text-anchor="end" class="os">dzień przyjazdu</text></svg></div>`;
}
const legWykresu = (serie, {zBez = true, pasmo = false, znaczniki = false} = {}) => `<div class="leg">${serie.map(s => `<span><span class="sw" style="background:${s.kolor}${s.przer ? ";background:repeating-linear-gradient(90deg," + s.kolor + " 0 5px,transparent 5px 9px)" : ""}"></span>${esc(s.nazwa)}</span>`).join("")}
  ${pasmo ? `<span><i style="background:rgba(220,38,38,.1)"></i>od najtańszego do najdroższego konkurenta</span>` : ""}
  ${znaczniki ? `<span><span class="sw" style="background:repeating-linear-gradient(90deg,#9B5DE5 0 2px,transparent 2px 5px);height:2px"></span>święto lub długi weekend</span>` : ""}
  <span><i style="background:#FBF3E6"></i>przyjazd w piątek lub sobotę</span>${zBez ? `<span><i style="background:repeating-linear-gradient(45deg,#F4F3EF,#F4F3EF 3px,#E4E2DC 3px,#E4E2DC 6px)"></i>brak oferty Twojego obiektu (zajęte albo zamknięte)</span>` : ""}</div>`;
// znaczniki świąt w okresie (tylko dni przyjazdu w długi weekend, każde święto raz)
function znacznikiSwiat(dni){ const o = {}, byly = new Set(); dni.forEach(d => { const s = dlugiWeekend(d); if (s && !byly.has(s + d.slice(0, 4))) { o[d] = s; byly.add(s + d.slice(0, 4)); } }); return o; }

// ===== histogram cen całego pobytu w miejscowości (oś Y: liczba obiektów; czarny słupek: Twój pobyt) =====
function histogram(r, pobyt, {W = 560, Hh = 150} = {}){
  const Hs = r.ceny.histogram, n = Hs.length, a = r.ceny.od, b = r.ceny.do, krok = (b - a) / n;
  const L = 34, T = 10, mxH = Math.max(...Hs, 1), bw = (W - L) / n;
  const krokY = [1, 2, 5, 10, 20, 25, 50, 100].find(k => mxH / k <= 4) || 100, gora = Math.ceil(mxH / krokY) * krokY;
  const yy = v => T + Hh - v / gora * Hh;
  const kosz = pobyt ? Math.max(0, Math.min(n - 1, Math.floor((pobyt - a) / krok))) : -1;
  const siatka = []; for (let v = 0; v <= gora; v += krokY) siatka.push(v);
  const ticki = [0, .5, 1].map(t => ({x: L + t * (W - L), v: a + t * (b - a)}));
  return `<div class="hist"><svg viewBox="0 0 ${W} ${Hh + T + 40}" role="img" aria-label="Rozkład cen wolnych obiektów">
    ${siatka.map(v => `<line x1="${L}" x2="${W}" y1="${yy(v).toFixed(1)}" y2="${yy(v).toFixed(1)}" stroke="#ECEAE5"/><text x="${L - 6}" y="${(yy(v) + 4).toFixed(1)}" text-anchor="end">${v}</text>`).join("")}
    ${Hs.map((v, i) => `<rect x="${(L + i * bw + 1).toFixed(1)}" y="${yy(v).toFixed(1)}" width="${Math.max(1, bw - 2).toFixed(1)}" height="${(v / gora * Hh).toFixed(1)}" rx="2" fill="${i === kosz ? "#0F1115" : "#F2C98A"}"><title>${zl(a + i * krok)}–${zl(a + (i + 1) * krok)}: ${v} ${obTxt(v)}</title></rect>`).join("")}
    ${ticki.map((t, i) => `<line x1="${t.x.toFixed(1)}" x2="${t.x.toFixed(1)}" y1="${T + Hh}" y2="${T + Hh + 5}" stroke="#BBB"/><text x="${t.x.toFixed(1)}" y="${T + Hh + 19}" text-anchor="${i === 0 ? "start" : i === 2 ? "end" : "middle"}">${zl(t.v)}${i === 2 ? "+" : ""}</text>`).join("")}
    ${kosz >= 0 ? `<text x="${(L + kosz * bw + bw / 2).toFixed(1)}" y="${Math.max(10, yy(Hs[kosz]) - 6).toFixed(1)}" font-size="12" font-weight="700" text-anchor="middle" style="fill:#0F1115">Ty</text>` : ""}
    <text x="${L}" y="${T + Hh + 36}" class="os">cena całego pobytu</text><text x="2" y="${T + 2}" class="os" style="dominant-baseline:hanging">liczba obiektów</text></svg></div>`;
}
// odsetek wolnych obiektów tańszych od podanej ceny pobytu (z histogramu)
function tanszychProc(r, cena){ const Hs = r.ceny.histogram, a = r.ceny.od, krok = (r.ceny.do - a) / Hs.length, tot = Hs.reduce((x, y) => x + y, 0);
  const k = Math.max(0, Math.min(Hs.length - 1, Math.floor((cena - a) / krok)));
  return Math.round(100 * (Hs.slice(0, k).reduce((x, y) => x + y, 0) + Hs[k] / 2) / (tot || 1)); }

// ===== profil obiektu i podobieństwo konkurenta =====
// Wagi (7.12.2026, po teście na Jastarni): położenie 25, lokal 20, cena tego samego pobytu 20, ocena 15, udogodnienia 12,
// zasady 8. Cena weszła do podobieństwa, bo bez niej apartament za 13 tys. zł wychodził „bezpośrednim konkurentem” obiektu
// za 6,5 tys. Odległość: 0 przy 1,5 km (miejscowość wypoczynkowa jest mała). Brakujące grupy pomijamy (wagi się przeskalowują).
const UDOG_NAZWY = {klimatyzacja: "Klimatyzacja", parking: "Parking", basen: "Basen", zmywarka: "Zmywarka", pralka: "Pralka",
  balkon: "Balkon lub taras", morze: "Widok na morze", plac: "Plac zabaw"};
const CALY_LOKAL = ["apartament", "studio", "dom"];
const TYP_TXT = {apartament: "apartament", studio: "studio", dom: "dom", pokoj: "pokój", hotel: "hotel", kemping: "przyczepa lub kemping"};
// przyczepy, domki kempingowe i namioty Booking.com opisuje jak domy, więc rozpoznajemy je po nazwie
const typObiektu = o => /przyczep|kemping|camping|camper|glamp|namiot|holiday park/i.test(o.nazwa || "") ? "kemping" : o.typ;
// hotel jako klient: inne hotele są jego konkurentami (nie punktem odniesienia), liczy się standard (gwiazdki),
// a gość wybiera hotel w całej miejscowości, więc odległość waży mniej (0 punktów dopiero przy 4 km zamiast 1,5 km)
const jestHotelem = o => typObiektu(o) === "hotel";
const odniesienie = (ja, o) => jestHotelem(o) && !(ja && ja.typ === "hotel");
function podobienstwo(ja, o){
  const g = [], pw = [], typ = typObiektu(o), hotelJa = ja.typ === "hotel";
  if (o.km != null) { g.push([hotelJa ? 15 : 25, Math.max(0, 1 - o.km / (hotelJa ? 4 : 1.5))]); pw.push(kmTxt(o.km)); }
  if (ja.gwiazdki || (hotelJa && o.gwiazdki)) { g.push([15, ja.gwiazdki && o.gwiazdki ? Math.max(0, 1 - Math.abs(ja.gwiazdki - o.gwiazdki) / 2) : .2]);
    if (o.gwiazdki) pw.push(`${o.gwiazdki}★`); }
  const lok = [];
  if (ja.typ && typ) lok.push([.4, ja.typ === typ ? 1 : CALY_LOKAL.includes(ja.typ) && CALY_LOKAL.includes(typ) ? .6 : 0]);
  if (ja.m2 && o.m2) lok.push([.4, Math.max(0, 1 - 1.5 * Math.abs(ja.m2 - o.m2) / Math.max(ja.m2, o.m2))]);
  if (ja.sypialni != null && o.sypialni != null) lok.push([.2, ja.sypialni === o.sypialni ? 1 : .4]);
  if (lok.length) { const w = lok.reduce((a, x) => a + x[0], 0); g.push([20, lok.reduce((a, x) => a + x[0] * x[1], 0) / w]);
    pw.push([typ ? TYP_TXT[typ] : "", o.m2 ? `${o.m2} m²` : ""].filter(Boolean).join(" ")); }
  const cena = o.cena_pobyt || o.cena;
  if (ja.cena && cena) g.push([20, Math.max(0, 1 - Math.abs(Math.log(cena / ja.cena)) / Math.log(1.8))]);
  if (ja.ocena && o.ocena) { g.push([15, Math.max(0, 1 - Math.abs(ja.ocena - o.ocena) / 2)]); pw.push(`ocena ${ocTxt(o.ocena)}`); }
  if (ja.udog && o.udog) { const k = Object.keys(UDOG_NAZWY); g.push([12, k.filter(x => !!ja.udog[x] === !!o.udog[x]).length / k.length]); }
  const zas = [];
  if (ja.min && o.min) zas.push([.6, 1 - Math.abs(ja.min - o.min) / Math.max(ja.min, o.min)]);
  if (ja.odwolanie != null && o.odwolanie != null) zas.push([.4, ja.odwolanie === o.odwolanie ? 1 : 0]);
  if (zas.length) { const w = zas.reduce((a, x) => a + x[0], 0); g.push([8, zas.reduce((a, x) => a + x[0] * x[1], 0) / w]); }
  const W = g.reduce((a, x) => a + x[0], 0);
  const wynik = W ? Math.round(100 * g.reduce((a, x) => a + x[0] * x[1], 0) / W) : null;
  const klasa = odniesienie(ja, o) ? "punkt odniesienia" : wynik == null ? "" : wynik >= 70 ? "bezpośredni konkurent" : wynik >= 50 ? "pośredni konkurent" : "mało podobny";
  return {wynik, klasa, powody: pw.filter(Boolean).slice(0, 3)};
}
// powody podobieństwa w zdaniu (dla kart konkurentów)
function powodyTxt(ja, o){
  const p = [];
  if (o.km != null && o.km <= .5) p.push(`blisko (${kmTxt(o.km)})`);
  if (ja.typ && typObiektu(o) === ja.typ) p.push(`też ${TYP_TXT[ja.typ]}`);
  if (ja.gwiazdki && o.gwiazdki === ja.gwiazdki) p.push(`też ${o.gwiazdki}★`);
  if (ja.m2 && o.m2 && Math.abs(ja.m2 - o.m2) / ja.m2 <= .2) p.push(`podobny metraż (${o.m2} m²)`);
  if (ja.ocena && o.ocena && Math.abs(ja.ocena - o.ocena) <= .3) p.push(`podobna ocena (${ocTxt(o.ocena)})`);
  if (ja.cena && o.cena_pobyt && Math.abs(o.cena_pobyt / ja.cena - 1) <= .2) p.push("podobna cena");
  return p.slice(0, 3);
}
const najczestszy = a => { const c = {}; a.forEach(x => c[x] = (c[x] || 0) + 1); const e = Object.entries(c).sort((p, q) => q[1] - p[1]); return e.length ? +e[0][0] : null; };
// profil: {typ, m2, sypialni, ocena, udog, zwierzeta, min, odwolanie, km}
function profilZ({pobyt = {}, etykieta = {}, profil = {}, dni = [], km = null, typ = null, nazwa = ""}){
  return {km, gwiazdki: etykieta.gwiazdki || profil.gwiazdki || null,
    typ: typ || etykieta.typ || (/\b(hotel|resort|spa|mgallery|hilton|sheraton|marriott|radisson|novotel|ibis|mercure|sofitel)\b/i.test(nazwaKr(nazwa || etykieta.nazwa || "")) ? "hotel" : "apartament"), m2: pobyt.m2 || etykieta.m2 || null, sypialni: pobyt.sypialni ?? etykieta.sypialni ?? null,
    ocena: profil.ocena || etykieta.ocena || null, udog: profil.udog || pobyt.udog ? {...(profil.udog || {}), ...(pobyt.udog || {})} : null,
    zwierzeta: (profil.zasady || {}).zwierzeta ?? null, min: najczestszy(dni.filter(x => x.cena).map(x => x.min)), odwolanie: pobyt.odwolanie ?? null,
    cena: pobyt.razem || null};
}
// przewagi w udogodnieniach: ma = konkurent ma, a Ty nie; nie = Ty masz, a konkurent nie (nazwy z UDOG_NAZWY)
const przewagi = (ma, nie, kto = "Ich") => [ma.length ? `<span class="prz minus"><small>${kto} przewaga</small>${ma.map(x => `<i>${esc(x)}</i>`).join("")}</span>` : "",
  nie.length ? `<span class="prz plus"><small>Twoja przewaga</small>${nie.map(x => `<i>${esc(x)}</i>`).join("")}</span>` : ""].join("");
const etykietyHTML = o => [o.zostalo ? `<span class="et pilne">${o.zostalo_cena ? `Tylko ${o.zostalo} w tej cenie` : `Zostało: ${o.zostalo}`}</span>` : "", o.preferowany ? `<span class="et">${o.preferowany}</span>` : "",
  o.mobilna ? `<span class="et">Cena mobilna</span>` : "", o.darmowe_odwolanie ? `<span class="et">Darmowe odwołanie</span>` : ""].join("");
const odl = (a, b) => { const q = Math.PI / 180, x = (b.lon - a.lon) * q * Math.cos((a.lat + b.lat) * q / 2), y = (b.lat - a.lat) * q; return Math.round(6371 * Math.hypot(x, y) * 100) / 100; };

// ===== dane wspólne: kalendarz sezonu, termin odniesienia, konkurenci zapisani w narzędziu 2 =====
// kalendarz na 12 miesięcy od dziś (albo od 1 kwietnia sezonu, jeśli jest bliżej) — 12 zapytań na ogłoszenie, pamięć 6 h
const okresRoku = () => ({od: DZIS, do: plusDni(DZIS, 364)});
const okresSezonu = () => ({od: `${ROK}-04-25`, do: `${ROK}-09-30`});
// termin odniesienia: połowa lipca, jeśli wtedy masz ofertę; inaczej najbliższy dzień z ofertą w lipcu–sierpniu, potem w sezonie
function terminOdniesienia(dni){
  const z = dni.filter(x => x.cena && x.min), cel = TERMINY(ROK)[2].d;
  if (!z.length) return null;
  const wLecie = z.filter(x => x.d >= `${ROK}-07-01` && x.d <= `${ROK}-08-31`), pula = wLecie.length ? wLecie : z;
  const t = pula.reduce((p, q) => Math.abs(roznicaDni(cel, q.d)) < Math.abs(roznicaDni(cel, p.d)) ? q : p);
  return {przyjazd: t.d, noce: t.min};
}
const kluczKonk = ob => "sp_konk_" + ob.id;
// konkurenci wybrani w narzędziu 2: [{id, nazwa, zdjecie, km, lat, lon, typ, m2, ocena, opinii, ...}], hotel odniesienia osobno
const konkurenciZapisani = ob => { const ids = czytaj(kluczKonk(ob), null), info = czytaj(kluczKonk(ob) + "_info", {});
  return ids ? ids.map(id => info[id] || {id, nazwa: id}).filter(o => !toMoje(ob, o)) : null; };
const hotelZapisany = ob => czytaj("sp_hotel_" + ob.id, null);
function zapiszKonkurentow(ob, lista, hotel){
  const info = czytaj(kluczKonk(ob) + "_info", {}); lista.forEach(o => info[o.id] = o);
  zapisz(kluczKonk(ob), lista.map(o => o.id)); zapisz(kluczKonk(ob) + "_info", info);
  if (hotel !== undefined) zapisz("sp_hotel_" + ob.id, hotel);
}
// automatyczny wybór (gdy klient nie przeszedł narzędzia 2): kandydaci z wyszukiwarki, podobieństwo, 5 najlepszych z tej samej półki cenowej
async function kandydaciOcenieni(ob, termin, ja){
  const j = await api("/szybko/kandydaci", {miasto_id: ob.miasto_id, przyjazd: termin.przyjazd, noce: termin.noce, lat: ob.lat, lon: ob.lon});
  const moje = ob.id.split(",");
  const etykieta = j.obiekty.find(o => moje.includes(o.id)) || null;
  const lista = j.obiekty.filter(o => !moje.includes(o.id) && !siostra(ob, o)).map(o => ({...o, pod: podobienstwo(ja, o)}));
  const polka = o => !ja.cena || !o.cena_pobyt || (o.cena_pobyt >= ja.cena / 2 && o.cena_pobyt <= ja.cena * 2);
  lista.forEach(o => { if (o.cena_pobyt && !polka(o)) o.innaPolka = true; });
  lista.sort((a, b) => (b.pod.wynik ?? -1) - (a.pod.wynik ?? -1));
  // hotel odniesienia: duży hotel w okolicy (do 5 km) z największą liczbą opinii
  const hotele = ja.typ === "hotel" ? [] : lista.filter(o => o.typ === "hotel" && (o.km == null || o.km <= 5)).sort((a, b) => (b.opinii || 0) - (a.opinii || 0));
  return {wolnych: j.wolnych, etykieta, lista, hotel: hotele[0] || null, polka, ja};
}
const domyslni = (k, ile = 5) => k.lista.filter(o => o.cena_pobyt && !odniesienie(k.ja, o) && !o.innaPolka).slice(0, ile);
const doZapisu = o => ({id: o.id, nazwa: nazwaKr(o.nazwa), zdjecie: o.zdjecie, km: o.km, lat: o.lat, lon: o.lon, typ: o.typ, m2: o.m2, sypialni: o.sypialni,
  ocena: o.ocena, opinii: o.opinii, pod: o.pod, gwiazdki: o.gwiazdki, preferowany: o.preferowany, mobilna: o.mobilna, darmowe_odwolanie: o.darmowe_odwolanie, uklad: o.uklad});

// ===== opinie gości (karta) =====
const slowoOceny = v => v >= 9 ? "Znakomity" : v >= 8 ? "Bardzo dobry" : v >= 7 ? "Dobry" : "Przeciętny";
function kartaOpinii(j, ob){
  if (!j || !j.ocena) return "";
  const plus = j.najnowsze.filter(x => x.plusy && x.plusy.length > 12).slice(0, 3), minus = j.najnowsze.filter(x => x.minusy && x.minusy.length > 12).slice(0, 3);
  const kat = [...j.kategorie].sort((a, b) => b.ocena - a.ocena);
  const opn = x => `<div class="op"><div class="op-g"><span class="nota mala">${ocTxt(x.ocena)}</span><small>${dataPL(x.data)}${x.pobyt ? ` · ${nocTxt(x.pobyt)}` : ""}</small></div>`;
  return `<div class="card"><h2>${ik("gwiazda")} Opinie gości</h2>
    <p class="sub">Ocena z Booking.com${ob.ogloszenia > 1 ? " (średnia z ogłoszeń, ważona liczbą opinii)" : ""} i najnowsze komentarze, bez imion gości. Pełną analizę opinii Twoich i konkurencji przygotujemy w narzędziu „Opinie gości”.</p>
    <div class="opinie"><div><div class="ocena-duza"><span class="nota duza">${ocTxt(j.ocena)}</span><div><b>${slowoOceny(j.ocena)}</b><small>${j.opinii} ${opTxt(j.opinii)}</small></div></div>
      <div class="kat">${kat.map(k => `<div><span>${esc(k.nazwa)}</span><i><b style="width:${k.ocena * 10}%"></b></i><em>${ocTxt(k.ocena)}</em></div>`).join("")}</div></div>
      <div><h4 class="plus">Co chwalą</h4>${plus.length ? plus.map(x => opn(x) + `<p>${esc(x.plusy)}</p></div>`).join("") : `<p class="hint">Brak nowych komentarzy z zaletami.</p>`}</div>
      <div><h4 class="minus">Na co zwracają uwagę</h4>${minus.length ? minus.map(x => opn(x) + `<p>${esc(x.minusy)}</p></div>`).join("") : `<p class="hint">W najnowszych opiniach goście nie wskazali wad.</p>`}</div></div></div>`;
}

// ===== postęp =====
function postep(tytul, kroki){
  $("prog").hidden = false; $("prog").innerHTML = `<h2>${esc(tytul)}</h2><ol>${kroki.map((k, i) => `<li id="pk${i}"${i === 0 ? ' class="now"' : ""}>${esc(k)}</li>`).join("")}</ol>`;
  return i => { for (let k = 0; k < kroki.length; k++) { const el = $("pk" + k); if (el) el.className = k < i ? "done" : k === i ? "now" : ""; } };
}

// ===== pomocnicze do wielu obiektów =====
// wykonuje fn dla każdego elementu, najwyżej n naraz (limit zapytań na sekundę w RapidAPI)
async function poKolei(lista, n, fn){ const wyn = new Array(lista.length); let i = 0;
  await Promise.all(Array.from({length: Math.min(n, lista.length)}, async () => { while (i < lista.length) { const k = i++; wyn[k] = await fn(lista[k], k); } }));
  return wyn; }
const percentyl = (a, p) => { const v = a.filter(x => x > 0).sort((x, y) => x - y); if (!v.length) return null; const k = (v.length - 1) * p, f = Math.floor(k); return v[f] + (v[Math.min(f + 1, v.length - 1)] - v[f]) * (k - f); };
const PAL = ["#E0892B", "#3E7CB1", "#2E9E6B", "#9B5DE5", "#C2410C", "#0E7490", "#B45309", "#6B7280", "#BE185D", "#4D7C0F"];
// lista konkurentów do narzędzi 3 i 4: zapisani w narzędziu 2, a jeśli ich nie ma, wybrani automatycznie
async function konkurenciDoAnalizy(ob, dniJa, pobytJa, profilJa){
  let lista = konkurenciZapisani(ob), hotel = hotelZapisany(ob), auto = false;
  if (!lista || !lista.length) {
    const termin = terminOdniesienia(dniJa) || {przyjazd: TERMINY(ROK)[2].d, noce: 7};
    const ja = profilZ({pobyt: pobytJa || {}, etykieta: ob.ety || {}, profil: profilJa || {}, dni: dniJa, nazwa: ob.nazwa});
    const k = await kandydaciOcenieni(ob, termin, ja);
    lista = domyslni(k).map(doZapisu); hotel = k.hotel ? doZapisu(k.hotel) : null; auto = true;
    zapiszKonkurentow(ob, lista, hotel);
  }
  return {lista: lista.slice(0, 10), hotel, auto};
}
// konkurenci jako kafelki ze zdjęciem; opisy: {id: {txt, kl}} (np. różnica cen), kl = "drozej" | "taniej" | ""
const pasekKonkurentow = (lista, hotel, auto, opisy = {}) => { const kafel = (o, h) => { const op = opisy[o.id];
    return `<div class="kk${h ? " hotel" : ""}">${o.zdjecie ? `<img src="${esc(o.zdjecie)}" alt="" loading="lazy">` : `<span class="brakfoto"></span>`}<div>
      <small>${h ? "hotel · punkt odniesienia" : o.pod && o.pod.wynik != null ? `${o.pod.wynik}% podobny` : o.km != null ? `${kmTxt(o.km)} od Ciebie` : "konkurent"}</small>
      <b title="${esc(nazwaKr(o.nazwa))}">${esc(nazwaKr(o.nazwa))}</b>${op ? `<span class="kk-op ${op.kl || ""}">${esc(op.txt)}</span>` : ""}</div></div>`; };
  return `<div class="konk-pasek"><div class="kp-nag"><b>${auto ? "Konkurenci wybrani automatycznie" : "Twoi konkurenci"} (${lista.length})</b><a class="btn btn-ghost-dark" href="../konkurencja/">Zmień konkurentów</a></div>
    <div class="kk-lista">${lista.map(o => kafel(o, false)).join("")}${hotel ? kafel(hotel, true) : ""}</div></div>`; };

// poziomy cennika: ceny, które trzymają się co najmniej 7 dni (cena dnia to średnia nocy przy minimalnym pobycie,
// więc na przełomach poziomów pojawiają się ceny pośrednie: tych nie liczymy jako osobnych poziomów)
function poziomyCen(z){
  const c = {}; z.forEach(x => c[x.cena] = (c[x.cena] || 0) + 1);
  const poz = Object.entries(c).filter(([, n]) => n >= 7).map(([v, n]) => ({v: +v, n})).sort((a, b) => a.v - b.v);
  const pokrycie = poz.reduce((a, x) => a + x.n, 0) / (z.length || 1);
  let zmian = 0; for (let i = 1; i < z.length; i++) if (z[i].cena !== z[i - 1].cena) zmian++;
  return {poz, pokrycie, roznych: Object.keys(c).length, zmian};
}
const miesiaceTxt = ms => { const n = ms.map(m => wMies(m).replace(/^we? /, "")); const t = n.length <= 1 ? n.join("") : n.slice(0, -1).join(", ") + " i " + n[n.length - 1]; return (ms[0] === 8 ? "we " : "w ") + t; };

// Kalendarz obiektu dla dowolnego okresu: pośrednik (darmowy plan Cloudflare) może wykonać najwyżej 50 zapytań
// zewnętrznych na jedno wywołanie, więc dłuższy okres dzielimy na kawałki po 2 miesiące i sklejamy.
async function kalendarz(id, od, doo){
  // kawałki = po 2 pełne miesiące kalendarzowe (pośrednik pyta API o pełne miesiące, więc tak samo dzielimy tu)
  const kaw = []; for (let a = od; a <= doo; ) { const d = dt(a), kon = iso(new Date(d.getFullYear(), d.getMonth() + 2, 0)); kaw.push([a, kon < doo ? kon : doo]); a = plusDni(kon, 1); }
  const cz = await poKolei(kaw, 2, ([a, z]) => api("/szybko", {id, od: a, do: z}));
  const vat = (cz.find(x => x.vat) || {}).vat || null;
  // każdy kawałek ma własną stawkę VAT z pierwszego terminu z ofertą; ujednolicamy do jednej
  const dni = cz.flatMap(x => x.dni.map(d => d.cena && vat && !x.vat ? {...d, cena_cennik: d.cena, cena: Math.round(d.cena * (1 + vat))} : d));
  return {id, od, do: doo, dni, vat, narzut: (cz.find(x => x.narzut) || {}).narzut || null, czas: cz[0].czas};
}
