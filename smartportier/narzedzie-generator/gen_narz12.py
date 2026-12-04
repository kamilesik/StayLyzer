old=open('/tmp/narz_v3.html').read()
head=old[:old.index('<main')]
BTN="font:inherit;font-size:18px;font-weight:600;padding:15px 30px;border:0;border-radius:999px;background:#2450F0;color:#fff;cursor:pointer"
def row(label,inner): return f'<div style="padding:8px 0;border-top:1px solid #E3E8F3"><div style="font-size:13px;color:#44506E">{label}</div>{inner}</div>'
V='font-weight:600;font-size:16px'
S='font-size:14px;color:#44506E;margin-top:2px'

CHIP='font:inherit;font-size:15px;font-weight:500;padding:8px 16px;border-radius:999px;cursor:pointer;'
def CHIPS(lst): return '<div style="display:flex;flex-wrap:wrap;gap:8px"><sc-for list="{{'+lst+'}}" as="c" hint-placeholder-count="5"><button type="button" onClick="{{c.pick}}" style="'+CHIP+'border:1.5px solid {{c.border}};background:{{c.bg}};color:{{c.fg}}">{{c.label}}</button></sc-for></div>'
LOSBAR='<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 14px"><span style="font-size:14px;font-weight:600;color:#44506E;margin-right:4px">Długość pobytu:</span><sc-for list="{{losChips}}" as="c" hint-placeholder-count="5"><button type="button" onClick="{{c.pick}}" style="font:inherit;font-size:15px;font-weight:500;padding:7px 15px;border-radius:999px;cursor:pointer;border:1.5px solid {{c.border}};background:{{c.bg}};color:{{c.fg}}">{{c.label}}</button></sc-for></div>'
def PERIOD(s,title,sub):
    t="""<section style="background:#fff;border:1px solid #DDE3F0;border-radius:16px;padding:14px 20px;margin-bottom:16px">
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:10px 12px"><h2 style="margin:0 6px 0 0;font-size:18px;font-weight:700">@T@</h2><span style="font-size:15px;font-weight:700;padding:6px 14px;border-radius:999px;background:#2450F0;color:#fff">31 dni</span><label for="mon@S@" style="font-size:14px;color:#44506E">od</label><select id="mon@S@" onChange="{{onMonth}}" style="font:inherit;font-size:15px;padding:8px 10px;border:1.5px solid #9AA6C4;border-radius:10px;color:#0B1B3A;background:#fff"><sc-for list="{{monthOpts}}" as="o" hint-placeholder-count="8"><option value="{{o.v}}" selected="{{o.sel}}">{{o.t}}</option></sc-for></select><label for="d1@S@" style="font-size:14px;color:#44506E">lub data</label><input id="d1@S@" type="date" value="{{from}}" min="2027-04-01" max="2027-10-01" onInput="{{onFrom}}" style="font:inherit;font-size:15px;padding:7px 10px;border:1.5px solid #9AA6C4;border-radius:10px;color:#0B1B3A;background:#fff"><span style="font-size:15px;font-weight:600;color:#0B1B3A">{{rangeInfo}}</span></div>
<div style="font-size:13px;color:#6B7794;margin-top:8px;line-height:1.5">@P@</div>
<sc-if value="{{hasRangeErr}}" hint-placeholder-val="{{ false }}"><p style="margin:8px 0 0;color:#9B1C1C;font-size:15px;font-weight:600">{{rangeErr}}</p></sc-if></section>"""
    return t.replace('@T@',title).replace('@P@',sub).replace('@S@',s)
LB='font-size:12px;font-weight:600;letter-spacing:.5px;text-transform:uppercase;color:#6B7794'
BG='font-size:26px;font-weight:800;line-height:1.15;margin-top:3px'
SB='font-size:13px;color:#44506E;margin-top:5px;line-height:1.5'
TL='padding:12px 0;border-top:1px solid #E3E8F3'
SUMMARY=('''<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px"><sc-for list="{{cards}}" as="c" hint-placeholder-count="3">
<div style="min-width:0;border:1px solid #DDE3F0;border-radius:16px;background:#fff;overflow:hidden">
<div style="background:{{c.hbg}};color:{{c.hfg}};padding:14px 18px"><div style="font-size:19px;font-weight:700;line-height:1.2">{{c.name}}</div><div style="font-size:13px;opacity:.85;margin-top:3px">{{c.units}}</div></div>
<div style="padding:2px 18px 12px">
<div style="padding:12px 0"><div style="'''+LB+'''">Cena za noc · {{c.losLabel}}</div><div style="'''+BG+'''">{{c.price}}</div>
<div style="display:{{c.pdisp}};gap:8px;margin-top:10px"><div style="flex:1 1 0;min-width:0;background:#E6F4EC;border-radius:10px;padding:7px 10px"><div style="font-size:11px;font-weight:700;color:#0B6B5F">▼ NAJNIŻSZA CENA</div><div style="font-size:17px;font-weight:700">{{c.pMinV}}</div><div style="font-size:12px;color:#44506E">{{c.pMinD}}</div></div><div style="flex:1 1 0;min-width:0;background:#FFEBDD;border-radius:10px;padding:7px 10px"><div style="font-size:11px;font-weight:700;color:#A33B00">▲ NAJWYŻSZA CENA</div><div style="font-size:17px;font-weight:700">{{c.pMaxV}}</div><div style="font-size:12px;color:#44506E">{{c.pMaxD}}</div></div></div>
<div style="'''+SB+'''">{{c.pNote}}</div></div>
<div style="'''+TL+'''"><div style="'''+LB+'''">Minimalny pobyt</div><div style="'''+BG+'''">{{c.minStay}}</div><div style="'''+SB+'''">{{c.minNote}}</div></div>
<div style="'''+TL+'''"><div style="'''+LB+'''">Rabaty za dłuższy pobyt</div><div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px"><sc-for list="{{c.discs}}" as="d" hint-placeholder-count="3"><span style="font-size:14px;font-weight:700;padding:4px 11px;border-radius:999px;background:{{d.bg}};color:{{d.fg}}">{{d.t}}</span></sc-for></div><div style="'''+SB+'''">{{c.discNote}}</div></div>
<div style="'''+TL+'''"><div style="'''+LB+'''">Dostępne terminy</div><div style="'''+BG+'''">{{c.days}}</div><div style="display:flex;gap:2px;margin-top:8px"><sc-for list="{{c.strip}}" as="s" hint-placeholder-count="31"><div title="{{s.tip}}" style="flex:1 1 0;min-width:0;height:14px;border-radius:2px;background:{{s.bg}}"></div></sc-for></div><div style="'''+SB+'''">{{c.availNote}}</div></div>
</div></div></sc-for></div>
<details style="margin-top:14px;font-size:15px;color:#44506E"><summary style="cursor:pointer;font-weight:600;color:#0B1B3A">Co oznaczają te dane i jak je liczymy?</summary><div style="padding-top:8px;line-height:1.7">
<p style="margin:0 0 8px"><strong style="font-weight:600">Cena za noc.</strong> Najtańsza oferta Booking.com na cały pobyt o wybranej długości, dla 2 osób, podzielona przez liczbę nocy. Jeśli najtańszy apartament jest zajęty choćby w jednej nocy pobytu, pokazuje się droższy, dlatego długi pobyt bywa droższy od krótkiego. „Najtaniej” i „najdrożej” to dni przyjazdu z najniższą i najwyższą ceną w wybranym okresie.</p>
<p style="margin:0 0 8px"><strong style="font-weight:600">Minimalny pobyt.</strong> Najkrótszy pobyt, na który w danym dniu Booking.com pokazuje ofertę. To przypuszczenie z danych, potwierdź je w panelu Booking.com.</p>
<p style="margin:0 0 8px"><strong style="font-weight:600">Rabaty.</strong> O ile niższa jest cena za noc przy dłuższym pobycie niż przy najkrótszym możliwym w tym samym dniu. Minus to rabat, plus to dopłata.</p>
<p style="margin:0"><strong style="font-weight:600">Dostępne terminy.</strong> W ilu dniach przyjazdu z wybranego okresu da się dziś zarezerwować pobyt w Booking.com. Zielony kwadrat to dzień z ofertą, różowy to dzień bez oferty (zajęty albo zablokowany, nie odróżniamy jednego od drugiego), szary to dzień, w którym podałeś, że obiekt jest zamknięty.</p>
</div></details>''')


