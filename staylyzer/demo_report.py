#!/usr/bin/env python3
"""Makieta raportu po pierwszym skanie: buduje docs/demo.html z prawdziwych danych (docs/data.json).

To prototyp raportu, który klient dostałby po pierwszym skanie: twój obiekt + 2 bezpośredni konkurenci.
Uruchomienie:  python -m staylyzer.demo_report
"""
import collections
import datetime as dt
import json
import os
import statistics as st

from .collector import ROOT

SRC = os.path.join(ROOT, "docs", "data.json")
OUT = os.path.join(ROOT, "docs", "demo.html")
OWN_KEY = "g815488-d15847702"
COMP = [("g815488-d26578160", "Wydma Las"), ("g815488-d23791593", "Blue Apart")]
# szacunek liczby jednostek z testu liczby pokoi (arkusz, wiele terminów): Blue Apart maks. 7, Wydma Las dobiła do limitu testu (8)
SCALE = {"g815488-d23791593": "ok. 7", "g815488-d26578160": "co najmniej 8"}
NIGHTS = [1, 2, 3, 7, 14]
MONTHS = ["2027-04", "2027-05", "2027-06", "2027-07", "2027-08", "2027-09", "2027-10"]


def monday(c):
    x = dt.date.fromisoformat(c)
    return str(x - dt.timedelta(days=x.weekday()))


def main():
    d = json.load(open(SRC, encoding="utf-8"))
    F = d["fields"]
    key_of = {i: p["key"] for i, p in enumerate(d["properties"])}
    rows = []
    for r in d["latest"]:
        x = dict(zip(F, r))
        x["key"] = key_of[x["prop"]]
        rows.append(x)
    keys = [OWN_KEY] + [k for k, _ in COMP]
    names = {OWN_KEY: "Ty: mikroKlimat II", **dict(COMP)}

    def get(k, n, a=2):
        return {r["check_in"]: r["best"] for r in rows
                if r["key"] == k and r["nights"] == n and r["adults"] == a and r["status"] == "ok"}

    def vis(k, n, a=2):
        rr = [r for r in rows if r["key"] == k and r["nights"] == n and r["adults"] == a]
        return [sum(r["status"] == "ok" for r in rr), len(rr)]

    # --- ceny tygodniowe (pobyt 7 nocy, 2 osoby, EUR za noc)
    weekly = {}
    for k in keys:
        m = collections.defaultdict(list)
        for c, v in get(k, 7).items():
            m[monday(c)].append(v)
        weekly[k] = {w: round(st.mean(v), 1) for w, v in m.items()}
    weeks = sorted({w for k in keys for w in weekly[k]})
    both = [w for w in weekly[OWN_KEY] if all(w in weekly[k] for k, _ in COMP)]
    ratio = [weekly[OWN_KEY][w] / st.mean([weekly[k][w] for k, _ in COMP]) for w in both]

    # --- średnie miesięczne
    monthly = {}
    for k in keys:
        m = collections.defaultdict(list)
        for c, v in get(k, 7).items():
            m[c[:7]].append(v)
        monthly[k] = {mm: round(st.mean(v)) for mm, v in m.items()}

    def comp_mean(mm):
        vals = [monthly[k][mm] for k, _ in COMP if mm in monthly[k]]
        return st.mean(vals) if vals else None

    prem = {mm: monthly[OWN_KEY][mm] / comp_mean(mm) - 1 for mm in MONTHS
            if mm in monthly[OWN_KEY] and comp_mean(mm)}
    shoulder = [prem[m] for m in ("2027-05", "2027-06", "2027-09") if m in prem]
    peak = [prem[m] for m in ("2027-07", "2027-08") if m in prem]
    idx = {k: monthly[k]["2027-07"] / monthly[k]["2027-05"] for k in keys
           if "2027-07" in monthly[k] and "2027-05" in monthly[k]}

    # --- widoczność wg długości pobytu
    visib = {k: {n: vis(k, n) for n in NIGHTS} for k in keys}

    # --- rabat za długość pobytu (te same daty, względem 3 nocy)
    los = {}
    for k in keys:
        base = get(k, 3)
        for n in (7, 14):
            o = get(k, n)
            cm = [c for c in o if c in base]
            if cm:
                los[f"{k}|{n}"] = [round(100 * (st.mean(o[c] / base[c] for c in cm) - 1)), len(cm)]

    # --- minimalny pobyt: terminy, gdzie 7 nocy ma ofertę, a 3 noce nie
    def status(k, n, a=2):
        return {r["check_in"]: r["status"] for r in rows if r["key"] == k and r["nights"] == n and r["adults"] == a}

    s7, s3 = status(OWN_KEY, 7), status(OWN_KEY, 3)
    pair = [c for c in s7 if c in s3]
    gap3 = [c for c in pair if s7[c] == "ok" and s3[c] == "empty"]

    med7 = {k: round(st.median(get(k, 7).values())) for k in keys if get(k, 7)}
    out = dict(
        generated=d["generated"], fx=d["fx"]["eur_pln"], names=names, keys=keys, own=OWN_KEY,
        comp=[k for k, _ in COMP], scale=SCALE, weeks=weeks, weekly=weekly, monthly=monthly,
        months=MONTHS, prem=prem, idx=idx, visib=visib, los=los, med7=med7,
        ratio=dict(median=st.median(ratio) if ratio else None, n=len(ratio)),
        shoulder=[min(shoulder), max(shoulder)] if shoulder else None,
        peak=[min(peak), max(peak)] if peak else None,
        gap3=dict(n=len(gap3), of=len(pair)),
        reached_competitors_active=sum(p["status"] == "active" for p in d["properties"]) - 1,
        dormant=sum(p["status"] == "dormant" for p in d["properties"]),
        total_props=len(d["properties"]),
        extra=[p["name"] for p in d["properties"]
               if p["status"] == "active" and p["key"] not in keys and p.get("role") != "own"],
    )
    html = TEMPLATE.replace("__DATA__", json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"docs/demo.html: {os.path.getsize(OUT) // 1024} KB, tygodni {len(weeks)}, wspólnych {len(both)}")


