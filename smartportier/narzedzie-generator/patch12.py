src=open('/tmp/gen_narz11.py',encoding='utf-8').read()
def rep(old,new,cnt=1):
    global src
    c=src.count(old); assert c==cnt,(c,cnt,old[:90]); src=src.replace(old,new)

# --- min stay: big = shortest
rep("if(segs.length===1) return segs[0].m===1?'od 1 nocy':'od '+nl(segs[0].m); const v=segs.map(s=>s.m); const u=v.filter((x,k)=>k===0||x!==v[k-1]); if(u.length<=3) return u.slice(0,-1).join(' → ')+' → '+nl(u[u.length-1]); return 'od '+Math.min(...v)+' do '+nl(Math.max(...v)); };",
    "const mnv=Math.min(...segs.map(s=>s.m)); return mnv===1?'od 1 nocy':'od '+nl(mnv); };")
rep("if(sg.length>1) minNote='Minimalny pobyt zmienia się w tym okresie: '+msList(sg)+'.';","if(sg.length>1) minNote='Pokazujemy najkrótszy. Wymagany minimalny pobyt zmienia się w tym okresie: '+msList(sg)+'.';")
rep("if (S.minSet==='x') minNote += ' Ty napisałeś, że bywa różnie.'; else { const m=+S.minSet; minNote += ' Ty wpisałeś: '+nl(m)+'. '+(top && top.L===m ? 'To zgadza się z Booking.com.' : 'W Booking.com widać u Ciebie najczęściej '+(top?nl(top.L):'brak ofert')+', więc sprawdź to ustawienie w panelu Booking.com.'); } }",
    "if (S.minSet==='x') minNote += ' Wpisałeś, że bywa różnie.'; else { minNote += ' Wpisałeś: '+nl(+S.minSet)+'.'; } }")
rep("if (mm) add('warn','Minimalny pobyt: dane różnią się od Twoich ustawień','Podałeś '+nl(+S.minSet)+', a w danych widać zwykle '+nl(top.L)+'. Sprawdź ustawienia w panelu Booking.com.');",
    "if (mm) add('info','Minimalny pobyt: wpisałeś '+nl(+S.minSet),'W Booking.com widać u Ciebie najkrócej '+nl(Math.min(...msSegs(own,aI,bI,isClosed).map(x=>x.m)))+(msSegs(own,aI,bI,isClosed).length>1?' (zmienia się w okresie: '+msList(msSegs(own,aI,bI,isClosed))+')':'')+'.');")
# table min-stay diff by shortest
rep("diff:(gO.length>1||gC.length>1)?(gO.length>1&&gC.length<=1?'Ty zmieniasz w okresie':(gC.length>1&&gO.length<=1?'Konkurent zmienia w okresie':'Oba zmieniają w okresie')):((tO&&tC)?(tO.L===tC.L?'tak samo':(tO.L>tC.L?'Ty wymagasz dłuższego':'Ty wymagasz krótszego')):'–'), ...nt});",
    "diff:(gO.length&&gC.length)?(Math.min(...gO.map(x=>x.m))===Math.min(...gC.map(x=>x.m))?'tak samo':(Math.min(...gO.map(x=>x.m))>Math.min(...gC.map(x=>x.m))?'Ty wymagasz dłuższego':'Ty wymagasz krótszego')):'–', ...nt});")
rep("label:'Twój minimalny pobyt'+(msSegs(own,a,b,isClosed).length>1?': '+msList(msSegs(own,a,b,isClosed)):' w tym okresie')+' (konkurenci: '","label:'Twój minimalny pobyt'+(msSegs(own,a,b,isClosed).length>1?', zmienia się: '+msList(msSegs(own,a,b,isClosed)):' w tym okresie')+' (konkurenci: '")

# --- availability tile depends on L
rep("        days: s.off.length+' z '+n+' dni',","        days: offL.length+' z '+n+' dni',")
rep("strip: Array.from({length:b-a+1},(_,j)=>{ const d=a+j; const cl=skip&&skip(d); const ok=hasOffer(o,d); return { bg:cl?'#C5CDE0':(ok?'#2E9E6B':'#F0B5B0'), tip:dlong(d)+': '+(cl?'zamknięte':(ok?'można zarezerwować':'brak oferty')) }; }),",
    "strip: Array.from({length:b-a+1},(_,j)=>{ const d=a+j; const cl=skip&&skip(d); const okL=price(o,d,L)>0, ok=hasOffer(o,d); return { bg:cl?'#C5CDE0':(okL?'#2E9E6B':(ok?'#F0D488':'#F0B5B0')), tip:dlong(d)+': '+(cl?'zamknięte':(okL?'jest oferta na '+nl(L):(ok?'brak oferty na '+nl(L)+', jest na inny pobyt':'brak jakiejkolwiek oferty'))) }; }),")