body='''<main style="max-width:1000px;margin:0 auto;padding:36px 5% 80px">
<p style="margin:0 0 6px;font-size:14px;font-weight:600;letter-spacing:1.2px;text-transform:uppercase;color:#2450F0">Apartmeter · analiza cen konkurencji</p>
<h1 style="margin:0 0 12px;font-size:clamp(30px,4.4vw,44px);line-height:1.12;font-weight:800;letter-spacing:-0.8px">{{title}}</h1>
<div style="display:flex;gap:8px;flex-wrap:wrap;margin:0 0 22px"><sc-for list="{{crumbs}}" as="c" hint-placeholder-count="4"><span style="font-size:14px;font-weight:600;padding:5px 14px;border-radius:999px;background:{{c.bg}};color:{{c.fg}}">{{c.label}}</span></sc-for></div>
<div style="background:#FFF4D6;border-radius:14px;padding:14px 18px;margin:0 0 24px;font-size:16px;color:#4A3500"><strong style="font-weight:600">Wersja demo, bezpłatna.</strong> Analizujemy wyłącznie ceny i oferty z Booking.com. Zaczynasz od adresu swojego obiektu na Tripadvisor (przez Tripadvisor pobieramy dane), więc obiekt musi mieć tam stronę i być w Booking.com. Teraz testujesz ją na 11 obiektach z Jastarni. Dane to jednorazowy skan z {{gen}} dla dni przyjazdu od 1 kwietnia do 31 października 2027.</div>

<sc-if value="{{isLink}}" hint-placeholder-val="{{ true }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:28px;margin-bottom:16px">
<h2 style="margin:0 0 6px;font-size:24px;font-weight:600">Znajdź swój obiekt na Tripadvisor i wklej jego adres</h2>
<p style="margin:0 0 18px;color:#44506E;font-size:16px">Nie musisz znać żadnych numerów. Wystarczy trzy kroki: wejdź na Tripadvisor, otwórz stronę swojego obiektu i skopiuj adres z paska przeglądarki. Resztę odczytamy sami. Obrazki poniżej są poglądowe.</p>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px;margin-bottom:22px"><div style="min-width:0;border:1px solid #DDE3F0;border-radius:16px;background:#fff;padding:16px 16px 18px"><div style="display:flex;align-items:center;gap:10px;margin-bottom:10px"><span style="display:inline-flex;width:28px;height:28px;border-radius:50%;background:#2450F0;color:#fff;align-items:center;justify-content:center;font-weight:800;font-size:14px;flex:none">1</span><span style="font-weight:600;font-size:17px;line-height:1.3">Wejdź na stronę z hotelami</span></div><div style="border:1px solid #C5CDE0;border-radius:12px;overflow:hidden;background:#fff;font-size:13px"><div style="background:#EEF1F8;padding:8px 12px;display:flex;align-items:center;gap:10px"><span style="display:inline-flex;gap:5px"><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FF8A80"></span><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FFD166"></span><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#7BD88F"></span></span><div style="flex:1;min-width:0;background:#fff;border-radius:999px;padding:6px 14px;color:#2B3654;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12.5px">🔒 tripadvisor.com/Hotels</div></div><div style="height:120px;background:linear-gradient(120deg,#6F8F9B,#A9C3CB);position:relative;display:flex;align-items:center;justify-content:center"><div style="background:#fff;border-radius:999px;padding:9px 18px;color:#6B7794;width:70%;box-sizing:border-box">🔍 Szukaj hoteli…</div></div></div><div style="font-size:13px;color:#44506E;margin-top:10px;line-height:1.5">Otwórz <a href="https://www.tripadvisor.com/Hotels" target="_blank" rel="noopener" style="font-weight:600">tripadvisor.com/Hotels</a> w nowej karcie.</div></div><div style="min-width:0;border:1px solid #DDE3F0;border-radius:16px;background:#fff;padding:16px 16px 18px"><div style="display:flex;align-items:center;gap:10px;margin-bottom:10px"><span style="display:inline-flex;width:28px;height:28px;border-radius:50%;background:#2450F0;color:#fff;align-items:center;justify-content:center;font-weight:800;font-size:14px;flex:none">2</span><span style="font-weight:600;font-size:17px;line-height:1.3">Wpisz nazwę i kliknij swój obiekt</span></div><div style="border:1px solid #C5CDE0;border-radius:12px;overflow:hidden;background:#fff;font-size:13px"><div style="background:#EEF1F8;padding:8px 12px;display:flex;align-items:center;gap:10px"><span style="display:inline-flex;gap:5px"><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FF8A80"></span><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FFD166"></span><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#7BD88F"></span></span><div style="flex:1;min-width:0;background:#fff;border-radius:999px;padding:6px 14px;color:#2B3654;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12.5px">🔒 tripadvisor.com/Hotels</div></div><div style="padding:12px 14px;background:#F4F6FC"><div style="background:#fff;border-radius:12px;padding:10px 12px;border:1.5px solid #2B3654;color:#0B1B3A;font-weight:600">🔍 mikroklimat jastarnia</div><div style="margin-top:8px;background:#fff;border-radius:12px;padding:8px;display:flex;gap:10px;align-items:center;box-shadow:0 0 0 3px #FFC53D"><div style="width:44px;height:44px;border-radius:8px;background:linear-gradient(135deg,#B9C8D0,#E3ECEF);flex:none"></div><div><div style="font-weight:700;color:#0B1B3A">Mikroklimat II</div><div style="color:#6B7794;font-size:12px">Jastarnia, Poland</div></div></div></div></div><div style="font-size:13px;color:#44506E;margin-top:10px;line-height:1.5">Wpisz nazwę z miejscowością, np. „mikroklimat jastarnia”, i wybierz obiekt z listy podpowiedzi.</div></div><div style="min-width:0;border:1px solid #DDE3F0;border-radius:16px;background:#fff;padding:16px 16px 18px"><div style="display:flex;align-items:center;gap:10px;margin-bottom:10px"><span style="display:inline-flex;width:28px;height:28px;border-radius:50%;background:#2450F0;color:#fff;align-items:center;justify-content:center;font-weight:800;font-size:14px;flex:none">3</span><span style="font-weight:600;font-size:17px;line-height:1.3">Skopiuj adres z paska przeglądarki</span></div><div style="border:1px solid #C5CDE0;border-radius:12px;overflow:hidden;background:#fff;font-size:13px"><div style="background:#EEF1F8;padding:8px 12px;display:flex;align-items:center;gap:10px"><span style="display:inline-flex;gap:5px"><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FF8A80"></span><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#FFD166"></span><span style="display:inline-block;width:9px;height:9px;border-radius:50%;background:#7BD88F"></span></span><div style="flex:1;min-width:0;background:#FFF3B0;box-shadow:0 0 0 3px #FFC53D;border-radius:999px;padding:6px 14px;color:#2B3654;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:12.5px">🔒 tripadvisor.com/Hotel_Review-g815488-d15847702-Reviews-Mikroklimat_II-Jastarnia…</div></div><div style="padding:10px 14px;background:#fff;color:#6B7794;display:flex;justify-content:space-between;align-items:center"><span><strong style="color:#0B1B3A;font-size:15px">Mikroklimat II</strong><br>Jastarnia, Polska</span><span style="background:#FFF3B0;color:#6B4A00;border-radius:8px;padding:6px 10px;font-weight:600;font-size:12px">↑ tu jest adres</span></div></div><div style="font-size:13px;color:#44506E;margin-top:10px;line-height:1.5">Kliknij w pasek adresu u góry okna, zaznacz całość i skopiuj (Ctrl+C, na Macu Cmd+C). Adres ma w środku słowo „Hotel_Review”.</div></div></div>
<label for="url" style="display:block;font-weight:600;font-size:16px;margin-bottom:6px">Wklej tu skopiowany adres z Tripadvisor</label>
<input id="url" type="text" value="{{url}}" onInput="{{onUrl}}" placeholder="https://www.tripadvisor.com/Hotel_Review-g815488-d15847702-Reviews-…" style="width:100%;box-sizing:border-box;font:inherit;font-size:17px;padding:14px 16px;border:1.5px solid #9AA6C4;border-radius:12px;color:#0B1B3A;background:#fff">
<sc-if value="{{hasUrlErr}}" hint-placeholder-val="{{ false }}"><p style="margin:10px 0 0;color:#9B1C1C;font-size:15px;font-weight:600">{{urlErr}}</p></sc-if>
<div style="margin-top:16px"><button type="button" onClick="{{onFind}}" style="'''+BTN+'''">Znajdź mój obiekt</button></div>
<div style="margin-top:22px;padding-top:18px;border-top:1px solid #E3E8F3"><p style="margin:0 0 4px;font-size:15px;font-weight:600">Tryb testowy: wybierz jeden z 11 obiektów</p><p style="margin:0 0 12px;font-size:14px;color:#44506E">Kliknięcie wstawia przykładowy adres z Tripadvisor. W wersji na żywo ten panel zniknie.</p>
<div style="display:flex;flex-wrap:wrap;gap:8px"><sc-for list="{{testChips}}" as="c" hint-placeholder-count="6"><button type="button" onClick="{{c.pick}}" style="font:inherit;font-size:15px;padding:8px 14px;border-radius:999px;border:1.5px solid #9AA6C4;background:#fff;color:#0B1B3A;cursor:pointer">{{c.label}}</button></sc-for></div></div>
</section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:24px 28px"><h3 style="margin:0 0 8px;font-size:18px;font-weight:600">Co dostaniesz</h3>
<ul style="margin:0;padding-left:20px;color:#44506E;font-size:16px;line-height:1.8"><li>diagnozę Twojego obiektu dla wybranego okresu: cena za noc, minimalny pobyt, rabaty, dostępne terminy,</li><li>kalendarz dzień po dniu z cenami, najtańszym i najdroższym dniem,</li><li>porównanie z konkurencją dla pobytów na 2, 3, 5, 7 i 14 nocy.</li></ul></section>
</sc-if>

<sc-if value="{{isConfirm}}" hint-placeholder-val="{{ false }}"><section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:28px"><h2 style="margin:0 0 14px;font-size:24px;font-weight:600">Czy to Twój obiekt?</h2>
<div style="display:flex;flex-wrap:wrap;gap:18px;border:1.5px solid #2450F0;background:#F6F8FF;border-radius:14px;padding:18px 20px;margin-bottom:12px">
<div style="width:150px;height:112px;border-radius:12px;background:linear-gradient(135deg,#D6E0FF,#EAF1FF);display:flex;align-items:center;justify-content:center;flex:none;text-align:center;font-size:12px;color:#44506E;padding:10px;box-sizing:border-box">Tu pokażemy zdjęcie z Tripadvisor</div>
<div style="flex:1 1 260px;min-width:0"><div style="font-size:22px;font-weight:800">{{own.name}}</div><div style="font-size:15px;color:#44506E;margin-top:4px">{{ownPlace}} · znaleziono na Tripadvisor</div><div style="font-size:14px;color:#44506E;margin-top:6px">Identyfikator Tripadvisor: <strong style="font-weight:600">{{own.id}}</strong> (odczytany z adresu)</div>
<div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:12px"><span style="font-size:13px;padding:5px 12px;border-radius:999px;background:#fff;border:1px dashed #9AA6C4;color:#6B7794">Ocena: w wersji na żywo</span><span style="font-size:13px;padding:5px 12px;border-radius:999px;background:#fff;border:1px dashed #9AA6C4;color:#6B7794">Liczba opinii: w wersji na żywo</span><span style="font-size:13px;padding:5px 12px;border-radius:999px;background:#fff;border:1px dashed #9AA6C4;color:#6B7794">Adres: w wersji na żywo</span></div></div></div>
<p style="margin:0 0 18px;font-size:14px;color:#44506E">Odczytane z adresu: <em>{{slugText}}</em></p>
<div style="display:flex;flex-wrap:wrap;gap:12px"><button type="button" onClick="{{onYes}}" style="'''+BTN+'''">Tak, sprawdź go</button><button type="button" onClick="{{onToLink}}" style="font:inherit;font-size:18px;font-weight:600;padding:15px 30px;border-radius:999px;border:1.5px solid #0B1B3A;background:#fff;color:#0B1B3A;cursor:pointer">To nie ten obiekt</button></div></section></sc-if>

<sc-if value="{{isNotFound}}" hint-placeholder-val="{{ false }}"><section style="background:#fff;border:1px solid #DDE3F0;border-left:6px solid #B4430C;border-radius:6px;padding:26px"><h2 style="margin:0 0 8px;font-size:22px;font-weight:600">Tego obiektu nie ma jeszcze w wersji demo</h2><p style="margin:0 0 12px;color:#44506E">Z adresu odczytaliśmy: <em>{{slugText}}</em> ({{tid}}). W wersji demo mamy tylko 11 obiektów testowych z Jastarni. W wersji na żywo bezpłatna analiza zadziała dla każdego obiektu, który ma ceny w Booking.com i stronę na Tripadvisor.</p><button type="button" onClick="{{onToLink}}" style="font:inherit;font-size:17px;font-weight:600;padding:13px 26px;border:0;border-radius:999px;background:#2450F0;color:#fff;cursor:pointer">Spróbuj z innym linkiem</button><a href="Main.dc.html#zapisz" style="margin-left:16px;font-weight:600">Napisz do nas</a></section></sc-if>

<sc-if value="{{isScan}}" hint-placeholder-val="{{ false }}"><section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:28px"><h2 style="margin:0 0 16px;font-size:24px;font-weight:600">{{scanTitle}}</h2><sc-for list="{{scanSteps}}" as="s" hint-placeholder-count="5"><div style="display:flex;align-items:center;gap:12px;padding:9px 0;border-top:1px solid #E3E8F3;color:{{s.fg}}"><span style="display:inline-flex;width:26px;height:26px;border-radius:50%;background:{{s.bg}};color:#fff;align-items:center;justify-content:center;font-size:14px;font-weight:800;flex:none">{{s.mark}}</span><span style="font-size:17px">{{s.label}}</span></div></sc-for></section></sc-if>

<sc-if value="{{isSetupOrDiag}}" hint-placeholder-val="{{ false }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:18px 22px;margin-bottom:16px;display:flex;flex-wrap:wrap;gap:16px;align-items:center"><div style="width:96px;height:72px;border-radius:12px;background:linear-gradient(135deg,#D6E0FF,#EAF1FF);flex:none;display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:800;color:#2450F0">{{ownInitial}}</div><div style="flex:1 1 240px;min-width:0"><div style="font-size:13px;font-weight:600;color:#2E9E6B">✓ Obiekt znaleziony w Booking.com</div><div style="font-size:22px;font-weight:800;line-height:1.2">{{own.name}}</div><div style="font-size:14px;color:#44506E">{{ownPlace}} · {{own.id}}</div></div><button type="button" onClick="{{onToLink}}" style="font:inherit;font-size:14px;font-weight:600;padding:8px 16px;border-radius:999px;border:1.5px solid #9AA6C4;background:#fff;color:#0B1B3A;cursor:pointer">Zmień obiekt</button></section>
<sc-if value="{{diagNone}}" hint-placeholder-val="{{ false }}"><section style="background:#fff;border:1px solid #DDE3F0;border-left:6px solid #C23030;border-radius:6px;padding:22px 26px;margin-bottom:16px"><div style="font-weight:600;font-size:17px;margin-bottom:4px">Nie widzimy ofert Twojego obiektu w Booking.com</div><div style="color:#44506E;font-size:16px">W skanie nie widać żadnej ceny z Booking.com na sezon 2027. Zwykle to wyprzedany kalendarz, zamknięta sprzedaż albo ograniczenia oferty. Sprawdź w panelu Booking.com kalendarz i minimalny pobyt.</div></section></sc-if>
<sc-if value="{{diagBars}}" hint-placeholder-val="{{ true }}">
<sc-if value="{{isSetup}}" hint-placeholder-val="{{ true }}">
'''+PERIOD('a','1. Okres analizy','Zawsze 31 dni, bo krótszy okres daje za mało danych. Mamy ceny z Booking.com dla przyjazdów od 1 kwietnia do 31 października 2027, więc początek okresu może wypaść najpóźniej 1 października.')+'''
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:22px 26px;margin-bottom:16px"><h2 style="margin:0 0 6px;font-size:22px;font-weight:600">2. Opowiedz nam o swoim obiekcie</h2>
<p style="margin:0 0 6px;color:#44506E;font-size:15px">Cztery proste pytania, wszystkie opcjonalne i do wpisania z głowy. Dzięki nim analiza jest dokładniejsza: liczymy zajętość na Twoją liczbę apartamentów, nie traktujemy zamknięcia jak braku oferty i sprawdzamy, czy nasze odczyty zgadzają się z Twoimi ustawieniami.</p>
<div style="padding:16px 0;border-top:1px solid #E3E8F3;margin-top:10px"><label for="units" style="display:block;font-weight:600;font-size:16px;margin-bottom:6px">Ile apartamentów (pokoi) wynajmujesz w tym obiekcie?</label><input id="units" type="number" min="1" max="200" value="{{units}}" onInput="{{onUnits}}" placeholder="np. 4" style="width:140px;font:inherit;font-size:17px;padding:11px 14px;border:1.5px solid #9AA6C4;border-radius:12px;color:#0B1B3A;background:#fff"><div style="font-size:13px;color:#44506E;margin-top:6px">Bez tego szacujemy liczbę z Booking.com, ale tylko do 8.</div></div>
<div style="padding:16px 0;border-top:1px solid #E3E8F3"><div style="font-weight:600;font-size:16px;margin-bottom:8px">Kiedy przyjmujesz gości?</div>'''+CHIPS('closedChips')+'''
<sc-if value="{{showClosed}}" hint-placeholder-val="{{ false }}"><div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-end;margin-top:12px"><div><label for="cf" style="display:block;font-size:14px;color:#44506E;margin-bottom:4px">Otwarty od (miesiąc)</label><select id="cf" onChange="{{onCf}}" style="font:inherit;font-size:16px;padding:10px 13px;border:1.5px solid #9AA6C4;border-radius:12px;color:#0B1B3A;background:#fff;min-width:170px"><sc-for list="{{cfOpts}}" as="o" hint-placeholder-count="13"><option value="{{o.v}}" selected="{{o.sel}}">{{o.t}}</option></sc-for></select></div><div><label for="ct" style="display:block;font-size:14px;color:#44506E;margin-bottom:4px">Otwarty do (miesiąc)</label><select id="ct" onChange="{{onCt}}" style="font:inherit;font-size:16px;padding:10px 13px;border:1.5px solid #9AA6C4;border-radius:12px;color:#0B1B3A;background:#fff;min-width:170px"><sc-for list="{{ctOpts}}" as="o" hint-placeholder-count="13"><option value="{{o.v}}" selected="{{o.sel}}">{{o.t}}</option></sc-for></select></div></div><div style="font-size:13px;color:#44506E;margin-top:6px">Dni poza sezonem oznaczymy na szaro i nie policzymy ich jako braku oferty.</div></sc-if></div>
<div style="padding:16px 0;border-top:1px solid #E3E8F3"><div style="font-weight:600;font-size:16px;margin-bottom:8px">Dla ilu osób jest typowy apartament?</div>'''+CHIPS('persChips')+'''<div style="font-size:13px;color:#44506E;margin-top:6px">Porównujemy ceny dla 2 osób. Jeśli Twoje apartamenty są większe, napiszemy o tym w raporcie.</div></div>
<div style="padding:16px 0;border-top:1px solid #E3E8F3"><div style="font-weight:600;font-size:16px;margin-bottom:8px">Czy masz wymaganą minimalną długość pobytu?</div>'''+CHIPS('minChips')+'''<div style="font-size:13px;color:#44506E;margin-top:6px">Porównamy to z tym, co widać w danych.</div></div>
</section>
<div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:16px"><button type="button" onClick="{{onAnalyze}}" style="font:inherit;font-size:19px;font-weight:600;padding:16px 34px;border:0;border-radius:999px;background:{{goBg}};color:#fff;cursor:pointer">Przeanalizuj</button><span style="font-size:15px;color:#6B7794;display:{{needDisp}}">Najpierw wybierz datę początku okresu.</span></div>
</sc-if>
<sc-if value="{{hasDiag}}" hint-placeholder-val="{{ false }}">
<section style="background:linear-gradient(120deg,#0B1B3A,#1B3FB8);color:#fff;border-radius:18px;padding:26px 30px;margin-bottom:16px"><div style="font-size:13px;font-weight:700;letter-spacing:1.2px;opacity:.75">DIAGNOZA OBIEKTU</div><div style="font-size:22px;font-weight:700;margin-top:4px">{{own.name}}</div><div style="margin-top:18px;font-size:13px;font-weight:600;letter-spacing:.6px;text-transform:uppercase;opacity:.75">Analizowany okres</div><div style="font-size:clamp(28px,4vw,40px);font-weight:800;line-height:1.15;letter-spacing:-.5px">{{periodBig}}</div><div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:14px"><span style="font-size:14px;font-weight:600;padding:6px 14px;border-radius:999px;background:rgba(255,255,255,.16)">{{periodDays}} dni przyjazdu</span><span style="font-size:14px;font-weight:600;padding:6px 14px;border-radius:999px;background:rgba(255,255,255,.16)">{{losLabel}}</span><span style="font-size:14px;font-weight:600;padding:6px 14px;border-radius:999px;background:rgba(255,255,255,.16)">2 osoby</span></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:24px 26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Twój obiekt w liczbach</h2><p style="margin:0 0 12px;color:#44506E;font-size:15px">Dane z Booking.com dla wybranego okresu. Cena dotyczy 2 osób i wybranej długości pobytu.</p>
'''+LOSBAR+'''<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px"><sc-for list="{{dTiles}}" as="t" hint-placeholder-count="5"><div style="min-width:0;border:1px solid #DDE3F0;border-radius:14px;padding:14px 16px;background:#fff"><div style="font-size:12px;font-weight:600;letter-spacing:.5px;text-transform:uppercase;color:#6B7794">{{t.label}}</div><div style="font-size:26px;font-weight:800;line-height:1.15;margin-top:3px">{{t.big}}</div><div style="display:{{t.stripDisp}};gap:2px;margin-top:8px"><sc-for list="{{t.strip}}" as="s" hint-placeholder-count="31"><div title="{{s.tip}}" style="flex:1 1 0;min-width:0;height:14px;border-radius:2px;background:{{s.bg}}"></div></sc-for></div><div style="display:{{t.mmDisp}};flex-wrap:wrap;gap:8px;margin-top:10px"><div style="flex:1 1 110px;min-width:0;background:#E6F4EC;border-radius:10px;padding:8px 10px"><div style="font-size:11px;font-weight:700;color:#0B6B5F">▼ NAJNIŻSZA CENA</div><div style="font-size:19px;font-weight:800">{{t.mnV}}</div><div style="font-size:12px;color:#44506E">{{t.mnD}}</div></div><div style="flex:1 1 110px;min-width:0;background:#FFEBDD;border-radius:10px;padding:8px 10px"><div style="font-size:11px;font-weight:700;color:#A33B00">▲ NAJWYŻSZA CENA</div><div style="font-size:19px;font-weight:800">{{t.mxV}}</div><div style="font-size:12px;color:#44506E">{{t.mxD}}</div></div></div>
<div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px"><sc-for list="{{t.pills}}" as="d" hint-placeholder-count="2"><span style="font-size:13px;font-weight:700;padding:4px 10px;border-radius:999px;background:{{d.bg}};color:{{d.fg}}">{{d.t}}</span></sc-for></div><div style="font-size:13px;color:#44506E;margin-top:8px;line-height:1.5">{{t.sub}}</div></div></sc-for></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Kalendarz cen: {{calName}}</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Każdy kwadrat to dzień przyjazdu z ceną za noc ({{losLabel}}, 2 osoby). Im ciemniejszy niebieski, tym drożej. Zielona ramka to najtańszy dzień, pomarańczowa to najdroższy. Pod ceną widać liczbę wolnych apartamentów. Cena za noc to najtańsza oferta Booking.com na cały pobyt, podzielona przez liczbę nocy. Przy długim pobycie liczą się też noce po zakończeniu okresu, a gdy najtańszy apartament jest zajęty choćby przez część pobytu, pokazuje się droższy.</p>
'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:12px;font-size:13px;color:#44506E;align-items:center"><span style="display:inline-flex;align-items:center;gap:4px">tanio<sc-for list="{{heatLeg}}" as="h" hint-placeholder-count="5"><span style="display:inline-block;width:20px;height:14px;border-radius:3px;background:{{h.bg}}"></span></sc-for>drogo</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FFF4D6;border:1px solid #F0D488"></span>tylko inny pobyt</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FBE3E1;border:1px solid #F0B5B0"></span>brak oferty</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#E3E8F3;border:1px solid #C5CDE0"></span>zamknięte</span></div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:13px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{calCells}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:8px;background:{{c.bg}};border:1px solid {{c.bd}};box-shadow:{{c.sh}};padding:6px 6px 7px;min-height:66px;min-width:0"><div style="font-size:12px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:15px;font-weight:700;color:{{c.fg}};line-height:1.25">{{c.p}}</div><div style="font-size:11.5px;font-weight:600;color:{{c.fg2}};line-height:1.25">{{c.n}}</div></div></sc-for></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:24px 26px;margin-bottom:16px"><h2 style="margin:0 0 12px;font-size:22px;font-weight:600">Co widzimy</h2><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px"><sc-for list="{{insights}}" as="n" hint-placeholder-count="4"><div style="min-width:0;display:flex;gap:12px;align-items:flex-start;border-radius:14px;padding:14px 16px;background:{{n.bg}}"><span style="flex:none;display:inline-flex;width:26px;height:26px;border-radius:50%;background:{{n.fg}};color:#fff;align-items:center;justify-content:center;font-weight:800;font-size:14px">{{n.icon}}</span><div style="min-width:0"><div style="font-weight:700;font-size:16px;color:#0B1B3A">{{n.title}}</div><div style="font-size:14px;color:#2B3654;margin-top:3px;line-height:1.5">{{n.text}}</div></div></div></sc-for></div></section>
</sc-if>
</sc-if>
<sc-if value="{{canGo}}" hint-placeholder-val="{{ true }}"><div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center"><button type="button" onClick="{{onToComp}}" style="font:inherit;font-size:18px;font-weight:600;padding:15px 30px;border:0;border-radius:999px;background:{{goBg}};color:#fff;cursor:pointer">Dalej: porównaj z konkurentem</button><button type="button" onClick="{{onToSetup}}" style="font:inherit;font-size:17px;font-weight:600;padding:14px 24px;border-radius:999px;border:1.5px solid #0B1B3A;background:#fff;color:#0B1B3A;cursor:pointer">Zmień okres lub dane</button></div></sc-if>
<sc-if value="{{cantGo}}" hint-placeholder-val="{{ false }}"><button type="button" onClick="{{onToLink}}" style="'''+BTN+'''">Sprawdź inny obiekt</button></sc-if>
</sc-if>

<sc-if value="{{isComp}}" hint-placeholder-val="{{ false }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:18px 26px;margin-bottom:16px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;justify-content:space-between"><div><div style="font-size:14px;color:#44506E">Okres analizy</div><div style="font-size:18px;font-weight:600">{{periodText}}</div></div><button type="button" onClick="{{onToSetup}}" style="font:inherit;font-size:15px;font-weight:600;padding:9px 18px;border-radius:999px;border:1.5px solid #0B1B3A;background:#fff;color:#0B1B3A;cursor:pointer">Zmień okres lub dane</button></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:28px;margin-bottom:18px"><h2 style="margin:0 0 6px;font-size:24px;font-weight:600">Z kim porównujemy {{own.name}}?</h2>
<p style="margin:0 0 16px;color:#44506E;font-size:16px">Zaznaczyliśmy obiekty z tej samej miejscowości, które mają ceny w sezonie. Wybierz jednego konkurenta, tak raport jest czytelniejszy. Porównanie z kilkoma obiektami naraz będzie w płatnym raporcie.</p>
<div style="display:flex;flex-direction:column;gap:10px"><sc-for list="{{compRows}}" as="c" hint-placeholder-count="5"><button type="button" onClick="{{c.pick}}" style="font:inherit;text-align:left;display:flex;gap:14px;align-items:center;padding:14px 18px;border-radius:14px;cursor:pointer;border:1.5px solid {{c.border}};background:{{c.bg}};color:#0B1B3A"><span style="flex:none;width:26px;height:26px;border-radius:7px;border:2px solid {{c.border}};background:{{c.box}};color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:800;font-size:15px">{{c.mark}}</span><span style="flex:1 1 auto;min-width:0"><span style="display:block;font-weight:600;font-size:17px">{{c.name}}</span><span style="display:block;font-size:14px;color:#44506E">{{c.sub}}</span></span></button></sc-for></div>
<sc-if value="{{hasHidden}}" hint-placeholder-val="{{ false }}"><p style="margin:14px 0 0;font-size:14px;color:#44506E">{{hiddenText}}</p></sc-if></section>
<div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center"><button type="button" onClick="{{onReport}}" style="font:inherit;font-size:19px;font-weight:600;padding:17px 34px;border:0;border-radius:999px;background:{{reportBg}};color:#fff;cursor:pointer">Pokaż raport</button><button type="button" onClick="{{onToDiag}}" style="font:inherit;font-size:17px;font-weight:600;padding:14px 24px;border-radius:999px;border:1.5px solid #0B1B3A;background:#fff;color:#0B1B3A;cursor:pointer">Wróć</button></div>
<sc-if value="{{noComp}}" hint-placeholder-val="{{ false }}"><p style="margin:12px 0 0;color:#9B1C1C;font-size:15px;font-weight:600">Wybierz konkurenta.</p></sc-if>
</sc-if>

<sc-if value="{{isLoading}}" hint-placeholder-val="{{ false }}"><section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:56px 28px;text-align:center"><p style="margin:0 0 14px;font-size:22px;font-weight:600">Składamy raport…</p><div style="max-width:360px;height:8px;border-radius:999px;background:#E8EEFF;margin:0 auto"><div style="width:70%;height:8px;border-radius:999px;background:#2450F0"></div></div></section></sc-if>


<sc-if value="{{isReport}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px"><p style="margin:0;color:#44506E;font-size:15px">{{metaLine}}</p><button type="button" onClick="{{onToComp}}" style="font:inherit;font-size:16px;font-weight:600;padding:10px 20px;border-radius:999px;border:1.5px solid #0B1B3A;background:#fff;color:#0B1B3A;cursor:pointer">Zmień konkurentów</button></div>
<sc-if value="{{rangeOk}}" hint-placeholder-val="{{ true }}"><section style="background:#fff;border:1px solid #DDE3F0;border-left:6px solid #2450F0;border-radius:6px;padding:24px 26px;margin-bottom:16px"><p style="margin:0;font-size:22px;font-weight:600;line-height:1.4">{{verdict}}</p></section></sc-if>
'''+PERIOD('b','Okres analizy','Zmiana daty przelicza cały raport.')+'''
<sc-if value="{{rangeOk}}" hint-placeholder-val="{{ true }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:18px 26px;margin-bottom:16px"><div style="font-weight:600;font-size:16px;margin-bottom:4px">Długość pobytu, dla której porównujemy ceny</div><p style="margin:0 0 10px;color:#44506E;font-size:14px">Ceny i wykresy poniżej dotyczą ceny za noc przy tej długości pobytu. Pobyt krótszy niż minimalny w danym obiekcie nie ma oferty.</p><div style="display:flex;flex-wrap:wrap;gap:8px"><sc-for list="{{losChips}}" as="c" hint-placeholder-count="5"><button type="button" onClick="{{c.pick}}" style="font:inherit;font-size:16px;font-weight:500;padding:10px 18px;border-radius:999px;cursor:pointer;border:1.5px solid {{c.border}};background:{{c.bg}};color:{{c.fg}}">{{c.label}}</button></sc-for></div></section>
<sc-if value="{{multi}}" hint-placeholder-val="{{ false }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Kalendarz cen: {{calName}}</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Każdy kwadrat to dzień przyjazdu z ceną za noc ({{losLabel}}, 2 osoby). Im ciemniejszy niebieski, tym drożej. Zielona ramka to najtańszy dzień, pomarańczowa to najdroższy. Pod ceną widać liczbę wolnych apartamentów. Cena za noc to najtańsza oferta Booking.com na cały pobyt, podzielona przez liczbę nocy. Przy długim pobycie liczą się też noce po zakończeniu okresu, a gdy najtańszy apartament jest zajęty choćby przez część pobytu, pokazuje się droższy.</p>
<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0 0 10px"><span style="font-size:14px;font-weight:600;color:#44506E;margin-right:4px">Pokaż obiekt:</span><sc-for list="{{calChips}}" as="c" hint-placeholder-count="3"><button type="button" onClick="{{c.pick}}" style="font:inherit;font-size:15px;font-weight:500;padding:7px 15px;border-radius:999px;cursor:pointer;border:1.5px solid {{c.border}};background:{{c.bg}};color:{{c.fg}}">{{c.label}}</button></sc-for></div>
'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:12px;font-size:13px;color:#44506E;align-items:center"><span style="display:inline-flex;align-items:center;gap:4px">tanio<sc-for list="{{heatLeg}}" as="h" hint-placeholder-count="5"><span style="display:inline-block;width:20px;height:14px;border-radius:3px;background:{{h.bg}}"></span></sc-for>drogo</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FFF4D6;border:1px solid #F0D488"></span>tylko inny pobyt</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FBE3E1;border:1px solid #F0B5B0"></span>brak oferty</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#E3E8F3;border:1px solid #C5CDE0"></span>zamknięte</span></div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:13px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{calCells}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:8px;background:{{c.bg}};border:1px solid {{c.bd}};box-shadow:{{c.sh}};padding:6px 6px 7px;min-height:66px;min-width:0"><div style="font-size:12px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:15px;font-weight:700;color:{{c.fg}};line-height:1.25">{{c.p}}</div><div style="font-size:11.5px;font-weight:600;color:{{c.fg2}};line-height:1.25">{{c.n}}</div></div></sc-for></div></section>
</sc-if>
<div style="display:flex;flex-wrap:wrap;gap:14px;margin-bottom:16px"><sc-for list="{{kpis}}" as="k" hint-placeholder-count="3"><div style="flex:1 1 260px;min-width:0;background:#fff;border:1px solid #DDE3F0;border-radius:14px;padding:18px 20px"><div style="font-size:30px;font-weight:800;line-height:1.1;color:{{k.color}}">{{k.value}}</div><div style="font-size:15px;color:#44506E;margin-top:6px">{{k.label}}</div></div></sc-for></div>
<sc-if value="{{hasPersonNote}}" hint-placeholder-val="{{ false }}"><div style="background:#FFF4D6;border-radius:12px;padding:12px 16px;margin:-4px 0 16px;font-size:15px;color:#4A3500">{{personNote}}</div></sc-if>
<sc-if value="{{duel}}" hint-placeholder-val="{{ true }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Ty kontra {{rivalName}}: najważniejsze wskaźniki</h2><p style="margin:0 0 14px;color:#44506E;font-size:15px">Wybrany okres, {{losLabel}}, 2 osoby. Wszystko z Booking.com.</p>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px"><sc-for list="{{duelTiles}}" as="t" hint-placeholder-count="4"><div style="min-width:0;border:1px solid #DDE3F0;border-radius:14px;padding:14px 16px;background:#fff"><div style="font-size:13px;font-weight:600;color:#6B7794;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{t.label}}</div><div style="font-size:30px;font-weight:800;line-height:1.15;margin-top:3px;color:{{t.col}};white-space:nowrap">{{t.big}}</div><div style="display:{{t.barDisp}};gap:2px;height:14px;border-radius:7px;overflow:hidden;margin-top:10px"><sc-for list="{{t.bar}}" as="b" hint-placeholder-count="3"><div title="{{b.t}}" style="flex:{{b.w}} 1 0;min-width:0;background:{{b.bg}}"></div></sc-for></div><div style="font-size:14px;color:#44506E;margin-top:8px;line-height:1.5">{{t.sub}}</div></div></sc-for></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Porównanie wszystkich metryk</h2><p style="margin:0 0 12px;color:#44506E;font-size:15px">Ostatnia kolumna pokazuje, jak wypadasz względem {{rivalName}}: pomarańczowy to drożej, zielony to taniej. Przy okresie na przełomie miesięcy średnią liczymy osobno dla każdego miesiąca, bo jedna średnia zasłania skok ceny.</p>'''+LOSBAR+'''
<div style="overflow-x:auto"><div style="min-width:640px">
<div style="display:grid;grid-template-columns:minmax(170px,1.5fr) minmax(120px,1fr) minmax(120px,1fr) minmax(150px,1.1fr);gap:8px;padding:0 0 8px;font-size:14px;font-weight:700;color:#44506E"><div></div><div style="color:#2450F0">Ty: {{ownShort}}</div><div style="color:#0E9F8E">{{rivalName}}</div><div>Różnica</div></div>
<sc-for list="{{duelRows}}" as="r" hint-placeholder-count="8"><div style="display:grid;grid-template-columns:minmax(170px,1.5fr) minmax(120px,1fr) minmax(120px,1fr) minmax(150px,1.1fr);gap:8px;padding:11px 0;border-top:1px solid #E3E8F3;align-items:center"><div><div style="font-weight:600;font-size:15px">{{r.label}}</div><div style="font-size:12.5px;color:#6B7794;line-height:1.35">{{r.hint}}</div></div><div><div style="font-size:18px;font-weight:700">{{r.you}}</div><div style="font-size:12.5px;color:#6B7794">{{r.youSub}}</div></div><div><div style="font-size:18px;font-weight:700">{{r.comp}}</div><div style="font-size:12.5px;color:#6B7794">{{r.compSub}}</div></div><div><span style="display:inline-block;font-size:14px;font-weight:700;padding:5px 12px;border-radius:999px;background:{{r.dbg}};color:{{r.dfg}}">{{r.diff}}</span></div></div></sc-for>
</div></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px">
<h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Cena za noc dzień po dniu: Ty i {{rivalName}}</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Każdy punkt to dzień przyjazdu. Cena za noc w zł, {{losLabel}}, 2 osoby. Różowe tło oznacza dzień bez Twojej oferty, szare to dni poza Twoim sezonem.</p>
'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 22px;margin-bottom:8px;font-size:15px"><span style="display:inline-flex;align-items:center;gap:7px"><span style="display:inline-block;width:18px;height:4px;border-radius:2px;background:#2450F0"></span>Ty: {{ownShort}}</span><span style="display:inline-flex;align-items:center;gap:7px"><span style="display:inline-block;width:18px;height:4px;border-radius:2px;background:#0E9F8E"></span>{{rivalName}}</span><span style="display:inline-flex;align-items:center;gap:7px"><span style="display:inline-block;width:18px;height:12px;border-radius:3px;background:#FBE3E1"></span>Brak Twojej oferty</span></div>
<div style="position:relative"><svg viewBox="0 0 700 330" width="100%" role="img" aria-label="Cena za noc: Twoja linia na tle pasma konkurencji, dzień po dniu" style="display:block;overflow:visible">
<sc-for list="{{gaps}}" as="r" hint-placeholder-count="2"><rect x="{{r.x}}" y="14" width="{{r.w}}" height="236" fill="{{r.fill}}"/></sc-for>
<sc-for list="{{grid}}" as="g" hint-placeholder-count="5"><line x1="64" x2="690" y1="{{g.y}}" y2="{{g.y}}" stroke="#E3E8F3" stroke-width="1"/></sc-for>
<sc-for list="{{cSegs}}" as="s" hint-placeholder-count="3"><polyline points="{{s.pts}}" fill="none" stroke="#0E9F8E" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></sc-for>
<sc-for list="{{segs}}" as="s" hint-placeholder-count="3"><polyline points="{{s.pts}}" fill="none" stroke="#2450F0" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></sc-for>
<sc-for list="{{cDots}}" as="p" hint-placeholder-count="20"><circle cx="{{p.cx}}" cy="{{p.cy}}" r="3.6" fill="#0E9F8E" stroke="#fff" stroke-width="1.5"><title>{{p.tip}}</title></circle></sc-for>
<sc-for list="{{dots}}" as="p" hint-placeholder-count="20"><circle cx="{{p.cx}}" cy="{{p.cy}}" r="3.6" fill="#2450F0" stroke="#fff" stroke-width="1.5"><title>{{p.tip}}</title></circle></sc-for>

<text x="64" y="7" font-size="13" font-weight="600" fill="#2B3654" font-family="Inter,sans-serif">Cena za noc (zł)</text>
<text x="377" y="320" text-anchor="middle" font-size="13" fill="#2B3654" font-family="Inter,sans-serif">Dzień przyjazdu (data i dzień tygodnia)</text></svg>
<sc-for list="{{grid}}" as="g" hint-placeholder-count="5"><div style="position:absolute;left:0;width:8.2%;top:{{g.pp}};transform:translateY(-50%);text-align:right;font-size:13px;color:#2B3654">{{g.label}}</div></sc-for>
<sc-for list="{{xlabels}}" as="x" hint-placeholder-count="10"><div style="position:absolute;left:{{x.pp}};top:81.5%;transform:translateX(-50%);text-align:center;line-height:1.25;white-space:nowrap"><div style="font-size:13px;color:#2B3654">{{x.d}}</div><div style="font-size:12px;color:#6B7794">{{x.w}}</div></div></sc-for></div>
<div style="margin-top:12px;background:#EAF1FF;border-left:4px solid #2450F0;border-radius:6px;padding:14px 18px;font-size:16px;color:#1B2F66"><strong style="font-weight:600">Jak to czytać:</strong> {{duelText}}</div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Kalendarze cen obok siebie</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Ta sama skala kolorów dla obu obiektów ({{duelScale}}): im ciemniej, tym drożej. Zielona ramka to najtańszy dzień, pomarańczowa najdroższy.</p>
'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:12px;font-size:13px;color:#44506E;align-items:center"><span style="display:inline-flex;align-items:center;gap:4px">tanio<sc-for list="{{heatLeg}}" as="h" hint-placeholder-count="5"><span style="display:inline-block;width:20px;height:14px;border-radius:3px;background:{{h.bg}}"></span></sc-for>drogo</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FFF4D6";border:1px solid #F0D488"></span>tylko inny pobyt</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FBE3E1;border:1px solid #F0B5B0"></span>brak oferty</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#E3E8F3;border:1px solid #C5CDE0"></span>zamknięte</span></div>
<div style="display:flex;flex-wrap:wrap;gap:22px"><div style="flex:1 1 400px;min-width:0"><div style="font-weight:700;font-size:16px;color:#2450F0;margin-bottom:6px">Ty: {{ownShort}}</div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:12px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{duelCalA}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:7px;background:{{c.bg}};border:1px solid {{c.bd}};box-shadow:{{c.sh}};padding:5px 5px 6px;height:70px;box-sizing:border-box;overflow:hidden;min-width:0"><div style="font-size:11.5px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:14px;font-weight:700;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{c.p}}</div><div style="font-size:11px;font-weight:600;color:{{c.fg2}};line-height:1.2">{{c.n}}</div></div></sc-for></div></div>
<div style="flex:1 1 400px;min-width:0"><div style="font-weight:700;font-size:16px;color:#0E9F8E;margin-bottom:6px">{{rivalName}}</div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:12px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{duelCalB}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:7px;background:{{c.bg}};border:1px solid {{c.bd}};box-shadow:{{c.sh}};padding:5px 5px 6px;height:70px;box-sizing:border-box;overflow:hidden;min-width:0"><div style="font-size:11.5px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:14px;font-weight:700;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{c.p}}</div><div style="font-size:11px;font-weight:600;color:{{c.fg2}};line-height:1.2">{{c.n}}</div></div></sc-for></div></div></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Mapa dostępności apartamentów</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">{{freeDesc}}</p>'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:12px;font-size:13px;color:#44506E;align-items:center"><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FBE3E1;border:1px solid #F0B5B0"></span>brak oferty</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FFF4D6;border:1px solid #F0D488"></span>tylko inny pobyt</span><sc-if value="{{freeCnt}}" hint-placeholder-val="{{ true }}"><span style="display:inline-flex;align-items:center;gap:4px">mało wolnych<sc-for list="{{freeLeg}}" as="h" hint-placeholder-count="5"><span style="display:inline-block;width:20px;height:14px;border-radius:3px;background:{{h.bg}}"></span></sc-for>dużo wolnych</span></sc-if><sc-if value="{{freeYes}}" hint-placeholder-val="{{ false }}"><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#5FBE8E"></span>jest oferta</span></sc-if><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#E3E8F3;border:1px solid #C5CDE0"></span>zamknięte</span></div>
<div style="display:flex;flex-wrap:wrap;gap:22px"><div style="flex:1 1 400px;min-width:0"><div style="font-weight:700;font-size:16px;color:#2450F0;margin-bottom:6px">Ty: {{ownShort}}</div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:12px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{duelFreeA}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:7px;background:{{c.bg}};border:1px solid {{c.bd}};padding:5px 5px 6px;height:70px;box-sizing:border-box;overflow:hidden;min-width:0"><div style="font-size:11.5px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:15px;font-weight:800;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{c.p}}</div><div style="font-size:11px;font-weight:600;color:{{c.fg2}};line-height:1.2">{{c.n}}</div></div></sc-for></div></div>
<div style="flex:1 1 400px;min-width:0"><div style="font-weight:700;font-size:16px;color:#0E9F8E;margin-bottom:6px">{{rivalName}}</div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:12px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{duelFreeB}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:7px;background:{{c.bg}};border:1px solid {{c.bd}};padding:5px 5px 6px;height:70px;box-sizing:border-box;overflow:hidden;min-width:0"><div style="font-size:11.5px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:15px;font-weight:800;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{c.p}}</div><div style="font-size:11px;font-weight:600;color:{{c.fg2}};line-height:1.2">{{c.n}}</div></div></sc-for></div></div></div>
<div style="margin-top:12px;background:#FFF4D6;border-radius:10px;padding:12px 16px;font-size:14px;color:#4A3500;line-height:1.5">{{freeNote}}</div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Kalendarz różnic: o ile jesteś droższy lub tańszy</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Każdy kwadrat to dzień przyjazdu. Procent pokazuje, o ile Twoja cena za noc jest wyższa (+) lub niższa (−) niż u {{rivalName}}. Pod spodem: Twoja cena / jego cena.</p>'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:12px;font-size:13px;color:#44506E;align-items:center"><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#6FC49A"></span>taniej niż konkurent</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#EEF1F8;border:1px solid #C5CDE0"></span>podobnie (różnica poniżej 3%)</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#F59A55"></span>drożej niż konkurent</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#FBE3E1;border:1px solid #F0B5B0"></span>brak Twojej oferty</span><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#E8EEFF;border:1px solid #B8C8F5"></span>tylko Ty masz ofertę</span></div>
<div style="display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px"><sc-for list="{{wdHead}}" as="h" hint-placeholder-count="7"><div style="text-align:center;font-size:13px;color:#44506E;font-weight:600">{{h.t}}</div></sc-for>
<sc-for list="{{duelDelta}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="border-radius:8px;background:{{c.bg}};border:1px solid {{c.bd}};padding:6px 6px 7px;height:80px;box-sizing:border-box;overflow:hidden;min-width:0"><div style="font-size:12px;color:{{c.fg2}}">{{c.d}}</div><div style="font-size:16px;font-weight:800;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{c.p}}</div><div style="font-size:11.5px;font-weight:600;color:{{c.fg2}};line-height:1.25">{{c.n}}</div></div></sc-for></div></section>
</sc-if>
<sc-if value="{{multi}}" hint-placeholder-val="{{ false }}">
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Obiekty w skrócie (wybrany okres)</h2>
'''+LOSBAR+''''''+SUMMARY.replace('<details','<details id="x1"',1)+'''</section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Mapa cen: Ty i konkurenci, dzień po dniu</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Każdy kwadrat to cena za noc (zł, {{losLabel}}, 2 osoby) w danym dniu przyjazdu. Skala kolorów jest wspólna dla wszystkich obiektów: im ciemniej, tym drożej. Zielona ramka to najtańszy dzień obiektu, pomarańczowa najdroższy. Szary „–” to dzień bez oferty na ten pobyt.</p>
'''+LOSBAR+'''
<div style="overflow-x:auto"><div style="min-width:{{mapMin}}">
<div style="display:flex;gap:2px"><sc-for list="{{mapHdr}}" as="h" hint-placeholder-count="31"><div style="flex:1 1 0;min-width:0;text-align:center;background:{{h.bg}};border-radius:4px;padding:2px 0"><div style="font-size:11px;font-weight:700;color:{{h.fg}}">{{h.d}}</div><div style="font-size:9px;color:{{h.fg}}">{{h.w}}</div></div></sc-for></div>
<sc-for list="{{mapRows}}" as="r" hint-placeholder-count="3"><div style="margin-top:14px"><div style="font-weight:600;font-size:15px;margin-bottom:4px">{{r.name}} <span style="font-weight:400;color:#44506E;font-size:13px">· {{r.sub}}</span></div><div style="display:flex;gap:2px"><sc-for list="{{r.cells}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="flex:1 1 0;min-width:0;height:34px;border-radius:4px;background:{{c.bg}};color:{{c.fg}};box-shadow:{{c.sh}};display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:600">{{c.t}}</div></sc-for></div></div></sc-for>
<div style="margin-top:18px"><div style="font-weight:600;font-size:15px;margin-bottom:4px">Twoja pozycja na tle konkurencji <span style="font-weight:400;color:#44506E;font-size:13px">· ▲ drożej niż każdy konkurent, ● w pasmie konkurencji, ▼ taniej niż każdy</span></div><div style="display:flex;gap:2px"><sc-for list="{{posCells}}" as="c" hint-placeholder-count="31"><div title="{{c.tip}}" style="flex:1 1 0;min-width:0;height:26px;border-radius:4px;background:{{c.bg}};color:{{c.fg}};display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:700">{{c.t}}</div></sc-for></div></div>
</div></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Ile kosztuje noc przy różnej długości pobytu?</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Najniższa i najwyższa cena za noc (zł) w wybranym okresie, osobno dla każdej długości pobytu, i średnia. „Brak oferty” zwykle znaczy, że to krócej niż minimalny pobyt albo terminy są zajęte. Ramka oznacza długość wybraną u góry.</p>
<div style="overflow-x:auto"><div style="min-width:620px">
<div style="display:grid;grid-template-columns:minmax(120px,1.1fr) repeat(5,minmax(0,1fr));gap:6px;margin-bottom:6px"><div></div><sc-for list="{{mHead}}" as="h" hint-placeholder-count="5"><div style="text-align:center;font-weight:700;font-size:14px;border-radius:8px;padding:5px 0;background:{{h.bg}}">{{h.t}}</div></sc-for></div>
<sc-for list="{{matRows}}" as="r" hint-placeholder-count="3"><div style="display:grid;grid-template-columns:minmax(120px,1.1fr) repeat(5,minmax(0,1fr));gap:6px;margin-bottom:6px;align-items:stretch"><div style="font-weight:600;font-size:15px;display:flex;align-items:center">{{r.name}}</div><sc-for list="{{r.cells}}" as="c" hint-placeholder-count="5"><div style="border:1.5px solid {{c.bd}};background:{{c.bg}};border-radius:10px;padding:8px 4px;text-align:center;min-width:0"><div style="font-weight:700;font-size:15px;color:{{c.fg}}">{{c.main}}</div><div style="font-size:12px;color:#44506E">{{c.sub}}</div></div></sc-for></div></sc-for>
</div></div></section>
<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px">
<h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Twoja cena na tle pasma konkurencji, dzień po dniu</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">Każdy punkt to dzień przyjazdu. Zielone pasmo to zakres od najtańszego do najdroższego konkurenta tego dnia. Cena za noc, {{losLabel}}, 2 osoby, w zł. Różowe tło oznacza dzień bez Twojej oferty przy tej długości pobytu.</p>
'''+LOSBAR+'''
<div style="display:flex;flex-wrap:wrap;gap:6px 22px;margin-bottom:8px;font-size:15px"><span style="display:inline-flex;align-items:center;gap:7px"><span style="display:inline-block;width:18px;height:12px;border-radius:3px;background:#CDE7DD"></span>Pasmo konkurencji</span><span style="display:inline-flex;align-items:center;gap:7px"><span style="display:inline-block;width:18px;height:4px;border-radius:2px;background:#2450F0"></span>Ty: {{ownShort}}</span><span style="display:inline-flex;align-items:center;gap:7px"><span style="display:inline-block;width:18px;height:12px;border-radius:3px;background:#FBE3E1"></span>Brak Twojej oferty</span></div>
<div style="position:relative"><svg viewBox="0 0 700 330" width="100%" role="img" aria-label="Cena za noc: Twoja linia na tle pasma konkurencji, dzień po dniu" style="display:block;overflow:visible">
<sc-for list="{{gaps}}" as="r" hint-placeholder-count="2"><rect x="{{r.x}}" y="14" width="{{r.w}}" height="236" fill="{{r.fill}}"/></sc-for>
<sc-for list="{{grid}}" as="g" hint-placeholder-count="5"><line x1="64" x2="690" y1="{{g.y}}" y2="{{g.y}}" stroke="#E3E8F3" stroke-width="1"/></sc-for>
<sc-for list="{{bands}}" as="b" hint-placeholder-count="3"><polygon points="{{b.pts}}" fill="#CDE7DD" stroke="none"/></sc-for>
<sc-for list="{{edges}}" as="e" hint-placeholder-count="6"><polyline points="{{e.pts}}" fill="none" stroke="#7FBFA5" stroke-width="1.5"/></sc-for>
<sc-for list="{{segs}}" as="s" hint-placeholder-count="3"><polyline points="{{s.pts}}" fill="none" stroke="#2450F0" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></sc-for>
<sc-for list="{{dots}}" as="p" hint-placeholder-count="20"><circle cx="{{p.cx}}" cy="{{p.cy}}" r="3.6" fill="#2450F0" stroke="#fff" stroke-width="1.5"><title>{{p.tip}}</title></circle></sc-for>

<text x="64" y="7" font-size="13" font-weight="600" fill="#2B3654" font-family="Inter,sans-serif">Cena za noc (zł)</text>
<text x="377" y="320" text-anchor="middle" font-size="13" fill="#2B3654" font-family="Inter,sans-serif">Dzień przyjazdu (data i dzień tygodnia)</text></svg>
<sc-for list="{{grid}}" as="g" hint-placeholder-count="5"><div style="position:absolute;left:0;width:8.2%;top:{{g.pp}};transform:translateY(-50%);text-align:right;font-size:13px;color:#2B3654">{{g.label}}</div></sc-for>
<sc-for list="{{xlabels}}" as="x" hint-placeholder-count="10"><div style="position:absolute;left:{{x.pp}};top:81.5%;transform:translateX(-50%);text-align:center;line-height:1.25;white-space:nowrap"><div style="font-size:13px;color:#2B3654">{{x.d}}</div><div style="font-size:12px;color:#6B7794">{{x.w}}</div></div></sc-for></div>
<div style="margin-top:12px;background:#EAF1FF;border-left:4px solid #2450F0;border-radius:6px;padding:14px 18px;font-size:16px;color:#1B2F66"><strong style="font-weight:600">Jak to czytać:</strong> nad pasmem jesteś droższy niż każdy z wybranych konkurentów, w pasmie jesteś w normie rynku, pod pasmem taniej niż wszyscy. {{bandText}}</div></section>
</sc-if>
<sc-if value="{{locked}}" hint-placeholder-val="{{ true }}"><section style="background:#0B1B3A;color:#fff;border-radius:18px;padding:28px;margin-bottom:16px"><h2 style="margin:0 0 6px;font-size:24px;font-weight:600">Odblokuj resztę raportu</h2><p style="margin:0 0 18px;color:#C9D3EC;font-size:17px">Wolne apartamenty dzień po dniu, wykres cena a długość pobytu, wpływ dnia tygodnia i zalecenia. Wyślemy też kopię na e-mail.</p>
<label for="mail" style="display:block;font-weight:600;font-size:16px;margin-bottom:6px">Twój e-mail</label><input id="mail" type="email" value="{{email}}" onInput="{{onEmail}}" placeholder="jan@mojobiekt.pl" style="width:100%;box-sizing:border-box;font:inherit;font-size:17px;padding:14px 16px;border:1.5px solid #9AA6C4;border-radius:12px;margin-bottom:14px;color:#0B1B3A;background:#fff">
<label style="display:flex;gap:10px;align-items:flex-start;font-size:15px;color:#C9D3EC;margin-bottom:16px;cursor:pointer"><input type="checkbox" checked="{{consent}}" onChange="{{onConsent}}" style="margin-top:4px;width:18px;height:18px;flex:none"><span>Chcę otrzymywać informacje o nowych narzędziach SmartPortier. Zgodę mogę wycofać w każdej chwili.</span></label>
<sc-if value="{{hasErr}}" hint-placeholder-val="{{ false }}"><p style="margin:0 0 12px;color:#FFB4B4;font-size:15px;font-weight:600">{{err}}</p></sc-if>
<button type="button" onClick="{{onUnlock}}" style="font:inherit;font-size:18px;font-weight:600;padding:15px 30px;border:0;border-radius:999px;background:#FFC53D;color:#0B1B3A;cursor:pointer">Pokaż cały raport</button><span style="margin-left:14px;font-size:15px"><a href="Main.dc.html#zapisz" style="color:#fff;text-decoration:underline">Albo umów 15 minut rozmowy</a></span></section></sc-if>

<div style="{{lockStyle}}" aria-hidden="{{lockedAttr}}">



<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Czy długi pobyt jest tańszy?</h2>
<p style="margin:0 0 12px;color:#44506E;font-size:15px">{{losDesc}}</p>
<div style="position:relative"><svg viewBox="0 0 700 290" width="100%" role="img" aria-label="Indeks ceny za noc wg długości pobytu" style="display:block;overflow:visible">
<sc-for list="{{lGrid}}" as="g" hint-placeholder-count="5"><line x1="56" x2="560" y1="{{g.y}}" y2="{{g.y}}" stroke="#E3E8F3" stroke-width="1"/></sc-for>
<sc-for list="{{lLines}}" as="s" hint-placeholder-count="6"><polyline points="{{s.pts}}" fill="none" stroke="{{s.color}}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/></sc-for>
<sc-for list="{{lDots}}" as="p" hint-placeholder-count="20"><circle cx="{{p.cx}}" cy="{{p.cy}}" r="4.5" fill="{{p.color}}" stroke="#fff" stroke-width="1.5"><title>{{p.tip}}</title></circle></sc-for>


<text x="14" y="130" transform="rotate(-90 14 130)" text-anchor="middle" font-size="12" fill="#44506E" font-family="Inter,sans-serif">indeks ceny za noc</text><text x="308" y="284" text-anchor="middle" font-size="12" fill="#44506E" font-family="Inter,sans-serif">Długość pobytu (liczba nocy)</text></svg>
<sc-for list="{{lGrid}}" as="g" hint-placeholder-count="5"><div style="position:absolute;left:0;width:7.4%;top:{{g.pp}};transform:translateY(-50%);text-align:right;font-size:13px;color:#2B3654">{{g.label}}</div></sc-for>
<sc-for list="{{lX}}" as="x" hint-placeholder-count="9"><div style="position:absolute;left:{{x.pp}};top:88%;transform:translateX(-50%);font-size:13px;color:#2B3654">{{x.t}}</div></sc-for>
<sc-for list="{{lLabels}}" as="t" hint-placeholder-count="3"><div style="position:absolute;left:81.5%;top:{{t.pp}};transform:translateY(-50%);font-size:13px;font-weight:600;color:{{t.color}};white-space:nowrap">{{t.text}}</div></sc-for></div>
<div style="margin-top:12px;background:#EAF1FF;border-left:4px solid #2450F0;border-radius:6px;padding:14px 18px;font-size:16px;color:#1B2F66"><strong style="font-weight:600">Co to znaczy:</strong> {{losText}}</div></section>



<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Zalecenia</h2><p style="margin:0 0 8px;color:#44506E;font-size:15px">Każde zalecenie wynika z danych z wybranego okresu. Podajemy, na czym się opiera i jak jest pewne.</p>
<sc-if value="{{hasGoal}}" hint-placeholder-val="{{ false }}"><p style="margin:0 0 6px;font-size:16px;font-weight:600;color:#1B3FB8">{{goalLine}}</p></sc-if><sc-for list="{{recs}}" as="r" hint-placeholder-count="3"><div style="border-top:1px solid #E3E8F3;padding:16px 0"><h3 style="margin:0 0 8px;font-size:19px;font-weight:600"><span style="display:inline-flex;width:28px;height:28px;border-radius:50%;background:#2450F0;color:#fff;align-items:center;justify-content:center;font-size:14px;font-weight:800;margin-right:10px">{{r.n}}</span>{{r.title}}</h3><p style="margin:0 0 8px"><span style="display:inline-block;font-size:13px;font-weight:600;padding:2px 12px;border-radius:999px;background:#E8EEFF;color:#1B3FB8">{{r.conf}}</span></p><p style="margin:0 0 6px;color:#44506E;font-size:16px">{{r.ev}}</p><p style="margin:0;font-size:16px;font-weight:600">Działanie: {{r.act}}</p></div></sc-for></section>
</div>
</sc-if>

<section style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:26px;margin-bottom:16px"><h2 style="margin:0 0 4px;font-size:22px;font-weight:600">Co jeszcze możemy sprawdzić?</h2><p style="margin:0 0 12px;color:#44506E;font-size:15px">To jest migawka z jednego skanu. Płatny monitoring dołoży to, czego jeden skan nie pokaże:</p>
<ul style="margin:0;padding-left:20px;color:#1B2F66;font-size:16px;line-height:1.8"><li><strong style="font-weight:600">Tempo wyprzedaży.</strong> Skan co tydzień pokaże, jak szybko znikają wolne terminy u Ciebie i u konkurencji.</li><li><strong style="font-weight:600">Alerty.</strong> Wiadomość, gdy konkurent zmieni cenę, zamknie termin albo zmieni minimalny pobyt.</li><li><strong style="font-weight:600">Podpowiedź ceny na każdy dzień</strong> na podstawie pasma konkurencji i wolnych apartamentów.</li><li><strong style="font-weight:600">Pobyty dla 4 i więcej osób</strong> oraz wpływ liczby gości na cenę.</li><li><strong style="font-weight:600">Cały sezon naraz</strong> z porównaniem do ubiegłego roku, gdy zbierzemy historię.</li><li><strong style="font-weight:600">Imprezy i święta</strong> nałożone na wykres, żeby zobaczyć, kiedy rynek drożeje.</li></ul>
<div style="margin-top:16px"><a href="Main.dc.html#zapisz" style="display:inline-block;padding:14px 26px;background:#2450F0;border-radius:999px;color:#fff;font-weight:600;font-size:17px;text-decoration:none">Daj znać, gdy ruszy monitoring</a></div></section>
<p style="margin:0;font-size:14px;color:#44506E">Ceny to oferty Booking.com za apartament za noc, pobrane przez TripAdvisor jednorazowo ({{gen}}). Brak oferty nie znaczy „zajęte”. Porównanie zakłada podobną wielkość apartamentów, czego narzędzie na razie nie weryfikuje.</p>
</sc-if>
</main>
</div>
</x-dc>
'''