TEMPLATE = r'''<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Raport konkurencji (makieta): StayLyzer</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
:root{color-scheme:light;--bg:#f4f5f7;--surface:#fff;--ink:#17191c;--ink2:#4a525c;--grid:#e1e4e8;--axis:#b4bac2;--accent:#1a5fc2;--onacc:#fff;--soft:#eaf2fc;--good:#0a7a1c;--warn:#8f5200;--crit:#b3231f;--s1:#1a5fc2;--s2:#c4560f;--s3:#0b7a62;--lock:#eef0f3;--font:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#0f1114;--surface:#191b1f;--ink:#eceef1;--ink2:#b4bcc7;--grid:#2b2f35;--axis:#4a5058;--accent:#5aa6f7;--onacc:#0b0b0b;--soft:#1b2a3d;--good:#5fd062;--warn:#eab04f;--crit:#f27b7c;--s1:#5aa6f7;--s2:#f08a4b;--s3:#3dc9a5;--lock:#23262c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 var(--font)}
header{background:linear-gradient(#46526f,#6a7590);color:#fff}
header .in{max-width:940px;margin:0 auto;padding:12px 18px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.logo{font-weight:800;font-size:22px}.logo span{color:#f4c761}
.demo{font-size:12.5px;font-weight:700;background:#f4c761;color:#2a2200;padding:3px 10px;border-radius:12px}
main{max-width:940px;margin:0 auto;padding:0 18px 60px}
.steps{display:flex;gap:6px;flex-wrap:wrap;margin:18px 0 4px;padding:0;list-style:none;font-size:13.5px}
.steps li{background:var(--surface);border:1px solid var(--grid);border-radius:14px;padding:3px 12px}
.steps li.on{background:var(--accent);border-color:var(--accent);color:var(--onacc);font-weight:700}
h1{font-size:clamp(24px,5vw,34px);line-height:1.2;margin:14px 0 6px}
.meta{color:var(--ink2);font-size:14px;margin:0 0 16px}
.card{background:var(--surface);border:1px solid var(--grid);border-radius:6px;padding:18px 20px;margin:0 0 16px}
.card h2{font-size:19px;margin:0 0 4px}.card p.sub{margin:0 0 12px;color:var(--ink2);font-size:14.5px}
.verdict{border-left:6px solid var(--accent)}.verdict p{margin:0;font-size:18px;font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:16px 0}
.kpi{background:var(--surface);border:1px solid var(--grid);border-radius:6px;padding:14px 16px}
.kpi b{display:block;font-size:28px;line-height:1.15}.kpi span{display:block;color:var(--ink2);font-size:14px;margin-top:6px}
.kpi.bad b{color:var(--crit)}.kpi.warn b{color:var(--warn)}
.ctl{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:0 0 10px;font-size:14px;color:var(--ink2)}
select{font:inherit;padding:5px 9px;border:1px solid var(--axis);border-radius:4px;background:var(--surface);color:var(--ink)}
.chartbox{position:relative;height:300px}
.legend{display:flex;gap:6px 16px;flex-wrap:wrap;font-size:13.5px;margin:0 0 8px}.legend i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.rec{border-top:1px solid var(--grid);padding:14px 0}.rec:first-of-type{border-top:0}
.rec h3{font-size:17px;margin:0 0 6px;display:flex;gap:8px;align-items:flex-start}.rec .n{flex:none;width:26px;height:26px;border-radius:50%;background:var(--accent);color:var(--onacc);display:grid;place-items:center;font-size:14px;font-weight:700}
.rec p{margin:4px 0;font-size:15px}.rec .ev{color:var(--ink2)}.rec .do{font-weight:600}
.tag{display:inline-block;font-size:12.5px;padding:1px 9px;border-radius:10px;background:var(--soft);color:var(--accent);font-weight:600;margin-right:6px}
.tag.low{background:transparent;border:1px solid var(--axis);color:var(--ink2)}
.cmp{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
.cc{border:1px solid var(--grid);border-radius:6px;padding:12px 14px}.cc h3{margin:0 0 6px;font-size:16.5px}
.cc dl{display:grid;grid-template-columns:1fr auto;gap:3px 10px;margin:0;font-size:14.5px}.cc dt{color:var(--ink2)}.cc dd{margin:0;font-weight:600;text-align:right}
.locks{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}
.lock{position:relative;border:1px dashed var(--axis);border-radius:6px;padding:14px;background:var(--lock);overflow:hidden;min-height:128px}
.lock .blur{filter:blur(4px);opacity:.75;user-select:none}.lock .blur b{display:block;font-size:22px}
.lock .tit{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;gap:4px;padding:14px;background:linear-gradient(90deg,var(--lock) 55%,transparent)}
.lock .tit strong{font-size:15px}.lock .tit span{font-size:13px;color:var(--ink2)}
.cta{text-align:center;padding:22px}.cta h2{font-size:21px}.cta button{font:700 16px var(--font);background:var(--accent);color:var(--onacc);border:0;border-radius:4px;padding:12px 22px;cursor:pointer}
.note{font-size:13.5px;color:var(--ink2)}
details summary{cursor:pointer;font-weight:600}
</style>
</head>
<body>
<header><div class="in"><div class="logo">Stay<span>Lyzer</span></div><span class="demo">MAKIETA na prawdziwych danych</span></div></header>
<main>
<ul class="steps"><li>1 Obiekt ✓</li><li>2 Okres ✓</li><li>3 Konkurenci ✓</li><li class="on">4 Raport</li></ul>
<h1 id="h1"></h1>
<p class="meta" id="meta"></p>
<div class="card verdict"><p id="verdict"></p></div>
<div class="kpis" id="kpis"></div>

<div class="card"><h2>Cena na tle konkurencji</h2>
<p class="sub">Średnia cena za noc przy pobycie 7 nocy dla 2 osób, wg tygodnia przyjazdu. Ty oraz 2 bezpośredni konkurenci.</p>
<div class="ctl"><label>Waluta <select id="cur"><option value="PLN">PLN</option><option value="EUR">EUR</option></select></label></div>
<div class="legend" id="lg1"></div><div class="chartbox"><canvas id="c1" role="img" aria-label="Cena za noc w tygodniach sezonu: ty i dwóch konkurentów"></canvas></div>
<details class="note"><summary>Tabela: średnia miesięczna cena za noc (7 nocy)</summary><div id="tb" style="overflow:auto"></div></details></div>

<div class="card"><h2>Czy gość w ogóle Cię widzi?</h2>
<p class="sub">Udział sprawdzonych terminów, w których obiekt ma jakąkolwiek ofertę, zależnie od długości pobytu (2 osoby). Brak oferty to wyprzedanie albo restrykcja (np. minimalny pobyt).</p>
<div class="legend" id="lg2"></div><div class="chartbox" style="height:260px"><canvas id="c2" role="img" aria-label="Udział terminów z ofertą wg długości pobytu"></canvas></div></div>

<div class="card"><h2>Zalecenia</h2><p class="sub">Wnioski wynikają z danych z tego skanu. Przy każdym podajemy, na czym się opierają i jak pewne są.</p><div id="recs"></div></div>

<div class="card"><h2>Twoi konkurenci w skrócie</h2><div class="cmp" id="cmp"></div></div>

<div class="card"><h2>Co dalej: wersja z monitoringiem</h2>
<p class="sub">Ten raport to migawka z jednego dnia. Płatna wersja pokazuje, co się zmienia, i działa za Ciebie.</p>
<div class="locks">
<div class="lock"><div class="blur"><b>+8% / −5%</b>Zmiany cen konkurentów w 7 dni</div><div class="tit"><strong>Zmiany cen i wyprzedania</strong><span>Kto podniósł cenę i które terminy zniknęły</span></div></div>
<div class="lock"><div class="blur"><b>3 alerty</b>w tym tygodniu</div><div class="tit"><strong>Alerty na e-mail</strong><span>Gdy konkurent zmieni cenę lub zamknie termin</span></div></div>
<div class="lock"><div class="blur"><b id="xn"></b>kolejne obiekty w okolicy</div><div class="tit"><strong>Więcej konkurentów</strong><span id="xl"></span></div></div>
<div class="lock"><div class="blur"><b>Krzywa rezerwacji</b>tempo vs rok temu</div><div class="tit"><strong>Twoje rezerwacje</strong><span>Obłożenie, tempo sprzedaży i prognoza</span></div></div>
<div class="lock"><div class="blur"><b>Cena na jutro</b>ustawiona automatycznie</div><div class="tit"><strong>Automatyczne ceny</strong><span>Rekomendacja i wysyłka do strony i Booking.com</span></div></div>
</div>
<div class="cta"><h2>Chcesz to samo, ale co dzień?</h2><button type="button" disabled aria-disabled="true">Włącz monitoring (w makiecie nieaktywne)</button><p class="note">Pierwsze 14 dni za darmo. W tej makiecie przycisk jest tylko ilustracją.</p></div></div>

<div class="card note"><b>Skąd te dane i jakie mają ograniczenia.</b> Ceny to najniższa oferta widoczna w TripAdvisor (portale takie jak Booking.com i Agoda), za pokój za noc. Brak oferty nie znaczy zajęte. Porównanie zakłada podobną wielkość apartamentów, a tego narzędzie na razie nie weryfikuje. Makieta używa danych z 2 przebiegów, więc część terminów ma mało odczytów, a pełny pierwszy skan sprawdzi każdy termin.
<span id="dq"></span></div>
</main>
<script>
(function(){'use strict';
var D=__DATA__;
function $(i){return document.getElementById(i)}
function css(v){return getComputedStyle(document.documentElement).getPropertyValue(v).trim()}
function pct(x,s){var v=Math.round(x*100);return (s&&v>0?'+':'')+v+'%'}
function money(e,cur){return cur==='PLN'?Math.round(e*D.fx).toLocaleString('pl-PL')+' zł':Math.round(e)+' €'}
var own=D.own,C=D.comp,N=D.names,cur='PLN',ch=[];
var months={'2027-04':'IV','2027-05':'V','2027-06':'VI','2027-07':'VII','2027-08':'VIII','2027-09':'IX','2027-10':'X'};
var A=D.visib[own];
$('h1').textContent='Raport konkurencji: mikroKlimat II';
$('meta').textContent='Sezon 28.04–31.10.2027 · 2 osoby · dane z '+D.generated.slice(0,10)+' · porównanie z: '+C.map(function(k){return N[k]}).join(' i ');
var r=D.ratio.median,sh=D.shoulder,pk=D.peak;
$('verdict').textContent='Twoje ceny są ok. '+Math.round((r-1)*100)+'% wyższe niż średnia dwóch bezpośrednich konkurentów, a Twoja oferta jest niewidoczna dla pobytów 1–2 nocnych. Największy zapas ceny jest poza szczytem (maj, czerwiec, wrzesień).';
var o2=A[2],o1=A[1],cmp2=C.map(function(k){var v=D.visib[k][2];return v[0]/v[1]});
$('kpis').innerHTML=
 '<div class="kpi warn"><b>'+pct(r-1,true)+'</b><span>Twoja cena vs średnia 2 konkurentów (mediana z '+D.ratio.n+' tygodni, pobyt 7 nocy)</span></div>'+
 '<div class="kpi bad"><b>'+Math.round(100*o2[0]/o2[1])+'%</b><span>terminów z Twoją ofertą na 2 noce (konkurenci: '+cmp2.map(function(x){return Math.round(x*100)+'%'}).join(' i ')+')</span></div>'+
 '<div class="kpi"><b>×'+D.idx[own].toFixed(1).replace('.',',')+'</b><span>lipiec do maja: u Ciebie. U konkurentów: '+C.map(function(k){return '×'+D.idx[k].toFixed(1).replace('.',',')}).join(' i ')+'</span></div>';
/* wykres 1 */
function cols(){return [css('--s1'),css('--s2'),css('--s3')]}
function lab(w){var p=w.split('-');return p[2]+'.'+p[1]}
function draw(){
 ch.forEach(function(c){c.destroy()});ch=[];
 var K=[own].concat(C),co=cols(),ink=css('--ink2'),gr=css('--grid');
 function f(e){return e==null?null:Math.round(cur==='PLN'?e*D.fx:e)}
 var ds=K.map(function(k,i){return {label:N[k],data:D.weeks.map(function(w){return f(D.weekly[k][w]==null?null:D.weekly[k][w])}),borderColor:co[i],backgroundColor:co[i],borderWidth:i===0?3.5:2,pointRadius:i===0?4:2.5,tension:0,spanGaps:true}});
 ch.push(new Chart($('c1'),{type:'line',data:{labels:D.weeks.map(lab),datasets:ds},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},plugins:{legend:{display:false},tooltip:{callbacks:{label:function(c){return c.dataset.label+': '+(c.parsed.y==null?'brak':c.parsed.y.toLocaleString('pl-PL')+' '+(cur==='PLN'?'zł':'€'))}}}},scales:{x:{ticks:{color:ink,maxTicksLimit:10},grid:{display:false}},y:{beginAtZero:true,title:{display:true,text:(cur==='PLN'?'zł':'€')+' za noc',color:ink},ticks:{color:ink},grid:{color:gr}}}}}));
 $('lg1').innerHTML=K.map(function(k,i){return '<span><i style="background:'+co[i]+'"></i>'+N[k]+'</span>'}).join('');
 /* wykres 2 */
 var NN=[1,2,3,7,14];
 var ds2=K.map(function(k,i){return {label:N[k],data:NN.map(function(n){var v=D.visib[k][n];return v[1]?Math.round(100*v[0]/v[1]):null}),backgroundColor:co[i],borderColor:co[i],borderWidth:0,borderRadius:3}});
 ch.push(new Chart($('c2'),{type:'bar',data:{labels:NN.map(function(n){return n+(n===1?' noc':' noce'.replace('noce',n<5?'noce':'nocy'))}),datasets:ds2},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},tooltip:{callbacks:{label:function(c){return c.dataset.label+': '+c.parsed.y+'% terminów'}}}},scales:{x:{ticks:{color:ink},grid:{display:false}},y:{max:100,beginAtZero:true,title:{display:true,text:'% terminów z ofertą',color:ink},ticks:{color:ink},grid:{color:gr}}}}}));
 $('lg2').innerHTML=$('lg1').innerHTML;
}
$('cur').addEventListener('change',function(){cur=this.value;draw();tbl()});
function tbl(){
 var K=[own].concat(C),ms=D.months.filter(function(m){return K.some(function(k){return D.monthly[k][m]!=null})});
 $('tb').innerHTML='<table style="border-collapse:collapse;width:100%;font-size:14px"><thead><tr><th style="text-align:left;padding:6px">Obiekt</th>'+ms.map(function(m){return '<th style="text-align:right;padding:6px">'+months[m]+'</th>'}).join('')+'</tr></thead><tbody>'+K.map(function(k){return '<tr><td style="padding:6px;border-top:1px solid '+css('--grid')+'">'+N[k]+'</td>'+ms.map(function(m){var v=D.monthly[k][m];return '<td style="text-align:right;padding:6px;border-top:1px solid '+css('--grid')+'">'+(v==null?'–':money(v,cur))+'</td>'}).join('')+'</tr>'}).join('')+'</tbody></table>';
}
/* zalecenia */
var L=D.los,lw=C.map(function(k){return L[k+'|7']}),l14=C.map(function(k){return L[k+'|14']}),lo7=L[own+'|7'],lo14=L[own+'|14'];
var recs=[];
recs.push(['Odblokuj krótkie pobyty poza szczytem','Wysoka waga · pewność średnia',
 'Twoja oferta pojawia się dla 2 nocy w '+o2[0]+' z '+o2[1]+' sprawdzonych terminów i dla 1 nocy w '+o1[0]+' z '+o1[1]+'. '+C.map(function(k){var v=D.visib[k][2];return N[k]+' ma ofertę 2-nocną w '+Math.round(100*v[0]/v[1])+'% terminów'}).join(', ')+'. W '+D.gap3.n+' z '+D.gap3.of+' terminów, gdzie jest oferta 7-nocna, brakuje 3-nocnej, co wygląda na restrykcję minimalnego pobytu.',
 'Sprawdź w Booking.com minimalny pobyt i ograniczenia przyjazdu. Spróbuj dopuścić 2 noce w maju, czerwcu i wrześniu, a w lipcu i sierpniu zostaw dłuższe minimum.']);
recs.push(['Obniż cenę poza szczytem, w szczycie nie ruszaj','Wysoka waga · pewność średnia',
 'W maju, czerwcu i wrześniu jesteś o '+Math.round(sh[0]*100)+'–'+Math.round(sh[1]*100)+'% drożej niż średnia dwóch konkurentów, a w lipcu i sierpniu o '+Math.round(pk[0]*100)+'–'+Math.round(pk[1]*100)+'%. Krzywa sezonu: lipiec do maja to ×'+D.idx[C[0]].toFixed(1).replace('.',',')+' ('+N[C[0]]+') i ×'+D.idx[C[1]].toFixed(1).replace('.',',')+' ('+N[C[1]]+') wobec ×'+D.idx[own].toFixed(1).replace('.',',')+' u Ciebie.',
 'Przetestuj niższą cenę bazową w maju–czerwcu i wrześniu (np. −15%), a w lipcu–sierpniu zostaw bez zmian. Oceniaj po 4–6 tygodniach tempem sprzedaży, nie samą ceną. Zastrzeżenie: porównuj z apartamentami podobnej wielkości.']);
recs.push(['Dodaj rabat za dłuższy pobyt','Średnia waga · pewność niska (mało dat)',
 'Konkurenci dają niższą cenę za noc przy 7 nocach ('+lw.map(function(x,i){return N[C[i]]+' '+x[0]+'%'}).join(', ')+') i przy 14 nocach ('+l14.map(function(x,i){return x[0]+'%'}).join(' i ')+') względem 3 nocy. U Ciebie jest odwrotnie: '+(lo7?'+'+lo7[0]+'% przy 7 nocach (n='+lo7[1]+')':'brak danych')+(lo14?', +'+lo14[0]+'% przy 14 (n='+lo14[1]+')':'')+'.',
 'Sprawdź, czy cena za noc przy 7 i 14 nocach nie jest wyższa niż przy 3. Wprowadź rabat tygodniowy rzędu 10% poza szczytem i zweryfikuj na większej liczbie terminów.']);
$('recs').innerHTML=recs.map(function(x,i){return '<div class="rec"><h3><span class="n">'+(i+1)+'</span>'+x[0]+'</h3><p><span class="tag'+(x[1].indexOf('niska')>-1?' low':'')+'">'+x[1]+'</span></p><p class="ev">'+x[2]+'</p><p class="do">Działanie: '+x[3]+'</p></div>'}).join('');
/* konkurenci */
$('cmp').innerHTML=C.map(function(k){var v2=D.visib[k][2],v1=D.visib[k][1],l=D.los[k+'|7'],m=D.med7[k];
 return '<div class="cc"><h3>'+N[k]+'</h3><dl><dt>Szacowana liczba apartamentów</dt><dd>'+D.scale[k]+'</dd><dt>Mediana ceny, 7 nocy</dt><dd>'+money(m,'PLN')+' / noc</dd><dt>Oferta na 1 noc</dt><dd>'+Math.round(100*v1[0]/v1[1])+'% terminów</dd><dt>Oferta na 2 noce</dt><dd>'+Math.round(100*v2[0]/v2[1])+'% terminów</dd><dt>Rabat za 7 nocy (vs 3)</dt><dd>'+(l?l[0]+'%':'–')+'</dd></dl></div>'}).join('')
 +'<div class="cc"><h3>Ty: mikroKlimat II</h3><dl><dt>Mediana ceny, 7 nocy</dt><dd>'+money(D.med7[own],'PLN')+' / noc</dd><dt>Oferta na 1 noc</dt><dd>'+Math.round(100*o1[0]/o1[1])+'% terminów</dd><dt>Oferta na 2 noce</dt><dd>'+Math.round(100*o2[0]/o2[1])+'% terminów</dd><dt>Oferta na 7 nocy</dt><dd>'+Math.round(100*A[7][0]/A[7][1])+'% terminów</dd></dl></div>';
$('xn').textContent='+'+D.extra.length;
$('xl').textContent=D.extra.join(', ');
$('dq').textContent=' W Twojej okolicy system sprawdził '+D.total_props+' obiektów. '+D.dormant+' z nich nie ma w TripAdvisor żadnych cen na sezon, więc nie wchodzą do porównania.';
tbl();draw();
})();
</script>
</body>
</html>
'''

if __name__ == "__main__":
    main()