rep("availNote:'Tyle dni jest aktualnie wolnych w '+(i===0?'Twoim':'tym')+' obiekcie na Booking.com. '+gtxt+' To nie zależy od wybranej długości pobytu.',",
    "availNote:'Tyle dni jest aktualnie wolnych w '+(i===0?'Twoim':'tym')+' obiekcie na Booking.com na pobyt '+nl(L)+'. '+gtxtL+' Na dowolny pobyt oferta jest w '+s.off.length+' z '+n+' dniach. Przy innej długości pobytu liczba się zmienia: dłuższy pobyt wymaga, by wszystkie noce były wolne, a krótszy niż minimalny nie ma oferty.',")
rep("      const gtxt = s.gaps.length","""      const offL=s.days.filter(i2=>price(o,i2,L)>0); const gapsL=[]; { let cur=null; s.days.forEach(i2=>{ if(!(price(o,i2,L)>0)){ if(cur&&cur.b===i2-1) cur.b=i2; else { cur={a:i2,b:i2}; gapsL.push(cur);} } }); }
      const gtxtL = gapsL.length ? gapText(gapsL).replace('Dni bez oferty: ','Brak oferty: ') : 'Oferta w każdym dniu.';
      const gtxt = s.gaps.length""")

# --- map texts
rep("base.freeDesc=cnt7?'Ile apartamentów ma dziś wolnych każdy z obiektów w danym dniu przyjazdu (pobyt na 7 nocy). Im ciemniejszy zielony, tym więcej wolnych. Różowy to dzień bez oferty, czyli prawdopodobnie wszystko zajęte.':'Pobyt na '+nl(L)+': zielony kwadrat oznacza, że Booking.com pokazuje ofertę na tę długość pobytu, różowy że oferty nie ma. Liczbę wolnych apartamentów mierzymy tylko dla pobytu na 7 nocy, więc przełącz na 7 nocy, żeby zobaczyć liczby.';",
    "base.freeDesc=cnt7?'Ile apartamentów ma dziś wolnych każdy z obiektów w danym dniu przyjazdu (pobyt na 7 nocy). Im ciemniejszy zielony, tym więcej wolnych. Różowy to dzień bez oferty, czyli prawdopodobnie wszystko zajęte.':'Pobyt na '+nl(L)+': zielony kwadrat to dzień, w którym Booking.com pokazuje ofertę na tę długość pobytu, różowy to brak oferty. Liczby wolnych apartamentów nie pokazujemy, bo w tym skanie sprawdzaliśmy je tylko dla pobytu na 7 nocy. Wybierz 7 nocy, żeby zobaczyć liczby.';")
rep("base.freeNote=!cnt7?'Dla pobytu innego niż 7 nocy wiemy tylko, czy Booking.com pokazuje ofertę, bez liczby wolnych apartamentów. Różowy dzień oznacza brak oferty na tę długość pobytu: wszystko zajęte, zablokowane albo wymagany inny pobyt (wtedy kwadrat jest żółty).':",
    "base.freeNote=!cnt7?'Dlaczego tylko 7 nocy? Liczbę wolnych apartamentów ustalamy osobnymi zapytaniami do Booking.com (o 1, 2, 3 itd. apartamentów naraz), osobno dla każdego dnia przyjazdu i każdej długości pobytu. W tym demo zrobiliśmy to tylko dla pobytu na 7 nocy, bo każda kolejna długość to wielokrotnie więcej zapytań. Dla pozostałych długości wiemy tylko, czy oferta jest. Różowy kwadrat to brak oferty (wszystko zajęte albo zablokowane), żółty to oferta tylko na inny pobyt.':")