script=r'''<script type="text/x-dc" data-dc-script data-props='{"$preview":{"width":1360,"height":5200}}'>
const D = __DATA__;
const LS = D.ls, NDAY = D.n;
const SLUGS = {'g815488-d15847702':'mikroklimat-apartament-1','g815488-d26578160':'wydma-las','g815488-d15661243':'corka-rybaka','g815488-d23791593':'blue-apart','g815488-d21387813':'sun-sea','g815488-d15734600':'marina-plaza','g815488-d21236696':'apartamenty-relax','g815488-d617599':'dom-zdrojowy-resort-spa','g815488-d4508810':'hotel-jastarnia','g815488-d23284300':'apartamenty-biale-piaski','g815488-d23269304':'apartamenty-zatoka'};
const WD = ['niedziela','poniedziałek','wtorek','środa','czwartek','piątek','sobota'];
const WS = ['Nd','Pn','Wt','Śr','Cz','Pt','So'];
const MN = ['','styczeń','luty','marzec','kwiecień','maj','czerwiec','lipiec','sierpień','wrzesień','październik','listopad','grudzień'];
const MG = ['stycznia','lutego','marca','kwietnia','maja','czerwca','lipca','sierpnia','września','października','listopada','grudnia'];
const COLORS = ['#2450F0','#B4430C','#0B6B5F','#6A3FB5'];
const norm = s => s.toLowerCase().replace(/ł/g,'l').replace(/[ąáà]/g,'a').replace(/ć/g,'c').replace(/ę/g,'e').replace(/ń/g,'n').replace(/ó/g,'o').replace(/ś/g,'s').replace(/[żź]/g,'z').replace(/[^a-z0-9]+/g,' ').trim();
const mean = a => a.reduce((x,y)=>x+y,0)/a.length;
const median = a => { const s=[...a].sort((x,y)=>x-y), m=s.length>>1; return s.length%2 ? s[m] : (s[m-1]+s[m])/2; };
const dateOf = i => new Date(2027,3,1+i,12);
const p2 = n => String(n).padStart(2,'0');
const dd = i => { const d=dateOf(i); return p2(d.getDate())+'.'+p2(d.getMonth()+1); };
const dlong = i => { const d=dateOf(i); return WD[d.getDay()]+' '+d.getDate()+' '+MG[d.getMonth()]; };
const idxOf = s => /^\d{4}-\d{2}-\d{2}$/.test(s) ? Math.round((new Date(+s.slice(0,4),+s.slice(5,7)-1,+s.slice(8,10),12)-dateOf(0))/86400000) : NaN;
const ds = i => WS[dateOf(i).getDay()].toLowerCase()+' '+dateOf(i).getDate()+'.'+p2(dateOf(i).getMonth()+1);
const isoOf = i => { const d=dateOf(i); return d.getFullYear()+'-'+p2(d.getMonth()+1)+'-'+p2(d.getDate()); };
const nl = n => n+(n===1?' noc':(n<5?' noce':' nocy'));
const pln = v => v==null ? '–' : Math.round(v).toLocaleString('pl-PL')+' zł';
const short = n => n.replace('Apartamenty ','').replace(' Resort & SPA','').replace(' (Apartament 1)','');
const price = (o,i,L) => o.p[i][LS.indexOf(L)];
const hasOffer = (o,i) => o.p[i].some(x=>x>0);
const minDay = (o,i) => { const k=o.p[i].findIndex(x=>x>0); return k<0?0:LS[k]; };
const msSegs=(o,a,b,skip)=>{ const out=[]; for(let i=a;i<=b;i++){ if(skip&&skip(i)) continue; if(!hasOffer(o,i)) continue; const m=minDay(o,i); const last=out[out.length-1]; if(last&&last.m===m) last.b=i; else out.push({m,a:i,b:i}); } return out; };
const msRange=s=>s.a===s.b?dd(s.a):dd(s.a)+'–'+dd(s.b);
const msBig=segs=>{ if(!segs.length) return 'brak ofert'; const mnv=Math.min(...segs.map(s=>s.m)); return 'od '+mnv+' nocy'; };
const msList=segs=>segs.map(s=>nl(s.m)+' ('+msRange(s)+')').join(', ');
const monthOf = i => dateOf(i).getMonth()+1;
const gapText = runs => { if(!runs.length) return 'Brak dni bez oferty.'; const t=runs.slice(0,6).map(r=>r.a===r.b?dd(r.a):dd(r.a)+'–'+dd(r.b)).join(', '); return 'Dni bez oferty: '+t+(runs.length>6?' i inne':'')+'.'; };
function stats(o,a,b,L,skip){
  const days=[]; for(let i=a;i<=b;i++) if(!(skip&&skip(i))) days.push(i);
  const off=days.filter(i=>hasOffer(o,i));
  const pd=days.filter(i=>price(o,i,L)>0);
  let mn=null,mx=null; pd.forEach(i=>{ const v=price(o,i,L); if(mn===null||v<price(o,mn,L)) mn=i; if(mx===null||v>price(o,mx,L)) mx=i; });
  const hist={}; off.forEach(i=>{ const m=minDay(o,i); hist[m]=(hist[m]||0)+1; });
  const mins=Object.keys(hist).map(k=>({L:+k,c:hist[k]})).sort((x,y)=>y.c-x.c);
  const discs=[]; [3,5,7,14].forEach(L2=>{ const v=[]; off.forEach(i=>{ const m=minDay(o,i); if(m&&m<L2&&price(o,i,L2)>0&&price(o,i,m)>0) v.push(price(o,i,L2)/price(o,i,m)-1); }); if(v.length>=3) discs.push({L:L2,pct:mean(v),n:v.length}); });
  const gaps=[]; let cur=null; days.forEach(i=>{ if(!hasOffer(o,i)){ if(cur&&cur.b===i-1) cur.b=i; else { cur={a:i,b:i}; gaps.push(cur);} } });
  return { days, off, pd, mn, mx, mean: pd.length?mean(pd.map(i=>price(o,i,L))):null, mins, discs, gaps, freeAvg: days.length?mean(days.map(i=>o.f[i])):0, freeMax: days.length?Math.max(...days.map(i=>o.f[i])):0 };
}
function niceAxis(lo,hi){ let step=25; for(;;){ const mn=Math.max(0,Math.floor(lo*0.95/step)*step); if(mn+4*step>=hi*1.02) return [mn,mn+4*step]; step+= step<100?25:50; } }
const lastOffer = o => { let l=-1; for(let i=0;i<NDAY;i++) if(hasOffer(o,i)) l=i; return l; };
const unitsOf = o => { const m=Math.max(...o.f); return m>=8 ? '8 lub więcej' : (m>0 ? 'co najmniej '+m : 'brak danych'); };
const monthAvg = (o,L) => { const out={}; for(let i=0;i<NDAY;i++){ const v=price(o,i,L); if(v>0){ const m=monthOf(i); (out[m]=out[m]||[]).push(v);} } const r={}; Object.keys(out).forEach(k=>r[k]=mean(out[k])); return r; };
function wdev(o,a,b,L){ const g=[[],[],[],[],[],[],[]]; for(let i=a;i<=b;i++){ const v=price(o,i,L); if(v>0) g[dateOf(i).getDay()].push(v); } const all=[].concat(...g); if(all.length<4) return null; const mu=mean(all); const order=[1,2,3,4,5,6,0]; return order.map(d=>g[d].length? mean(g[d])/mu-1 : null); }
class Component extends DCLogic {
  constructor(p){ super(p); this.state = { step:'link', url:'', urlErr:'', ownId:null, slugText:'', scanN:0, comps:[], from:'', to:'', rangeErr:'', los:7, email:'', consent:false, unlocked:false, err:'', noComp:false, placeText:'', tid:'', units:'', closed:false, cf:'', ct:'', persons:'', minSet:'', goal:'', calObj:0 }; }
  renderVals() {
    const self = this, S = this.state, fx = D.fx;
    const own = S.ownId ? D.props.find(x=>x.id===S.ownId) : D.props[0];
    const L = S.los, losLabel = 'pobyt '+nl(L);
    const aI = idxOf(S.from), bI = idxOf(S.to);
    let rangeErr = '';
    if (isNaN(aI)||isNaN(bI)) rangeErr='Wybierz datę początku.'; else if (aI<0||bI>NDAY-1) rangeErr='Wybierz początek między 1 kwietnia a 1 października 2027, żeby 31 dni mieściło się w sezonie.';
    const rangeOk = !rangeErr;
    const rangeEmpty = !S.from && !S.to;
    const unitsNum = (S.units!=='' && +S.units>0) ? Math.round(+S.units) : null;
    const cM0 = +S.cf, cM1 = +S.ct;
    const isClosed = i => S.closed && cM0>0 && cM1>0 && !(cM0<=cM1 ? (monthOf(i)>=cM0&&monthOf(i)<=cM1) : (monthOf(i)>=cM0||monthOf(i)<=cM1));
    const heat=['#EAF1FF','#C9DAFF','#93B2FF','#5A82F5','#2450F0'], heatFg=['#0B1B3A','#0B1B3A','#0B1B3A','#fff','#fff'];
    const hIdx=(v,lo2,hi2)=>hi2>lo2?Math.min(4,Math.floor((v-lo2)/(hi2-lo2)*5)):2;
    const mk=(items,key)=>items.map(([v,l])=>{ const on=S[key]===v; return { label:l, pick:()=>self.setState({[key]:on?'':v}), border:on?'#2450F0':'#9AA6C4', bg:on?'#2450F0':'#fff', fg:on?'#fff':'#0B1B3A' }; });
    const cardOf = (o,i,a,b) => {
      const skip = i===0 ? isClosed : null;
      const s = stats(o,a,b,L,skip), n=s.days.length;
      const hasP = s.mean!=null;
      const wd = wdev(o,a,b,L);
      let pNote='';
      if (hasP) {
        const mnv=price(o,s.mn,L), mxv=price(o,s.mx,L), sp=mxv-mnv;
        pNote = sp>0 ? 'Między najtańszym a najdroższym dniem jest '+pln(sp)+' różnicy (+'+Math.round(sp/mnv*100)+'%). ' : 'W tym okresie cena jest stała. ';
      }
      const top=s.mins[0];
      if (!hasP) pNote = s.off.length ? 'W tym okresie nie ma oferty na '+nl(L)+'. Najkrótszy pobyt, na jaki jest oferta: '+(top?nl(top.L):'brak danych')+'.' : 'W tym okresie nie ma żadnej oferty w Booking.com.';
      let minNote = '';
      if (top) { const fromTxt = top.L===1 ? 'od 1 nocy' : 'od '+nl(top.L);
        minNote = s.mins.length>1 ? 'W '+top.c+' z '+s.off.length+' dni z ofertą można zarezerwować pobyt '+fromTxt+'. W pozostałych dniach najkrótszy możliwy pobyt to '+s.mins.slice(1,3).map(x=>nl(x.L)+' ('+x.c+(x.c===1?' dzień':' dni')+')').join(', ')+'.' : 'W każdym dniu z ofertą można zarezerwować pobyt '+fromTxt+'.';
        const sg=msSegs(o,a,b,skip); if(sg.length>1) minNote='Pokazujemy najkrótszy. Wymagany minimalny pobyt zmienia się w tym okresie: '+msList(sg)+'.';
        minNote += ' Nie zależy od wybranej długości pobytu, tylko od dnia przyjazdu.'; }
      if (i===0 && S.minSet) { if (S.minSet==='x') minNote += ' Wpisałeś, że bywa różnie.'; else { minNote += ' Wpisałeś: '+nl(+S.minSet)+'.'; } }
      const unitsTxt = (i===0 && unitsNum) ? 'Apartamentów: '+unitsNum+' (podałeś)' : 'Apartamentów: '+unitsOf(o)+' (szacunek)';
      let freeNote = s.freeMax>=8 ? 'Limit pomiaru: więcej niż 8 naraz nie sprawdzamy. Pomiar dla pobytu na 7 nocy.' : 'Średnio dziennie, najwięcej '+s.freeMax+' jednocześnie. Pomiar dla pobytu na 7 nocy.';
      if (i===0 && unitsNum && s.freeMax<8 && n) { const occ=Math.max(0,Math.min(100,Math.round(100*(1-s.freeAvg/unitsNum)))); freeNote='Z '+unitsNum+' Twoich apartamentów wolnych jest średnio '+s.freeAvg.toFixed(1).replace('.',',')+', czyli zajętość to ok. '+occ+'%. Pomiar dla pobytu na 7 nocy.'; }
      const freeBig = !n ? '–' : (s.freeMax>=8 ? '8 lub więcej' : s.freeAvg.toFixed(1).replace('.',',')+' średnio');
      const offL=s.days.filter(i2=>price(o,i2,L)>0); const gapsL=[]; { let cur=null; s.days.forEach(i2=>{ if(!(price(o,i2,L)>0)){ if(cur&&cur.b===i2-1) cur.b=i2; else { cur={a:i2,b:i2}; gapsL.push(cur);} } }); }
      const gtxtL = gapsL.length ? gapText(gapsL).replace('Dni bez oferty: ','Brak oferty: ') : 'Oferta w każdym dniu.';
      const gtxt = s.gaps.length ? gapText(s.gaps).replace('Dni bez oferty: ','Brak ofert: ') : 'Oferta w każdym dniu.';
      return { name:short(o.name), losLabel:'pobyt '+nl(L), hbg:i===0?'#2450F0':'#F1F4FB', hfg:i===0?'#fff':'#0B1B3A',
        units:unitsTxt,
        price: hasP ? pln(s.mean)+' / noc' : 'brak oferty', pdisp: hasP?'flex':'none',
        pMinV: hasP?pln(price(o,s.mn,L)):'', pMinD: hasP?'przyjazd '+dlong(s.mn):'', pMaxV: hasP?pln(price(o,s.mx,L)):'', pMaxD: hasP?'przyjazd '+dlong(s.mx):'', pNote,
        minStay: top ? msBig(msSegs(o,a,b,skip)) : 'brak danych', minNote,
        discs: s.discs.length ? s.discs.map(d=>{ const neg=d.pct<-0.005, pos=d.pct>0.005; return { t:nl(d.L)+': '+(neg?'−'+Math.round(Math.abs(d.pct)*100)+'%':(pos?'dopłata +'+Math.round(d.pct*100)+'%':'bez rabatu')), bg:neg?'#E6F4EC':(pos?'#FFEBDD':'#EEF1F8'), fg:neg?'#0B6B5F':(pos?'#A33B00':'#44506E') }; }) : [{t:'brak lub za mało danych',bg:'#EEF1F8',fg:'#44506E'}],
        bestDisc: s.discs.length ? (Math.min(...s.discs.map(d=>d.pct))<-0.005 ? 'do −'+Math.round(Math.abs(Math.min(...s.discs.map(d=>d.pct)))*100)+'%' : 'brak rabatu') : 'brak danych',
        discNote:'Cena za noc względem pobytu minimalnego w tym samym dniu.',
        days: offL.length+' z '+n+' dni',
        strip: Array.from({length:b-a+1},(_,j)=>{ const d=a+j; const cl=skip&&skip(d); const okL=price(o,d,L)>0, ok=hasOffer(o,d); return { bg:cl?'#C5CDE0':(okL?'#2E9E6B':(ok?'#F0D488':'#F0B5B0')), tip:dlong(d)+': '+(cl?'zamknięte':(okL?'jest oferta na '+nl(L):(ok?'brak oferty na '+nl(L)+', jest na inny pobyt':'brak jakiejkolwiek oferty'))) }; }),
        availNote:'Tyle dni jest aktualnie wolnych w '+(i===0?'Twoim':'tym')+' obiekcie na Booking.com na pobyt '+nl(L)+'. '+gtxtL+' Na dowolny pobyt oferta jest w '+s.off.length+' z '+n+' dniach. Przy innej długości pobytu liczba się zmienia: dłuższy pobyt wymaga, by wszystkie noce były wolne, a krótszy niż minimalny nie ma oferty.',
        free: freeBig, freeNote };
    };
    const buildCal = (oc,skC,a,b,scl,compact) => {
      const stc=stats(oc,a,b,L,skC);
      const cp=stc.pd.map(i=>price(oc,i,L)); let cmin=cp.length?Math.min(...cp):0, cmax=cp.length?Math.max(...cp):0; if(scl){ cmin=scl.lo; cmax=scl.hi; }
      const off0=(dateOf(a).getDay()+6)%7; const cells=[]; for(let k=0;k<off0;k++) cells.push({d:'',p:'',n:'',bg:'transparent',bd:'transparent',sh:'none',fg:'#0B1B3A',fg2:'#44506E',tip:''});
      for(let i=a;i<=b;i++){ const pv=price(oc,i,L), m=minDay(oc,i); let c;
        if(skC&&skC(i)) c={ bg:'#E3E8F3', bd:'#C5CDE0', sh:'none', fg:'#44506E', fg2:'#44506E', p:'zamknięte', n:'', tip:dlong(i)+': poza sezonem (zamknięte)' };
        else if(pv>0){ const h=hIdx(pv,cmin,cmax), isMin=i===stc.mn&&cmax>cmin, isMax=i===stc.mx&&cmax>cmin; c={ bg:heat[h], bd:'transparent', sh:isMin?'inset 0 0 0 3px #1E8E5A':(isMax?'inset 0 0 0 3px #D9480F':'none'), fg:heatFg[h], fg2:h>=3?'#E6ECFF':'#44506E', p:pln(pv), n:compact?(isMin?'▼ min':(isMax?'▲ max':'')):(isMin?'▼ najtaniej':(isMax?'▲ najdrożej':(oc.f[i]>=8?'8+':oc.f[i])+' wolnych')), tip:dlong(i)+': '+pln(pv)+' za noc, wolnych apartamentów: '+(oc.f[i]>=8?'8 lub więcej':oc.f[i])+(isMin?' (najtańszy dzień)':(isMax?' (najdroższy dzień)':'')) }; }
        else if(m>0) c={ bg:'#FFF4D6', bd:'#F0D488', sh:'none', fg:'#0B1B3A', fg2:'#44506E', p:'min. '+m, n:(m===1?'noc':(m<5?'noce':'nocy')), tip:dlong(i)+': brak oferty na '+nl(L)+', najkrótszy pobyt: '+nl(m) };
        else c={ bg:'#FBE3E1', bd:'#F0B5B0', sh:'none', fg:'#0B1B3A', fg2:'#44506E', p:'brak', n:'oferty', tip:dlong(i)+': brak jakiejkolwiek oferty' };
        cells.push({...c,d:dateOf(i).getDate()+' '+MG[dateOf(i).getMonth()].slice(0,3)}); }
      return cells;
    };
    const pBigStr = rangeOk ? (()=>{ const da=dateOf(aI), db=dateOf(bI); return da.getMonth()===db.getMonth() ? da.getDate()+'–'+db.getDate()+' '+MG[db.getMonth()]+' '+db.getFullYear() : da.getDate()+' '+MG[da.getMonth()]+' – '+db.getDate()+' '+MG[db.getMonth()]+' '+db.getFullYear(); })() : '';
    const rangeInfo = rangeOk ? ('Analizujemy: '+pBigStr) : '';
    const PRE = [['Od 15 kwietnia (majówka)','2027-04-15'],['Od 1 czerwca','2027-06-01'],['Od 1 lipca','2027-07-01'],['Od 1 sierpnia','2027-08-01'],['Od 15 sierpnia','2027-08-15'],['Od 1 września','2027-09-01']];
    const STEPS = ['Odczytujemy obiekt z adresu Tripadvisor','Sprawdzamy, czy obiekt ma oferty w Booking.com','Sprawdzamy pobyty na 1 do 14 nocy','Odczytujemy ceny i rabaty','Szacujemy liczbę apartamentów'];
    const IDX = {link:0,confirm:0,notfound:0,scan:0,setup:1,diag:2,comp:3,loading:4,report:4};
    const base = {
      gen:D.gen, own:{id:own.id,name:own.name}, slugText:S.slugText, ownShort:short(own.name), losLabel,
      title: ({link:'Sprawdź swój obiekt i ceny konkurencji',confirm:'Potwierdź obiekt',notfound:'Nie znaleźliśmy obiektu',scan:'Sprawdzamy Twój obiekt',setup:'Okres i dane o Twoim obiekcie',diag:'Diagnoza Twojego obiektu',comp:'Wybierz konkurenta',loading:'Raport',report:'Raport: Twoje ceny na tle konkurencji'})[S.step],
      crumbs: ['1. Obiekt','2. Dane','3. Diagnoza','4. Konkurent','5. Raport'].map((l,i)=>({label:l,bg:i===IDX[S.step]?'#2450F0':(i<IDX[S.step]?'#D6E0FF':'#E3E8F3'),fg:i===IDX[S.step]?'#fff':'#44506E'})),
      isLink:S.step==='link', isConfirm:S.step==='confirm', isNotFound:S.step==='notfound', isScan:S.step==='scan', isDiag:S.step==='diag', isSetup:S.step==='setup', isSetupOrDiag:S.step==='diag'||S.step==='setup', isComp:S.step==='comp', isLoading:S.step==='loading', isReport:S.step==='report',
      url:S.url, hasUrlErr:!!S.urlErr, urlErr:S.urlErr, onUrl:(e)=>self.setState({url:e.target.value,urlErr:''}),
      testChips: D.props.map(p=>({label:short(p.name), pick:()=>self.setState({url:'https://www.tripadvisor.com/Hotel_Review-'+p.id+'-Reviews-'+p.name.replace(/[^A-Za-z0-9]+/g,'_').replace(/^_|_$/g,'')+'-Jastarnia_Pomerania_Province_Northern_Poland.html',urlErr:''})})),
      onFind:()=>{
        const m = S.url.match(/tripadvisor\.[a-z.]+\/Hotel_Review-g(\d+)-d(\d+)-Reviews-([^\/?#]+?)\.html/i);
        if(!m){ self.setState({urlErr:'To nie wygląda na adres strony obiektu na Tripadvisor. Adres powinien zawierać „Hotel_Review”. Otwórz stronę swojego obiektu i skopiuj adres z paska przeglądarki.'}); return; }
        const id='g'+m[1]+'-d'+m[2], parts=m[3].split('-'), nm=parts[0].replace(/_/g,' '), pl=(parts[1]||'').split('_').filter(Boolean);
        const place = pl.length ? pl[0]+(pl.length>1 ? ', '+pl.slice(1).join(' ') : '') : '';
        const p = D.props.find(x=>x.id===id);
        self.setState({step:p?'confirm':'notfound', ownId:p?p.id:null, slugText:nm, placeText:place, tid:id});
      },
      onToLink:()=>self.setState({step:'link',scanN:0}),
      onYes:()=>{ self.setState({step:'scan',scanN:0,comps:[]}); [1,2,3,4,5].forEach(k=>setTimeout(()=>self.setState({scanN:k}),k*600)); setTimeout(()=>self.setState({step:'setup'}),5*600+400); },
      scanTitle:'Szybki skan: '+own.name,
      scanSteps: STEPS.map((l,i)=>({ label:l, mark:i<S.scanN?'✓':String(i+1), bg:i<S.scanN?'#2E9E6B':'#9AA6C4', fg:i<S.scanN?'#0B1B3A':'#44506E' })),
      periodBig: rangeOk ? (()=>{ const da=dateOf(aI), db=dateOf(bI); return da.getMonth()===db.getMonth() ? da.getDate()+'–'+db.getDate()+' '+MG[db.getMonth()]+' '+db.getFullYear() : da.getDate()+' '+MG[da.getMonth()]+' – '+db.getDate()+' '+MG[db.getMonth()]+' '+db.getFullYear(); })() : '', periodDays: rangeOk?(bI-aI+1):0, diagColor:'#2450F0', diagHeadline:'', diagBars:false, diagNone:false, canGo:false, cantGo:false, cards:[], rangeOk,
      goBg:rangeOk?'#2450F0':'#6F7C9C', periodText:rangeOk?(dlong(aI)+' do '+dlong(bI)+' ('+(bI-aI+1)+' dni)'):'nie wybrano',
      units:S.units, onUnits:(e)=>self.setState({units:e.target.value}),
      closedChips:[[false,'Cały rok'],[true,'Sezonowo']].map(([v,l])=>({label:l,pick:()=>self.setState({closed:v}),border:S.closed===v?'#2450F0':'#9AA6C4',bg:S.closed===v?'#2450F0':'#fff',fg:S.closed===v?'#fff':'#0B1B3A'})),
      showClosed:S.closed, cf:S.cf, ct:S.ct, onCf:(e)=>self.setState({cf:e.target.value}), onCt:(e)=>self.setState({ct:e.target.value}),
      cfOpts:[{v:'',t:'wybierz miesiąc',sel:S.cf===''}].concat([1,2,3,4,5,6,7,8,9,10,11,12].map(m=>({v:String(m),t:MN[m],sel:S.cf===String(m)}))), ctOpts:[{v:'',t:'wybierz miesiąc',sel:S.ct===''}].concat([1,2,3,4,5,6,7,8,9,10,11,12].map(m=>({v:String(m),t:MN[m],sel:S.ct===String(m)}))),
      persChips:mk([['2','2 osoby'],['4','3–4 osoby'],['6','5–6 osób'],['8','7 i więcej']],'persons'),
      minChips:mk([['1','Nie, od 1 nocy'],['2','2 noce'],['3','3 noce'],['5','5 nocy'],['7','7 nocy'],['x','Różnie']],'minSet'),
      goalChips:mk([['price','Wyższa cena'],['occ','Więcej rezerwacji'],['both','Równowaga']],'goal'),
      hasGoal:!!S.goal, goalLine:({price:'Twój cel: wyższa cena. Szukamy miejsca na podwyżkę.',occ:'Twój cel: więcej rezerwacji. Szukamy miejsc, w których cena lub warunki mogą Cię blokować.',both:'Twój cel: równowaga ceny i obłożenia.'})[S.goal]||'',
      hasPersonNote:+S.persons>2, personNote:'Porównujemy ceny za apartament dla 2 osób, a Twój apartament mieści zwykle '+(S.persons==='8'?'7 i więcej osób':({'4':'3–4 osoby','6':'5–6 osób'})[S.persons])+'. Cena dla większej grupy może być inna. W płatnej wersji sprawdzamy też pobyty dla 4 i więcej osób.',
      ownPlace:S.placeText, tid:S.tid, ownInitial:short(own.name).slice(0,1).toUpperCase(), needPeriod:!rangeOk, needDisp:rangeOk?'none':'inline', hasDiag:false, dTiles:[], insights:[],
      calName:'', calChips:[], heatLeg:heat.map(bg=>({bg})), mapHdr:[], mapRows:[], mapMin:'620px', posCells:[], mHead:[], matRows:[],
      onToComp:()=>{ if(!rangeOk) return; const cand = D.props.filter(p=>p.id!==own.id && p.active).slice(0,1).map(p=>p.id); self.setState({step:'comp',comps:S.comps.filter(x=>x!==own.id).length?S.comps.filter(x=>x!==own.id).slice(0,1):cand,noComp:false}); },
      onToDiag:()=>self.setState({step:'diag'}), onToSetup:()=>self.setState({step:'setup'}), onAnalyze:()=>{ if(!rangeOk){ self.setState({}); return; } self.setState({step:'diag'}); window.scrollTo&&window.scrollTo(0,0); },
      monthOpts:[{v:'',t:'wybierz miesiąc',sel:![4,5,6,7,8,9,10].some(m=>S.from==='2027-'+p2(m)+'-01')}].concat([4,5,6,7,8,9,10].map(m=>({v:'2027-'+p2(m)+'-01',t:'Od 1 '+MG[m-1]+' 2027',sel:S.from==='2027-'+p2(m)+'-01'}))), onMonth:(e)=>{ const v=e.target.value, i=idxOf(v); self.setState({from:v,to:isNaN(i)?'':isoOf(i+30)}); },
      presets: PRE.map(([l,f])=>{ const on=S.from===f; return { label:l, pick:()=>self.setState({from:f,to:isoOf(idxOf(f)+30)}), border:on?'#2450F0':'#9AA6C4', bg:on?'#2450F0':'#fff', fg:on?'#fff':'#0B1B3A' }; }),
      from:S.from, to:S.to, onFrom:(e)=>{ const v=e.target.value, i=idxOf(v); self.setState({from:v,to:isNaN(i)?'':isoOf(i+30)}); }, rangeInfo, hasRangeErr:!!rangeErr&&!rangeEmpty, rangeErr,
      duel:false, multi:true, rivalName:'', duelTiles:[], duelRows:[], duelCalA:[], duelCalB:[], duelFreeA:[], duelFreeB:[], freeLeg:[], freeNote:'', freeDesc:'', freeCnt:true, freeYes:false, duelDelta:[], cSegs:[], cDots:[], duelText:'', duelScale:'',
      compRows:[], hasHidden:false, hiddenText:'', reportBg:(S.comps.length&&rangeOk)?'#2450F0':'#6F7C9C', noComp:S.noComp,
      onReport:()=>{ if(!rangeOk) return; if(!S.comps.length){ self.setState({noComp:true}); return; } self.setState({step:'loading',unlocked:false,err:''}); setTimeout(()=>self.setState({step:'report'}),1100); },
      email:S.email, consent:S.consent, hasErr:!!S.err, err:S.err,
      onEmail:(e)=>self.setState({email:e.target.value,err:''}), onConsent:(e)=>self.setState({consent:e.target.checked,err:''}),
      onUnlock:()=>{ if(!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(S.email)){ self.setState({err:'Wpisz poprawny adres e-mail.'}); return; } if(!S.consent){ self.setState({err:'Zaznacz zgodę, żebyśmy mogli wysłać raport.'}); return; } self.setState({unlocked:true,err:''}); },
      locked:!S.unlocked, lockStyle:S.unlocked?'':'filter:blur(7px);pointer-events:none;user-select:none;', lockedAttr:S.unlocked?'false':'true',
      metaLine:'', verdict:'', kpis:[], losChips:[2,3,5,7,14].map(n=>({label:nl(n),pick:()=>self.setState({los:n}),border:n===L?'#2450F0':'#9AA6C4',bg:n===L?'#2450F0':'#fff',fg:n===L?'#fff':'#0B1B3A'})),
      gaps:[], grid:[], bands:[], edges:[], segs:[], dots:[], xlabels:[], bandText:'', wdHead:['Pn','Wt','Śr','Cz','Pt','So','Nd'].map(t=>({t})), calCells:[], freeRows:[], lGrid:[], lLines:[], lDots:[], lLabels:[], lX:[], losText:'', wdRows:[], wdText:'', recs:[]
    };
    if (S.step==='diag'||S.step==='setup') {
      base.cantGo=!own.active; base.diagNone=!own.active;
      if (own.active) {
        base.diagBars=true; base.canGo=S.step==='diag';
        if (rangeOk && S.step==='diag') {
          const s0=stats(own,aI,bI,L,isClosed), c0=cardOf(own,0,aI,bI), nn=s0.days.length, top=s0.mins[0], hasP=s0.mean!=null;
          base.hasDiag=true;
          base.calName=short(own.name); base.calCells=buildCal(own,isClosed,aI,bI); base.calChips=[];
          base.diagHeadline = hasP ? short(own.name)+': średnio '+pln(s0.mean)+' za noc ('+losLabel+'), od '+pln(price(own,s0.mn,L))+' do '+pln(price(own,s0.mx,L))+'. Minimalny pobyt '+(top?(top.L===1?'od 1 nocy':'ok. '+nl(top.L)):'brak danych')+', oferta w '+s0.off.length+' z '+nn+' dni.' : short(own.name)+': w tym okresie nie ma oferty na '+losLabel+'. Najkrótszy pobyt, na jaki jest oferta: '+(top?nl(top.L):'brak danych')+'.';
          base.dTiles=[
            { label:'Średnia cena za noc', big:hasP?pln(s0.mean):'brak oferty', stripDisp:'none', strip:[], pills:[], mmDisp:hasP?'flex':'none', mnV:c0.pMinV, mnD:c0.pMinD, mxV:c0.pMaxV, mxD:c0.pMaxD, sub:hasP?'Cena za noc przy pobycie '+nl(L)+', dla 2 osób.':c0.pNote },
            { label:'Minimalny pobyt', big:c0.minStay, stripDisp:'none', strip:[], pills:[], mmDisp:'none', mnV:'', mnD:'', mxV:'', mxD:'', sub:c0.minNote },
            { label:'Dostępne terminy', big:c0.days, stripDisp:'flex', strip:c0.strip, pills:[], mmDisp:'none', mnV:'', mnD:'', mxV:'', mxD:'', sub:c0.availNote },
            { label:'Rabaty za dłuższy pobyt', big:c0.bestDisc, stripDisp:'none', strip:[], pills:c0.discs.map(d=>({t:d.t,bg:d.bg,fg:d.fg})), mmDisp:'none', mnV:'', mnD:'', mxV:'', mxD:'', sub:c0.discNote }
          ];
          const ins=[]; const TONE={good:['#E6F4EC','#0B6B5F','✓'],warn:['#FFF4D6','#8F4A00','!'],info:['#E8EEFF','#1B3FB8','i']};
          const add=(tone,title,text)=>ins.push({title,text,bg:TONE[tone][0],fg:TONE[tone][1],icon:TONE[tone][2]});
          if (!s0.gaps.length) add('info','Wszystkie dni są wolne','W całym okresie gość może zarezerwować przyjazd każdego dnia, czyli na Booking.com nic jeszcze nie jest zajęte.');
          else add('good','Brak ofert: '+(nn-s0.off.length)+' z '+nn+' dni', gapText(s0.gaps).replace('Dni bez oferty: ','')+' To prawdopodobnie dni już zarezerwowane. Booking.com nie pozwala odróżnić rezerwacji od zablokowanego kalendarza.');
          if (hasP) { const mnv=price(own,s0.mn,L), mxv=price(own,s0.mx,L), sp=(mxv-mnv)/mnv;
            if (sp<0.03) add('info','Cena prawie stała w całym okresie','Różnica między najtańszym a najdroższym dniem to '+pln(mxv-mnv)+' (+'+Math.round(sp*100)+'%). Po porównaniu z konkurencją zobaczysz, czy rynek w tym czasie się różnicuje.');
            else add('info','Cena zmienia się w okresie o '+Math.round(sp*100)+'%','Od '+pln(mnv)+' ('+dlong(s0.mn)+') do '+pln(mxv)+' ('+dlong(s0.mx)+').'); }
          if (top) { const mm = S.minSet && S.minSet!=='x' && +S.minSet!==top.L;
            if (mm) add('info','Minimalny pobyt: wpisałeś '+nl(+S.minSet),'W Booking.com widać u Ciebie najkrócej '+nl(Math.min(...msSegs(own,aI,bI,isClosed).map(x=>x.m)))+(msSegs(own,aI,bI,isClosed).length>1?' (zmienia się w okresie: '+msList(msSegs(own,aI,bI,isClosed))+')':'')+'.');
            else if (msSegs(own,aI,bI,isClosed).length>1) add('info','Minimalny pobyt zmienia się w okresie', msList(msSegs(own,aI,bI,isClosed))+'.');
            else add('info','Minimalny pobyt: '+(top.L===1?'1 noc':nl(top.L)), top.L>=5 ? 'Krótsze pobyty nie mają oferty. Przy długim minimum zawężasz grono gości, więc sprawdź, czy to celowe w tym okresie.' : 'Krótsze pobyty nie mają oferty w tym okresie.'); }
          const negD=s0.discs.filter(d=>d.pct<-0.005), posD=s0.discs.filter(d=>d.pct>0.005);
          if (negD.length) add('good','Masz rabaty za dłuższy pobyt', negD.map(d=>nl(d.L)+' −'+Math.round(Math.abs(d.pct)*100)+'%').join(', ')+' względem pobytu minimalnego.');
          else if (s0.discs.length) add('warn','Brak rabatów za dłuższy pobyt','Przy dłuższym pobycie cena za noc jest taka sama lub wyższa. Rabat tygodniowy to częsta praktyka, którą możesz rozważyć.');
          if (posD.length) add('warn','Dopłata przy dłuższym pobycie', posD.map(d=>nl(d.L)+' +'+Math.round(d.pct*100)+'%').join(', ')+'. Często to różnica typu pokoju, nie dopłata.');
          base.insights=ins.slice(0,7);
        } else base.diagHeadline='';
      }
    }
    if (S.step==='comp') {
      const others = D.props.filter(p=>p.id!==own.id);
      base.compRows = others.filter(p=>p.active).map(p=>{ const on=S.comps.includes(p.id); const ca=rangeOk?aI:0, cb=rangeOk?bI:NDAY-1; const s=stats(p,ca,cb,7); return { name:short(p.name), sub:(s.mn!=null?'Cena za noc (7 nocy) w okresie: od '+pln(price(p,s.mn,7))+' do '+pln(price(p,s.mx,7)):'Brak ofert na 7 nocy w okresie')+' · minimalny pobyt najczęściej: '+(s.mins[0]?(s.mins[0].L===1?'od 1 nocy':nl(s.mins[0].L)):'brak danych')+' · dostępne terminy: '+s.off.length+' z '+s.days.length, pick:()=>{ self.setState({comps:[p.id],noComp:false}); }, border:on?'#2450F0':'#C5CDE0', bg:on?'#F6F8FF':'#fff', box:on?'#2450F0':'#fff', mark:on?'●':'' }; });
      const hid = others.filter(p=>!p.active);
      base.hasHidden=hid.length>0; base.hiddenText='Pominęliśmy obiekty bez żadnej oferty w Booking.com na sezon 2027: '+hid.map(p=>short(p.name)).join(', ')+'.';
    }
    if (S.step==='report' && rangeOk && own.active) {
      const usable = S.comps.map(id=>D.props.find(x=>x.id===id)).filter(o=>o && o.active);
      const objs=[own].concat(usable), a=aI, b=bI, n=b-a+1;
      base.metaLine = short(own.name)+' vs '+usable.map(c=>short(c.name)).join(', ')+' · '+dlong(a)+' do '+dlong(b)+' · '+losLabel+' · 2 osoby · Booking.com';
      base.cards = objs.map((o,i)=>cardOf(o,i,a,b));
      const so = stats(own,a,b,L,isClosed), sc = usable.map(c=>stats(c,a,b,L));
      // KPI i werdykt
      const ratios=[]; for(let i=a;i<=b;i++){ const ov=price(own,i,L); const cv=usable.map(c=>price(c,i,L)).filter(x=>x>0); if(ov>0 && cv.length===usable.length) ratios.push(ov/mean(cv)); }
      const r = ratios.length?median(ratios):null;
      const p0 = x => Math.round(Math.abs(x)*100);
      let verdict='Za mało wspólnych dni z cenami, żeby porównać ceny w tym okresie.';
      if (r!=null) { const g=r-1; verdict = Math.abs(g)<0.07 ? 'W wybranym okresie Twoje ceny są zbliżone do '+(usable.length===1?'cen konkurenta':'średniej wybranych konkurentów')+' ('+losLabel+').' : 'W wybranym okresie Twoje ceny są ok. '+p0(g)+'% '+(g>0?'wyższe':'niższe')+' niż '+(usable.length===1?'u konkurenta':'średnia wybranych konkurentów')+' ('+losLabel+').'; }
      base.verdict=verdict;
      const tm = x => x.mins[0] ? (x.mins[0].L===1?'od 1 nocy':'ok. '+nl(x.mins[0].L)) : 'brak ofert';
      base.kpis=[
        { value:r!=null?((r-1)>=0?'+':'−')+p0(r-1)+'%':'–', label:(usable.length===1?'Twoja cena względem konkurenta':'Twoja cena względem średniej konkurentów')+(ratios.length?' (typowy dzień = mediana z '+ratios.length+' porównanych dni)':''), color:r!=null&&Math.abs(r-1)>=0.07?'#8F4A00':'#0B1B3A' },
        { value:so.off.length+' z '+so.days.length, label:'dni, w których gość może zarezerwować u Ciebie pobyt (konkurenci: '+sc.map(x=>x.off.length+' z '+n).join(' i ')+')', color:'#0B1B3A' },
        { value:msBig(msSegs(own,a,b,isClosed)), label:'Twój minimalny pobyt'+(msSegs(own,a,b,isClosed).length>1?', zmienia się: '+msList(msSegs(own,a,b,isClosed)):' w tym okresie')+' (konkurenci: '+usable.map(c=>{ const g=msSegs(c,a,b); return g.length>1?msList(g):msBig(g); }).join(' i ')+')', color:'#0B1B3A' }
      ];
      // pasmo dzień po dniu
      const ownP=[], lo=[], hi=[], vals=[];
      for(let j=0;j<n;j++){ const i=a+j; const ov=price(own,i,L); ownP[j]=ov>0?ov:null; const cv=usable.map(c=>price(c,i,L)).filter(x=>x>0); lo[j]=cv.length?Math.min(...cv):null; hi[j]=cv.length?Math.max(...cv):null; if(ov>0) vals.push(ov); cv.forEach(x=>vals.push(x)); }
      if (!vals.length) vals.push(100,200);
      const [ymin,ymax]=niceAxis(Math.min(...vals),Math.max(...vals));
      const Lp=64,Rp=690,T=14,B=250, slot=(Rp-Lp)/n;
      const X=j=>Lp+(j+0.5)*slot, Y=v=>T+(B-T)*(1-(v-ymin)/(ymax-ymin));
      const f=(x,y)=>x.toFixed(1)+','+y.toFixed(1);
      base.grid=[0,1,2,3,4].map(k=>{ const v=ymin+(ymax-ymin)*k/4; return { y:Y(v).toFixed(1), pp:(Y(v)/330*100).toFixed(2)+'%', ty:(Y(v)+4).toFixed(1), label:Math.round(v).toLocaleString('pl-PL') }; });
      const runs=(arr)=>{ const out=[]; let cur=[]; arr.forEach((v,j)=>{ if(v!=null) cur.push(j); else { if(cur.length) out.push(cur); cur=[]; } }); if(cur.length) out.push(cur); return out; };
      runs(lo).forEach(rj=>{ if(rj.length>1){ base.bands.push({pts:rj.map(j=>f(X(j),Y(hi[j]))).concat(rj.slice().reverse().map(j=>f(X(j),Y(lo[j])))).join(' ')}); base.edges.push({pts:rj.map(j=>f(X(j),Y(hi[j]))).join(' ')}); base.edges.push({pts:rj.map(j=>f(X(j),Y(lo[j]))).join(' ')}); } else { const j=rj[0]; base.bands.push({pts:[f(X(j)-slot*0.35,Y(hi[j])),f(X(j)+slot*0.35,Y(hi[j])),f(X(j)+slot*0.35,Y(lo[j])),f(X(j)-slot*0.35,Y(lo[j]))].join(' ')}); } });
      runs(ownP).forEach(rj=>{ if(rj.length>1) base.segs.push({pts:rj.map(j=>f(X(j),Y(ownP[j]))).join(' ')}); });
      base.dots=ownP.map((v,j)=>v==null?null:{ cx:X(j).toFixed(1), cy:Y(v).toFixed(1), tip:dlong(a+j)+': '+pln(v)+' za noc'+(lo[j]!=null?' (konkurenci: '+pln(lo[j])+(hi[j]!==lo[j]?' do '+pln(hi[j]):'')+')':'') }).filter(Boolean);
      ownP.forEach((v,j)=>{ if(v==null) base.gaps.push({x:(X(j)-slot/2).toFixed(1),w:slot.toFixed(1),fill:isClosed(a+j)?'#E3E8F3':'#FBE3E1'}); });
      const st=Math.max(1,Math.ceil(n/12));
      base.xlabels=Array.from({length:n},(_,j)=>j).filter(j=>j%st===0).map(j=>({x:X(j).toFixed(1),pp:(X(j)/700*100).toFixed(2)+'%',d:dd(a+j),w:WS[dateOf(a+j).getDay()]}));
      let above=0,inside=0,below=0; for(let j=0;j<n;j++){ if(ownP[j]!=null&&lo[j]!=null){ if(ownP[j]>hi[j]) above++; else if(ownP[j]<lo[j]) below++; else inside++; } }
      const nW=above+inside+below;
      base.bandText = nW ? ('Z '+nW+' porównanych dni jesteś nad pasmem w '+above+', w pasmie w '+inside+' i pod pasmem w '+below+'. '+(usable.length===1?'Przy jednym konkurencie pasmo jest linią tego obiektu. ':'')+(ownP.filter(x=>x==null).length?'Różowe dni to dni bez Twojej oferty przy tej długości pobytu: zajęte, zablokowane albo wymagany inny pobyt. Szare to dni zamknięcia.':'')) : 'Brak wspólnych dni z cenami, więc nie ma z czym porównać.';
      // ===== widok "Ty kontra jeden konkurent" (przy 2+ konkurentach działa dotychczasowy widok wieloobiektowy) =====
      if (usable.length===1) {
        const rv=usable[0], sc1=sc[0];
        base.duel=true; base.multi=false; base.rivalName=short(rv.name);
        const cP=lo; // przy jednym konkurencie dolna granica pasma to jego cena
        runs(cP).forEach(rj=>{ if(rj.length>1) base.cSegs.push({pts:rj.map(j=>f(X(j),Y(cP[j]))).join(' ')}); });
        base.cDots=cP.map((v,j)=>v==null?null:{ cx:X(j).toFixed(1), cy:Y(v).toFixed(1), tip:dlong(a+j)+': '+short(rv.name)+' '+pln(v)+' za noc' }).filter(Boolean);
        const pairs=[]; for(let j=0;j<n;j++){ if(ownP[j]!=null&&cP[j]!=null) pairs.push({j,ov:ownP[j],cv:cP[j],pc:ownP[j]/cP[j]-1}); }
        const nPr=pairs.filter(x=>x.pc>=0.03).length, nCh=pairs.filter(x=>x.pc<=-0.03).length, nEq=pairs.length-nPr-nCh;
        const medPc=pairs.length?median(pairs.map(x=>x.ov/x.cv)):null, medGap=pairs.length?median(pairs.map(x=>x.ov-x.cv)):null;
        const soldOwn=[], onlyOwn=[]; for(let j=0;j<n;j++){ const i2=a+j; if(isClosed(i2)) continue; const ho=hasOffer(own,i2), hc=hasOffer(rv,i2); if(!ho&&hc) soldOwn.push(i2); if(ho&&!hc) onlyOwn.push(i2); }
        const sgn=x=>(x>=0?'+':'−'); const p0b=x=>Math.round(Math.abs(x)*100);
        base.duelText = pairs.length ? ('Z '+pairs.length+' porównanych dni jesteś droższy w '+nPr+', podobnie w '+nEq+' i taniej w '+nCh+'. '+(ownP.filter(x=>x==null).length?'Różowe dni to dni bez Twojej oferty przy tej długości pobytu: zajęte, zablokowane albo wymagany inny pobyt. Szare to dni poza sezonem.':'')) : 'Brak wspólnych dni z cenami, więc nie ma z czym porównać.';
        const colP = medPc==null?'#0B1B3A':(Math.abs(medPc-1)<0.02?'#0B1B3A':(medPc>1?'#A33B00':'#0B6B5F'));
        base.duelTiles=[
          { label:'Twoja cena vs '+short(rv.name), col:colP, big:medPc!=null?(Math.abs(medPc-1)<0.005?'0%':sgn(medPc-1)+p0b(medPc-1)+'%'):'–', barDisp:'none', bar:[], sub:medPc!=null?'Typowy dzień: '+(Math.abs(medPc-1)<0.02?'masz prawie tę samą cenę co konkurent':(medPc>1?'jesteś o '+p0b(medPc-1)+'% droższy':'jesteś o '+p0b(medPc-1)+'% tańszy'))+'. To mediana z '+pairs.length+' porównanych dni, czyli środkowy wynik: w połowie dni różnica jest większa, w połowie mniejsza.':'Brak wspólnych dni z cenami.' },
          { label:'Typowa różnica za noc', col:colP, big:medGap!=null?sgn(medGap)+Math.round(Math.abs(medGap))+' zł':'–', barDisp:'none', bar:[], sub:medGap!=null?'Mediana różnicy w dniu przyjazdu: '+(medGap>=0?'Ty drożej':'Ty taniej')+' niż '+short(rv.name)+'.':'' },
          { label:'Drożej · podobnie · taniej', col:'#0B1B3A', big:pairs.length?nPr+' · '+nEq+' · '+nCh:'–', barDisp:pairs.length?'flex':'none', bar:[{w:nPr,bg:'#F59A55',t:'drożej: '+nPr+' dni'},{w:nEq,bg:'#C9D2E8',t:'podobnie: '+nEq+' dni'},{w:nCh,bg:'#6FC49A',t:'taniej: '+nCh+' dni'}], sub:'Liczba dni, w których jesteś drożej (pomarańczowy), podobnie (szary, różnica poniżej 3%) i taniej (zielony).' },
          { label:'Dni bez oferty', col:'#0B1B3A', big:(so.days.length-so.off.length)+' · '+(sc1.days.length-sc1.off.length), barDisp:'none', bar:[], sub:'Ty · konkurent. '+(soldOwn.length ? 'W '+soldOwn.length+' dniach nie masz oferty, a '+short(rv.name)+' ma. Możliwe, że Twoje terminy są już zajęte.' : 'Nie ma dni, w których masz brak oferty, a konkurent ją ma.'+(onlyOwn.length?' W '+onlyOwn.length+' dniach to on nie ma oferty, a Ty masz.':'')) }
        ];
        const dayList=(o,l,skip,x0,y0)=>{ const v=[]; for(let i2=x0;i2<=y0;i2++){ if(skip&&skip(i2)) continue; const p=price(o,i2,l); if(p>0) v.push([i2,p]); } return v; };
        const avgL=(o,l,skip)=>{ const v=dayList(o,l,skip,a,b); return v.length?mean(v.map(x=>x[1])):null; };
        // porównanie tylko na wspólnych dniach: oba obiekty mają cenę w tym samym dniu przyjazdu
        const pairAvg=(l,x0,y0)=>{ const A=dayList(own,l,isClosed,x0,y0), B=dayList(rv,l,null,x0,y0); const mb={}; B.forEach(x=>mb[x[0]]=x[1]); const cm=A.filter(x=>mb[x[0]]!=null); return { nA:A.length, nB:B.length, n:cm.length, x:cm.length?mean(cm.map(z=>z[1])):null, y:cm.length?mean(cm.map(z=>mb[z[0]])):null, ax:A.length?mean(A.map(z=>z[1])):null, by:B.length?mean(B.map(z=>z[1])):null }; };
        const dpct=(x,y)=>(x!=null&&y!=null&&y>0)?x/y-1:null;
        const dtxt=pc=>pc==null?{diff:'–',dbg:'#EEF1F8',dfg:'#44506E'}:(Math.abs(pc)<0.02?{diff:'≈ tak samo',dbg:'#EEF1F8',dfg:'#44506E'}:(pc>0?{diff:'▲ '+p0b(pc)+'% drożej',dbg:'#FFEBDD',dfg:'#A33B00'}:{diff:'▼ '+p0b(pc)+'% taniej',dbg:'#E6F4EC',dfg:'#0B6B5F'}));
        const nt={dbg:'#E8EEFF',dfg:'#1B3FB8'};
        const sub=(s3,which)=>s3.mn!=null?'przyjazd '+(which==='mn'?dlong(s3.mn):dlong(s3.mx)):'';
        const rows=[];
        const pMin=(o,s3)=>s3.mn!=null?price(o,s3.mn,L):null, pMax=(o,s3)=>s3.mx!=null?price(o,s3.mx,L):null;
        rows.push({label:'Najniższa cena', hint:'Najtańszy dzień przyjazdu, '+nl(L), you:pMin(own,so)!=null?pln(pMin(own,so)):'–', youSub:sub(so,'mn'), comp:pMin(rv,sc1)!=null?pln(pMin(rv,sc1)):'–', compSub:sub(sc1,'mn'), ...dtxt(dpct(pMin(own,so),pMin(rv,sc1)))});
        rows.push({label:'Najwyższa cena', hint:'Najdroższy dzień przyjazdu, '+nl(L), you:pMax(own,so)!=null?pln(pMax(own,so)):'–', youSub:sub(so,'mx'), comp:pMax(rv,sc1)!=null?pln(pMax(rv,sc1)):'–', compSub:sub(sc1,'mx'), ...dtxt(dpct(pMax(own,so),pMax(rv,sc1)))});
        const spz=(o,s3)=>s3.mn!=null?price(o,s3.mx,L)-price(o,s3.mn,L):null; const spr=(o,s3)=>s3.mn!=null?price(o,s3.mx,L)/price(o,s3.mn,L)-1:null;
        const zO=spz(own,so), zC=spz(rv,sc1), spO=spr(own,so), spC=spr(rv,sc1);
        rows.push({label:'Rozstęp cen w okresie', hint:'Najdroższy minus najtańszy dzień przyjazdu', you:zO!=null?pln(zO):'–', youSub:zO!=null?pln(pMin(own,so))+' → '+pln(pMax(own,so))+' (+'+p0b(spO)+'%)':'', comp:zC!=null?pln(zC):'–', compSub:zC!=null?pln(pMin(rv,sc1))+' → '+pln(pMax(rv,sc1))+' (+'+p0b(spC)+'%)':'', diff:(spO!=null&&spC!=null)?(Math.abs(spO-spC)<0.03?'podobny':(spO>spC?'Twoje ceny skaczą mocniej':'Twoje ceny skaczą słabiej')):'–', ...nt});
        // średnia: przy okresie na przełomie miesięcy osobno dla każdego miesiąca
        const mseg=[]; for(let i2=a;i2<=b;i2++){ const m=monthOf(i2); const last=mseg[mseg.length-1]; if(last&&last.m===m) last.b=i2; else mseg.push({m,a:i2,b:i2}); }
        const pairRow=(label,hint,l,x0,y0)=>{ const r=pairAvg(l,x0,y0); if(!r.nA&&!r.nB) return null;
          if(!r.nA||!r.nB) return {label,hint,you:r.nA?pln(r.ax):'brak oferty', youSub:r.nA?'':'na '+nl(l)+' w tym okresie', comp:r.nB?pln(r.by):'brak oferty', compSub:r.nB?'':'na '+nl(l)+' w tym okresie', diff:'–', dbg:'#EEF1F8', dfg:'#44506E'};
          if(!r.n) return {label,hint,you:pln(r.ax), youSub:'brak wspólnych dni', comp:pln(r.by), compSub:'brak wspólnych dni', diff:'–', dbg:'#EEF1F8', dfg:'#44506E'};
          const sb=r.n<Math.max(r.nA,r.nB)?'ze wspólnych dni: '+r.n:''; return {label,hint,you:pln(r.x), youSub:sb, comp:pln(r.y), compSub:sb, ...dtxt(dpct(r.x,r.y))}; };
        const pushR=x=>{ if(x) rows.push(x); };
        if (mseg.length>=2 && mseg.length<=3) mseg.forEach(sg=>pushR(pairRow('Średnia cena za noc, '+MN[sg.m], 'Dni przyjazdu '+msRange(sg)+', '+nl(L)+', tylko wspólne dni', L, sg.a, sg.b)));
        else pushR(pairRow('Średnia cena za noc','Średnia ze wspólnych dni przyjazdu, '+nl(L), L, a, b));
        [2,3,5,7,14].forEach(l=>pushR(pairRow('Cena za noc, '+nl(l), (l===L?'Wybrana długość pobytu. ':'')+'Średnia ze wspólnych dni przyjazdu', l, a, b)));
        const bd=s3=>{ const m=s3.discs.length?s3.discs.reduce((p,c)=>c.pct<p.pct?c:p):null; return m&&m.pct<-0.005?'−'+p0b(m.pct)+'%':'brak'; };
        const bdn=s3=>{ const m=s3.discs.length?s3.discs.reduce((p,c)=>c.pct<p.pct?c:p):null; return m&&m.pct<-0.005?'przy '+nl(m.L):''; };
        rows.push({label:'Rabat za dłuższy pobyt', hint:'Największy rabat względem pobytu minimalnego', you:bd(so), youSub:bdn(so), comp:bd(sc1), compSub:bdn(sc1), diff:(bd(so)==='brak'&&bd(sc1)!=='brak')?'Konkurent ma rabat, Ty nie':((bd(so)!=='brak'&&bd(sc1)==='brak')?'Ty masz rabat, konkurent nie':'–'), ...nt});
        const tO=so.mins[0], tC=sc1.mins[0]; const mt=t=>t?(t.L===1?'od 1 nocy':'od '+nl(t.L)):'–';
        const gO=msSegs(own,a,b,isClosed), gC=msSegs(rv,a,b);
        rows.push({label:'Minimalny pobyt', hint:'Najkrótszy pobyt, na jaki jest oferta (zależy od dnia przyjazdu)', you:msBig(gO), youSub:gO.length>1?msList(gO):'', comp:msBig(gC), compSub:gC.length>1?msList(gC):'', diff:(gO.length&&gC.length)?(Math.min(...gO.map(x=>x.m))===Math.min(...gC.map(x=>x.m))?'tak samo':(Math.min(...gO.map(x=>x.m))>Math.min(...gC.map(x=>x.m))?'Ty wymagasz dłuższego':'Ty wymagasz krótszego')):'–', ...nt});
        const offLn=(o,skip)=>dayList(o,L,skip,a,b).length;
        rows.push({label:'Dni z ofertą na '+nl(L), hint:'Z '+so.days.length+' dni przyjazdu w okresie. Dłuższy pobyt wymaga wolnych wszystkich nocy.', you:offLn(own,isClosed)+' dni', youSub:'na dowolny pobyt: '+so.off.length, comp:offLn(rv,null)+' dni', compSub:'na dowolny pobyt: '+sc1.off.length, diff:offLn(own,isClosed)===offLn(rv,null)?'tak samo':(offLn(own,isClosed)>offLn(rv,null)?'Ty +'+(offLn(own,isClosed)-offLn(rv,null))+' dni':'Konkurent +'+(offLn(rv,null)-offLn(own,isClosed))+' dni'), ...nt});
        base.duelRows=rows;
        // wspólna skala kolorów w kalendarzach
        const allp=[]; for(let j=0;j<n;j++){ if(ownP[j]!=null) allp.push(ownP[j]); if(cP[j]!=null) allp.push(cP[j]); }
        const scl=allp.length?{lo:Math.min(...allp),hi:Math.max(...allp)}:null;
        base.duelScale=scl?pln(scl.lo)+' do '+pln(scl.hi):'';
        base.duelCalA=buildCal(own,isClosed,a,b,scl,true); base.duelCalB=buildCal(rv,null,a,b,scl,true);
        // mapa dostępności apartamentów
        const FG=[['#DDF0E6','#0B1B3A'],['#BFE5CE','#0B1B3A'],['#93D3B0','#0B1B3A'],['#5FBE8E','#0B1B3A'],['#2E9E6B','#fff']];
        base.freeLeg=FG.map(x=>({bg:x[0]}));
        const cnt7=L===7;
        const freeCells=(o,skC)=>{ const off2=(dateOf(a).getDay()+6)%7; const cs=[]; for(let k2=0;k2<off2;k2++) cs.push({d:'',p:'',n:'',bg:'transparent',bd:'transparent',fg:'#0B1B3A',fg2:'#44506E',tip:''});
          for(let i2=a;i2<=b;i2++){ const lab=dateOf(i2).getDate()+' '+MG[dateOf(i2).getMonth()].slice(0,3); const fr=o.f[i2]; let c;
            if(skC&&skC(i2)) c={bg:'#E3E8F3',bd:'#C5CDE0',fg:'#44506E',fg2:'#44506E',p:'zamknięte',n:'',tip:dlong(i2)+': poza sezonem'};
            else if(!cnt7 && price(o,i2,L)>0) c={bg:FG[3][0],bd:'transparent',fg:'#0B1B3A',fg2:'#0B1B3A',p:'jest',n:'oferta',tip:dlong(i2)+': Booking.com pokazuje ofertę na '+nl(L)};
            else if(!cnt7 && hasOffer(o,i2)) { const m2=minDay(o,i2); c={bg:'#FFF4D6',bd:'#F0D488',fg:'#0B1B3A',fg2:'#44506E',p:'min. '+m2,n:(m2===1?'noc':(m2<5?'noce':'nocy')),tip:dlong(i2)+': brak oferty na '+nl(L)+', najkrótszy pobyt: '+nl(m2)}; }
            else if(cnt7 && fr>0){ const lv=fr>=8?4:(fr>=5?3:Math.min(fr,3)-1+ (fr>=3?0:0)); const idx=fr>=8?4:(fr>=5?3:(fr>=3?2:(fr===2?1:0))); c={bg:FG[idx][0],bd:'transparent',fg:FG[idx][1],fg2:idx===4?'#E6F5EC':'#44506E',p:fr>=8?'8+':String(fr),n:fr===1?'wolny':(fr<5?'wolne':'wolnych'),tip:dlong(i2)+': '+(fr>=8?'8 lub więcej wolnych apartamentów':fr+' wolnych apartamentów')}; }
            else if(cnt7 && hasOffer(o,i2)) c={bg:'#FFF4D6',bd:'#F0D488',fg:'#0B1B3A',fg2:'#44506E',p:'inny',n:'pobyt',tip:dlong(i2)+': brak oferty na 7 nocy, jest na inną długość pobytu'};
            else c={bg:'#FBE3E1',bd:'#F0B5B0',fg:'#0B1B3A',fg2:'#44506E',p:'brak',n:'oferty',tip:dlong(i2)+': brak jakiejkolwiek oferty'};
            cs.push({...c,d:lab}); } return cs; };
        base.duelFreeA=freeCells(own,isClosed); base.duelFreeB=freeCells(rv,null);
        const mxF=Math.max(...Array.from({length:n},(_,j)=>rv.f[a+j]||0));
        base.freeCnt=cnt7; base.freeYes=!cnt7;
        base.freeDesc=cnt7?'Ile apartamentów ma dziś wolnych każdy z obiektów w danym dniu przyjazdu (pobyt na 7 nocy). Im ciemniejszy zielony, tym więcej wolnych. Różowy to dzień bez oferty, czyli prawdopodobnie wszystko zajęte.':'Pobyt na '+nl(L)+': zielony kwadrat to dzień, w którym Booking.com pokazuje ofertę na tę długość pobytu, różowy to brak oferty. Liczby wolnych apartamentów nie pokazujemy, bo w tym skanie sprawdzaliśmy je tylko dla pobytu na 7 nocy. Wybierz 7 nocy, żeby zobaczyć liczby.';
        base.freeNote=!cnt7?'Dlaczego tylko 7 nocy? Liczbę wolnych apartamentów ustalamy osobnymi zapytaniami do Booking.com (o 1, 2, 3 itd. apartamentów naraz), osobno dla każdego dnia przyjazdu i każdej długości pobytu. W tym demo zrobiliśmy to tylko dla pobytu na 7 nocy, bo każda kolejna długość to wielokrotnie więcej zapytań. Dla pozostałych długości wiemy tylko, czy oferta jest. Różowy kwadrat to brak oferty (wszystko zajęte albo zablokowane), żółty to oferta tylko na inny pobyt.':'Jak to liczymy: pytamy Booking.com o ten sam termin, prosząc o 1, 2, 3 itd. apartamentów naraz. Największa liczba, przy której jest oferta, to tyle wolnych jednocześnie. Więcej niż 8 naraz nie sprawdzamy, więc przy 8 piszemy „8+”. '+(mxF>=8?short(rv.name)+' ma tak dużo apartamentów, że prawie zawsze widać u niego „8+”, więc jego dokładnej liczby nie znamy. ':'')+'To liczba apartamentów z ofertą w Booking.com, a nie pewny stan kalendarza.';
        // kalendarz różnic
        const off1=(dateOf(a).getDay()+6)%7; const dc=[]; for(let k=0;k<off1;k++) dc.push({d:'',p:'',n:'',bg:'transparent',bd:'transparent',fg:'#0B1B3A',fg2:'#44506E',tip:''});
        const ORG=[['#FFEBDD','#0B1B3A'],['#FFD0AE','#0B1B3A'],['#F59A55','#0B1B3A'],['#D9480F','#fff']], GRN=[['#E6F4EC','#0B1B3A'],['#BFE5CE','#0B1B3A'],['#6FC49A','#0B1B3A'],['#1E8E5A','#fff']];
        for(let j=0;j<n;j++){ const i2=a+j; const lab=dateOf(i2).getDate()+' '+MG[dateOf(i2).getMonth()].slice(0,3); const ov=ownP[j], cv=cP[j]; let c;
          if(isClosed(i2)) c={bg:'#E3E8F3',bd:'#C5CDE0',fg:'#44506E',fg2:'#44506E',p:'zamknięte',n:'',tip:dlong(i2)+': poza Twoim sezonem'};
          else if(ov!=null&&cv!=null){ const pc=ov/cv-1, mg=Math.abs(pc); if(mg<0.03) c={bg:'#EEF1F8',bd:'#C5CDE0',fg:'#0B1B3A',fg2:'#44506E',p:'≈',n:pln(ov)+' / '+pln(cv)}; else { const lv=mg>=0.2?3:(mg>=0.1?2:(mg>=0.06?1:0)); const pal=(pc>0?ORG:GRN)[lv]; c={bg:pal[0],bd:'transparent',fg:pal[1],fg2:lv===3?'#fff':'#44506E',p:(pc>0?'+':'−')+p0b(pc)+'%',n:pln(ov)+' / '+pln(cv)}; } c.tip=dlong(i2)+': Ty '+pln(ov)+', '+short(rv.name)+' '+pln(cv)+' ('+(pc>=0?'+':'−')+p0b(pc)+'%)'; }
          else if(ov!=null) c={bg:'#E8EEFF',bd:'#B8C8F5',fg:'#0B1B3A',fg2:'#44506E',p:'Tylko Ty',n:'konk.: brak oferty',tip:dlong(i2)+': konkurent nie ma oferty na '+nl(L)};
          else if(cv!=null) c={bg:'#FBE3E1',bd:'#F0B5B0',fg:'#0B1B3A',fg2:'#44506E',p:'Ty: brak',n:'konk.: '+pln(cv),tip:dlong(i2)+': nie masz oferty na '+nl(L)+', konkurent ma ('+pln(cv)+')'};
          else c={bg:'#F3F5FA',bd:'#E3E8F3',fg:'#6B7794',fg2:'#6B7794',p:'–',n:'obaj bez oferty',tip:dlong(i2)+': nikt nie ma oferty na '+nl(L)};
          dc.push({...c,d:lab}); }
        base.duelDelta=dc;
      }
      // kalendarz wybranego obiektu
      const ci=Math.min(S.calObj,objs.length-1), oc=objs[ci], skC=ci===0?isClosed:null;
      base.calName=(ci===0?'Ty: ':'')+short(oc.name);
      base.calChips=objs.map((o,k)=>({label:(k===0?'Ty: ':'')+short(o.name),pick:()=>self.setState({calObj:k}),border:k===ci?'#2450F0':'#9AA6C4',bg:k===ci?'#2450F0':'#fff',fg:k===ci?'#fff':'#0B1B3A'}));
      base.calCells=buildCal(oc,skC,a,b);
      // mapa cen (wspólna skala)
      const mv=[]; objs.forEach((o,k)=>{ for(let i=a;i<=b;i++){ if(k===0&&isClosed(i)) continue; const v=price(o,i,L); if(v>0) mv.push(v); } });
      const vmin=mv.length?Math.min(...mv):0, vmax=mv.length?Math.max(...mv):0;
      base.mapMin=Math.max(620,n*30)+'px';
      base.mapHdr=Array.from({length:n},(_,j)=>{ const d=dateOf(a+j).getDay(), we=d===0||d===6; return { d:String(dateOf(a+j).getDate()), w:WS[d], bg:we?'#EEF1F8':'transparent', fg:we?'#8F4A00':'#44506E' }; });
      base.mapRows=objs.map((o,k)=>{ const sk=k===0?isClosed:null; const s2=stats(o,a,b,L,sk);
        return { name:(k===0?'Ty: ':'')+short(o.name), sub:s2.mn!=null?'najtaniej '+pln(price(o,s2.mn,L))+' ('+ds(s2.mn)+'), najdrożej '+pln(price(o,s2.mx,L))+' ('+ds(s2.mx)+')':'brak ofert na '+nl(L)+' w tym okresie',
          cells:Array.from({length:n},(_,j)=>{ const i=a+j, pv=price(o,i,L);
            if(sk&&sk(i)) return { t:'×', bg:'#E3E8F3', fg:'#44506E', sh:'none', tip:dlong(i)+': zamknięte' };
            if(!(pv>0)) return { t:'–', bg:'#F4F6FC', fg:'#9AA6C4', sh:'none', tip:dlong(i)+': brak oferty na '+nl(L) };
            const h=hIdx(pv,vmin,vmax), isMin=i===s2.mn&&s2.mx!==s2.mn, isMax=i===s2.mx&&s2.mx!==s2.mn;
            return { t:String(Math.round(pv)), bg:heat[h], fg:heatFg[h], sh:isMin?'inset 0 0 0 2.5px #1E8E5A':(isMax?'inset 0 0 0 2.5px #D9480F':'none'), tip:dlong(i)+': '+pln(pv)+' za noc'+(isMin?' (najtańszy dzień)':(isMax?' (najdroższy dzień)':'')) }; }) }; });
      base.posCells=Array.from({length:n},(_,j)=>{ const i=a+j;
        if(ownP[j]==null||lo[j]==null) return { t:'–', bg:'#F4F6FC', fg:'#9AA6C4', tip:dlong(i)+': brak porównania' };
        if(ownP[j]>hi[j]) return { t:'▲', bg:'#FFE3CC', fg:'#8F4A00', tip:dlong(i)+': drożej niż każdy konkurent' };
        if(ownP[j]<lo[j]) return { t:'▼', bg:'#D7EFE2', fg:'#0B6B5F', tip:dlong(i)+': taniej niż każdy konkurent' };
        return { t:'●', bg:'#EEF1F8', fg:'#44506E', tip:dlong(i)+': w pasmie konkurencji' }; });
      // macierz: długość pobytu
      const ML=[2,3,5,7,14];
      base.mHead=ML.map(l=>({ t:nl(l), bg:l===L?'#E8EEFF':'transparent' }));
      base.matRows=objs.map((o,k)=>({ name:(k===0?'Ty: ':'')+short(o.name), cells:ML.map(l=>{ const vs=[]; for(let i=a;i<=b;i++){ if(k===0&&isClosed(i)) continue; const v=price(o,i,l); if(v>0) vs.push(v); } const on=l===L;
        if(!vs.length) return { main:'–', sub:'brak oferty', bg:'#F4F6FC', bd:on?'#2450F0':'#E3E8F3', fg:'#7A86A3' };
        const mn=Math.min(...vs), mx=Math.max(...vs); return { main:mn===mx?String(Math.round(mn)):Math.round(mn)+'–'+Math.round(mx), sub:'śr. '+pln(mean(vs)), bg:on?'#F6F8FF':'#fff', bd:on?'#2450F0':'#DDE3F0', fg:'#0B1B3A' }; }) }));
      // wolne apartamenty
      base.freeRows=objs.map((o,k)=>{ const s=stats(o,a,b,L,k===0?isClosed:null); return { name:(k===0?'Ty: ':'')+short(o.name), avg:'średnio '+s.freeAvg.toFixed(1).replace('.',',')+' wolnych dziennie'+(s.freeMax>=8?' (8 lub więcej: limit pomiaru)':''), first:dd(a), last:dd(b), cols:Array.from({length:n},(_,j)=>{ const v=o.f[a+j]; return { h:v>0?Math.max(6,Math.round(v/8*56))+'px':'2px', bg:v>0?COLORS[k]:'#C5CDE0', tip:dlong(a+j)+': '+(v>=8?'8 lub więcej':v)+' wolnych apartamentów' }; }) }; });
      // cena a długość pobytu
      const REF = (()=>{ const cnt=l=>{ let c=0; for(let i=a;i<=b;i++){ if(isClosed(i)) continue; if(price(own,i,l)>0) c++; } return c; }; if(cnt(7)>=3) return 7; let best=7,bc=-1; LS.forEach(l=>{ const c=cnt(l); if(c>bc){bc=c;best=l;} }); return best; })();
      const series=objs.map((o,k)=>({ name:short(o.name), color:COLORS[k], vals:LS.map(l=>{ const r=[]; for(let i=a;i<=b;i++){ if(k===0&&isClosed(i)) continue; const pl=price(o,i,l), pr=price(o,i,REF); if(pl>0&&pr>0) r.push(pl/pr*100); } return r.length>=3?{v:mean(r),c:r.length}:null; }) }));
      base.losDesc='Cena za noc przy danej długości pobytu jako procent ceny za '+nl(REF)+' w tym samym dniu przyjazdu ('+nl(REF)+' = 100). Poniżej 100 pobyt jest tańszy za noc, powyżej droższy. Porównujemy zawsze ten sam dzień, więc sezon i przełom miesięcy nie zniekształcają wyniku. Linia zaczyna się od minimalnego pobytu w danym obiekcie.';
      const allv=[].concat(...series.map(s=>s.vals.filter(Boolean).map(x=>x.v)));
      if(allv.length){
        const lo0=Math.min(100,...allv), hi0=Math.max(100,...allv), span=hi0-lo0, stp=span<=20?5:(span<=50?10:25);
        const y0=Math.floor((lo0-2)/stp)*stp, y1=y0+Math.ceil((hi0+2-y0)/stp)*stp, T2=12,B2=240, L2=56,R2=560, sl=(R2-L2)/LS.length;
        const XL=k=>L2+(k+0.5)*sl, YL=v=>T2+(B2-T2)*(1-(v-y0)/(y1-y0));
        base.lGrid=[]; for(let v=y0; v<=y1+0.001; v+=stp) base.lGrid.push({ y:YL(v).toFixed(1), pp:(YL(v)/290*100).toFixed(2)+'%', ty:(YL(v)+4).toFixed(1), label:String(v) });
        base.lX=LS.map((l,k)=>({x:XL(k).toFixed(1),pp:(XL(k)/700*100).toFixed(2)+'%',t:String(l)}));
        const ends=[];
        series.forEach((s,si)=>{ let cur=[]; let last=null; s.vals.forEach((x,k)=>{ if(x){ cur.push(f(XL(k),YL(x.v))); base.lDots.push({cx:XL(k).toFixed(1),cy:YL(x.v).toFixed(1),color:s.color,tip:s.name+', pobyt '+nl(LS[k])+': '+Math.round(x.v)+'% ceny za '+nl(REF)+' (z '+x.c+' dni)'}); last={k,v:x.v}; } else { if(cur.length>1) base.lLines.push({pts:cur.join(' '),color:s.color}); cur=[]; } }); if(cur.length>1) base.lLines.push({pts:cur.join(' '),color:s.color}); if(last) ends.push({text:(si===0?'Ty: ':'')+s.name,color:s.color,y:YL(last.v)+4}); });
        ends.sort((p,q)=>p.y-q.y); for(let k=1;k<ends.length;k++) if(ends[k].y-ends[k-1].y<15) ends[k].y=ends[k-1].y+15;
        base.lLabels=ends.map(e=>({text:e.text,color:e.color,y:e.y.toFixed(1),pp:((e.y-4)/290*100).toFixed(2)+'%'}));
        const desc=s=>{ const v=s.vals.map((x,k)=>x&&LS[k]!==REF?{L:LS[k],d:x.v-100}:null).filter(Boolean); if(!v.length) return null; return v.map(x=>nl(x.L)+': '+(Math.abs(x.d)<2?'bez różnicy':(x.d<0?'−':'+')+Math.round(Math.abs(x.d))+'%')).join(', '); };
        const od=desc(series[0]); let lt;
        if(od) lt='U Ciebie, w tych samych dniach, cena za noc względem pobytu na '+nl(REF)+': '+od+'. '; else if(series[0].vals.filter(Boolean).length===1) lt='U Ciebie w tym okresie jest oferta tylko na jedną długość pobytu, więc nie widać rabatów. '; else lt='U Ciebie nie ma ofert w tym okresie. ';
        const cs=series.slice(1).map(s=>{ const d=desc(s); return d?s.name+' ('+d+')':null; }).filter(Boolean);
        base.losText=lt+(cs.length?'Konkurenci: '+cs.join('; ')+'. ':'')+(series.some(s=>s.vals.some((x,k)=>x&&LS[k]>REF&&x.v>103))?'Wzrost ceny przy dłuższym pobycie bywa pozorny: tańszy typ pokoju może nie być wolny przez wszystkie noce, więc Booking pokazuje droższy.':'');
      } else base.losText='Za mało wspólnych dni z cenami, żeby porównać długości pobytu.';
      // dzień tygodnia
      const wdr=objs.map((o,k)=>({o,k,dev:wdev(o,a,b,L)}));
      base.wdRows=wdr.map(({o,k,dev})=>({ name:(k===0?'Ty: ':'')+short(o.name), cols:['Pn','Wt','Śr','Cz','Pt','So','Nd'].map((d,j)=>{ const v=dev?dev[j]:null; if(v==null) return {d,v:'–',top:'35px',h:'0px',bg:'#9AA6C4'}; const h=Math.min(34,Math.abs(v)*34/0.15); return {d,v:(v>=0?'+':'−')+Math.round(Math.abs(v)*100)+'%',top:(v>=0?35-h:35)+'px',h:Math.max(1,h)+'px',bg:v>=0?'#F2A33A':'#2E9E6B'}; }) }));
      const wt=wdr.filter(x=>x.dev).map(x=>{ const vs=x.dev.filter(v=>v!=null); const mxv=Math.max(...vs), mnv=Math.min(...vs); const spread=mxv-mnv; return short(x.o.name)+': '+(spread<0.03?'prawie bez różnic (poniżej 3%)':'najdrożej '+WD[[1,2,3,4,5,6,0][x.dev.indexOf(mxv)]]+' ('+(mxv>=0?'+':'−')+Math.round(Math.abs(mxv)*100)+'%), najtaniej '+WD[[1,2,3,4,5,6,0][x.dev.indexOf(mnv)]]+' ('+(mnv>=0?'+':'−')+Math.round(Math.abs(mnv)*100)+'%)'); });
      base.wdText=wt.length?wt.join('. ')+'. Mało dni w okresie oznacza mniej pewny wynik; różnice rzędu kilku procent to zwykle szum.':'Za mało dni z cenami, żeby ocenić wpływ dnia tygodnia.';
      // zalecenia
      const recs=[]; const conf=c=>c>=15?'Pewność średnia':'Pewność niska (mało dni)';
      if (r!=null && Math.abs(r-1)>=0.1) recs.push(r>1 ? { title:'Sprawdź, czy cena w tym okresie nie jest za wysoka', conf:conf(ratios.length), ev:'Typowy dzień masz o '+p0(r-1)+'% drożej niż średnia wybranych konkurentów ('+losLabel+'). Nad pasmem jesteś w '+above+' z '+nW+' dni.', act:'Jeśli w tych dniach zostają Ci wolne terminy, przetestuj niższą cenę i oceń po 2–3 tygodniach tempem rezerwacji. Pamiętaj, że apartamenty mogą się różnić standardem.' } : { title:'Możesz mieć miejsce na podwyżkę', conf:conf(ratios.length), ev:'Typowy dzień masz o '+p0(r-1)+'% taniej niż średnia wybranych konkurentów ('+losLabel+'). Pod pasmem jesteś w '+below+' z '+nW+' dni.', act:'Sprawdź, czy w dniach, w których konkurenci mają mało wolnych apartamentów, możesz podnieść cenę o kilka procent.' });
      const ownTop=so.mins[0], compTop=sc.map(x=>x.mins[0]).filter(Boolean);
      if (ownTop && compTop.length && ownTop.L>Math.max(...compTop.map(x=>x.L))) recs.push({ title:'Twój minimalny pobyt jest dłuższy niż u konkurencji', conf:'Pewność niska (to przypuszczenie)', ev:'U Ciebie najczęściej '+nl(ownTop.L)+', u konkurentów '+usable.map((c,i)=>short(c.name)+': '+(sc[i].mins[0]?nl(sc[i].mins[0].L):'brak')).join(', ')+'.', act:'Jeśli w tym okresie zostają Ci wolne terminy, rozważ skrócenie minimum. W szczycie dłuższy pobyt bywa świadomą strategią.' });
      if (ownTop && compTop.length && ownTop.L<Math.min(...compTop.map(x=>x.L))) recs.push({ title:'Masz krótszy minimalny pobyt niż konkurenci', conf:'Pewność niska (to przypuszczenie)', ev:'U Ciebie najczęściej '+nl(ownTop.L)+', u konkurentów dłużej: '+usable.map((c,i)=>short(c.name)+': '+(sc[i].mins[0]?nl(sc[i].mins[0].L):'brak')).join(', ')+'.', act:'To może być Twoja przewaga u gości szukających krótkiego pobytu. Upewnij się, że krótkie pobyty nie blokują dłuższych, lepiej płatnych.' });
      const soldOwn=[]; for(let i=a;i<=b;i++) if(!hasOffer(own,i) && usable.some(c=>hasOffer(c,i))) soldOwn.push(i);
      if (soldOwn.length>=2) recs.push({ title:'Dni bez Twojej oferty, gdy konkurenci ją mają', conf:'Pewność średnia', ev:'W '+soldOwn.length+' dniach nie masz żadnej oferty w Booking.com, a przynajmniej jeden konkurent ma. Przykłady: '+soldOwn.slice(0,4).map(dlong).join(', ')+'.', act:'Jeśli to dni sprzedane, to dobry znak i możliwe, że cena była za niska. Jeśli zablokowane, sprawdź, czy to celowe.' });
      const dsp=so.discs.find(d=>d.L===7), cdsp=sc.map(x=>x.discs.find(d=>d.L===7)).filter(Boolean);
      if (!dsp && cdsp.length && cdsp.some(d=>d.pct<-0.03)) recs.push({ title:'Rozważ rabat za dłuższy pobyt', conf:'Pewność niska (mało dni)', ev:'U konkurentów cena za noc przy 7 nocach jest niższa niż przy najkrótszym pobycie (średnio '+Math.round(mean(cdsp.map(d=>d.pct))*100)+'%). U Ciebie nie widać rabatu.', act:'Sprawdź w Booking.com, czy masz rabat tygodniowy. Poza szczytem rabat rzędu 5–10% to częsta praktyka.' });
      if (!recs.length) recs.push({ title:'Pozycja cenowa jest w normie', conf:conf(ratios.length), ev:'W tym okresie nie widać dużych różnic między Twoimi cenami i warunkami a konkurentami.', act:'Monitoruj co tydzień. W płatnej wersji dostaniesz alert, gdy konkurent zmieni cenę.' });
      base.recs=recs.map((x,i)=>({...x,n:String(i+1)}));
    }
    return base;
  }
}
</script>
</body>
</html>
'''
open('/tmp/narz_v12.html','w').write(head+body+script)