# --- table rows paired
j0=src.index("        const avgR=(o,l,skip,x0,y0)=>")
j1=src.index("        const dpct=(x,y)=>",j0)
src=src[:j0]+"""        const dayList=(o,l,skip,x0,y0)=>{ const v=[]; for(let i2=x0;i2<=y0;i2++){ if(skip&&skip(i2)) continue; const p=price(o,i2,l); if(p>0) v.push([i2,p]); } return v; };
        const avgL=(o,l,skip)=>{ const v=dayList(o,l,skip,a,b); return v.length?mean(v.map(x=>x[1])):null; };
        // porównanie tylko na wspólnych dniach: oba obiekty mają cenę w tym samym dniu przyjazdu
        const pairAvg=(l,x0,y0)=>{ const A=dayList(own,l,isClosed,x0,y0), B=dayList(rv,l,null,x0,y0); const mb={}; B.forEach(x=>mb[x[0]]=x[1]); const cm=A.filter(x=>mb[x[0]]!=null); return { nA:A.length, nB:B.length, n:cm.length, x:cm.length?mean(cm.map(z=>z[1])):null, y:cm.length?mean(cm.map(z=>mb[z[0]])):null, ax:A.length?mean(A.map(z=>z[1])):null, by:B.length?mean(B.map(z=>z[1])):null }; };
"""+src[j1:]
# replace the avg rows (month + single) and length rows
k0=src.index("        if (mseg.length>=2 && mseg.length<=3) mseg.forEach")
k1=src.index("        const bd=s3=>")
newAvg="""        const pairRow=(label,hint,l,x0,y0)=>{ const r=pairAvg(l,x0,y0); if(!r.nA&&!r.nB) return null;
          if(!r.nA||!r.nB) return {label,hint,you:r.nA?pln(r.ax):'brak oferty', youSub:r.nA?'':'na '+nl(l)+' w tym okresie', comp:r.nB?pln(r.by):'brak oferty', compSub:r.nB?'':'na '+nl(l)+' w tym okresie', diff:'–', dbg:'#EEF1F8', dfg:'#44506E'};
          if(!r.n) return {label,hint,you:pln(r.ax), youSub:'brak wspólnych dni', comp:pln(r.by), compSub:'brak wspólnych dni', diff:'–', dbg:'#EEF1F8', dfg:'#44506E'};
          const sb=r.n<Math.max(r.nA,r.nB)?'ze wspólnych dni: '+r.n:''; return {label,hint,you:pln(r.x), youSub:sb, comp:pln(r.y), compSub:sb, ...dtxt(dpct(r.x,r.y))}; };
        const pushR=x=>{ if(x) rows.push(x); };
        if (mseg.length>=2 && mseg.length<=3) mseg.forEach(sg=>pushR(pairRow('Średnia cena za noc, '+MN[sg.m], 'Dni przyjazdu '+msRange(sg)+', '+nl(L)+', tylko wspólne dni', L, sg.a, sg.b)));
        else pushR(pairRow('Średnia cena za noc','Średnia ze wspólnych dni przyjazdu, '+nl(L), L, a, b));
        [2,3,5,7,14].forEach(l=>pushR(pairRow('Cena za noc, '+nl(l), (l===L?'Wybrana długość pobytu. ':'')+'Średnia ze wspólnych dni przyjazdu', l, a, b)));
"""
src=src[:k0]+newAvg+src[k1:]
# dni z ofertą row L-based
i2=src.index("        rows.push({label:'Dni z ofertą'"); i3=src.index("\n",i2)
src=src[:i2]+"""        const offLn=(o,skip)=>dayList(o,L,skip,a,b).length;
        rows.push({label:'Dni z ofertą na '+nl(L), hint:'Z '+so.days.length+' dni przyjazdu w okresie. Dłuższy pobyt wymaga wolnych wszystkich nocy.', you:offLn(own,isClosed)+' dni', youSub:'na dowolny pobyt: '+so.off.length, comp:offLn(rv,null)+' dni', compSub:'na dowolny pobyt: '+sc1.off.length, diff:offLn(own,isClosed)===offLn(rv,null)?'tak samo':(offLn(own,isClosed)>offLn(rv,null)?'Ty +'+(offLn(own,isClosed)-offLn(rv,null))+' dni':'Konkurent +'+(offLn(rv,null)-offLn(own,isClosed))+' dni'), ...nt});"""+src[i3:]

# --- long-stay chart: index vs reference length, same day
c0=src.index("      const series=objs.map((o,k)=>{ const offDays=[]")
c1=src.index("      // dzień tygodnia")
newChart="""      const REF = (()=>{ const cnt=l=>{ let c=0; for(let i=a;i<=b;i++){ if(k0skip(i)) continue; if(price(own,i,l)>0) c++; } return c; }; if(cnt(7)>=3) return 7; let best=7,bc=-1; LS.forEach(l=>{ const c=cnt(l); if(c>bc){bc=c;best=l;} }); return best; })();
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
"""
src=src[:c0]+newChart+src[c1:]
rep("Średnia cena za noc w wybranym okresie, zależnie od długości pobytu. Linia zaczyna się dopiero od minimalnego pobytu w danym obiekcie. Opadająca linia to rabat za dłuższy pobyt, płaska to jego brak.</p>","{{losDesc}}</p>")
rep('aria-label="Średnia cena za noc wg długości pobytu"','aria-label="Indeks ceny za noc wg długości pobytu"')
rep('font-family="Inter,sans-serif">zł za noc</text><text x="308" y="284"','font-family="Inter,sans-serif">indeks ceny za noc</text><text x="308" y="284"')
open('/tmp/gen_narz12.py','w',encoding='utf-8').write(src.replace('narz_v11','narz_v12'))
print('ok')
