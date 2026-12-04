src=open('/tmp/gen_narz10.py',encoding='utf-8').read()
def rep(old,new,cnt=1):
    global src
    c=src.count(old)
    assert c==cnt,(c,cnt,old[:80])
    src=src.replace(old,new)

# 1. helpers
rep("const monthOf = i =>", """const msSegs=(o,a,b,skip)=>{ const out=[]; for(let i=a;i<=b;i++){ if(skip&&skip(i)) continue; if(!hasOffer(o,i)) continue; const m=minDay(o,i); const last=out[out.length-1]; if(last&&last.m===m) last.b=i; else out.push({m,a:i,b:i}); } return out; };
const msRange=s=>s.a===s.b?dd(s.a):dd(s.a)+'–'+dd(s.b);
const msBig=segs=>{ if(!segs.length) return 'brak ofert'; if(segs.length===1) return segs[0].m===1?'od 1 nocy':'od '+nl(segs[0].m); const v=segs.map(s=>s.m); const u=v.filter((x,k)=>k===0||x!==v[k-1]); if(u.length<=3) return u.slice(0,-1).join(' → ')+' → '+nl(u[u.length-1]); return 'od '+Math.min(...v)+' do '+nl(Math.max(...v)); };
const msList=segs=>segs.map(s=>nl(s.m)+' ('+msRange(s)+')').join(', ');
const monthOf = i =>""")

# 2. cardOf min stay
rep("""        minNote += ' Ta wartość nie zależy od wybranej długości pobytu.'; }""","""        const sg=msSegs(o,a,b,skip); if(sg.length>1) minNote='Minimalny pobyt zmienia się w tym okresie: '+msList(sg)+'.';
        minNote += ' Nie zależy od wybranej długości pobytu, tylko od dnia przyjazdu.'; }""")
rep("minStay: top ? (top.L===1?'od 1 nocy':'od '+nl(top.L)) : 'brak danych', minNote,","minStay: top ? msBig(msSegs(o,a,b,skip)) : 'brak danych', minNote,")

# 3. KPI
rep("label:'Twoja cena względem średniej konkurentów'+(ratios.length?' (typowy dzień, z '+ratios.length+' porównanych dni)':'')","label:'Twoja cena względem średniej konkurentów'+(ratios.length?' (typowy dzień = mediana z '+ratios.length+' porównanych dni)':'')")
rep("{ value:tm(so), label:'Twój minimalny pobyt w tym okresie (konkurenci: '+sc.map(tm).join(' i ')+')', color:'#0B1B3A' }",
"{ value:msBig(msSegs(own,a,b,isClosed)), label:'Twój minimalny pobyt'+(msSegs(own,a,b,isClosed).length>1?': '+msList(msSegs(own,a,b,isClosed)):' w tym okresie')+' (konkurenci: '+usable.map(c=>{ const g=msSegs(c,a,b); return g.length>1?msList(g):msBig(g); }).join(' i ')+')', color:'#0B1B3A' }")

# 4. duel tiles template
rep("""<div style="font-size:12px;font-weight:600;letter-spacing:.5px;text-transform:uppercase;color:#6B7794">{{t.label}}</div><div style="font-size:28px;font-weight:800;line-height:1.15;margin-top:3px">{{t.big}}</div><div style="display:{{t.barDisp}}""",
"""<div style="font-size:13px;font-weight:600;color:#6B7794;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{t.label}}</div><div style="font-size:30px;font-weight:800;line-height:1.15;margin-top:3px;color:{{t.col}};white-space:nowrap">{{t.big}}</div><div style="display:{{t.barDisp}}""")
i0=src.index("        base.duelTiles=[")
i1=src.index("        ];",i0)+len("        ];")
newTiles="""        const colP = medPc==null?'#0B1B3A':(Math.abs(medPc-1)<0.02?'#0B1B3A':(medPc>1?'#A33B00':'#0B6B5F'));
        base.duelTiles=[
          { label:'Twoja cena vs '+short(rv.name), col:colP, big:medPc!=null?(Math.abs(medPc-1)<0.005?'0%':sgn(medPc-1)+p0b(medPc-1)+'%'):'–', barDisp:'none', bar:[], sub:medPc!=null?'Typowy dzień: '+(Math.abs(medPc-1)<0.02?'masz prawie tę samą cenę co konkurent':(medPc>1?'jesteś o '+p0b(medPc-1)+'% droższy':'jesteś o '+p0b(medPc-1)+'% tańszy'))+'. To mediana z '+pairs.length+' porównanych dni, czyli środkowy wynik: w połowie dni różnica jest większa, w połowie mniejsza.':'Brak wspólnych dni z cenami.' },
          { label:'Typowa różnica za noc', col:colP, big:medGap!=null?sgn(medGap)+Math.round(Math.abs(medGap))+' zł':'–', barDisp:'none', bar:[], sub:medGap!=null?'Mediana różnicy w dniu przyjazdu: '+(medGap>=0?'Ty drożej':'Ty taniej')+' niż '+short(rv.name)+'.':'' },
          { label:'Drożej · podobnie · taniej', col:'#0B1B3A', big:pairs.length?nPr+' · '+nEq+' · '+nCh:'–', barDisp:pairs.length?'flex':'none', bar:[{w:nPr,bg:'#F59A55',t:'drożej: '+nPr+' dni'},{w:nEq,bg:'#C9D2E8',t:'podobnie: '+nEq+' dni'},{w:nCh,bg:'#6FC49A',t:'taniej: '+nCh+' dni'}], sub:'Liczba dni, w których jesteś drożej (pomarańczowy), podobnie (szary, różnica poniżej 3%) i taniej (zielony).' },
          { label:'Dni bez oferty', col:'#0B1B3A', big:(so.days.length-so.off.length)+' · '+(sc1.days.length-sc1.off.length), barDisp:'none', bar:[], sub:'Ty · konkurent. '+(soldOwn.length ? 'W '+soldOwn.length+' dniach nie masz oferty, a '+short(rv.name)+' ma. Możliwe, że Twoje terminy są już zajęte.' : 'Nie ma dni, w których masz brak oferty, a konkurent ją ma.'+(onlyOwn.length?' W '+onlyOwn.length+' dniach to on nie ma oferty, a Ty masz.':'')) }
        ];"""
src=src[:i0]+newTiles+src[i1:]

# 5. table rows
j0=src.index("        const avgL=(o,l,skip)=>")
j1=src.index("        [2,3,5,7,14].forEach(l=>{ const x=avgL")
newRows="""        const avgR=(o,l,skip,x0,y0)=>{ const v=[]; for(let i2=x0;i2<=y0;i2++){ if(skip&&skip(i2)) continue; const p=price(o,i2,l); if(p>0) v.push(p); } return v.length?mean(v):null; };
        const avgL=(o,l,skip)=>avgR(o,l,skip,a,b);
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
        if (mseg.length>=2 && mseg.length<=3) mseg.forEach(sg=>{ const x=avgR(own,L,isClosed,sg.a,sg.b), y=avgR(rv,L,null,sg.a,sg.b); rows.push({label:'Średnia cena za noc, '+MN[sg.m-1], hint:'Dni przyjazdu '+msRange(sg)+', '+nl(L), you:pln(x), youSub:'', comp:pln(y), compSub:'', ...dtxt(dpct(x,y))}); });
        else rows.push({label:'Średnia cena za noc', hint:'Średnia z dni przyjazdu, '+nl(L), you:pln(so.mean), youSub:'', comp:pln(sc1.mean), compSub:'', ...dtxt(dpct(so.mean,sc1.mean))});
"""
src=src[:j0]+newRows+src[j1:]
rep("hint:l===L?'Wybrana długość pobytu':'Średnia z dni przyjazdu'","hint:l===L?'Wybrana długość pobytu, średnia z okresu':'Średnia z dni przyjazdu w okresie'")
# min stay row
rep("""rows.push({label:'Minimalny pobyt', hint:'Najkrótszy pobyt, na jaki jest oferta', you:mt(tO), youSub:'', comp:mt(tC), compSub:'', diff:(tO&&tC)?(tO.L===tC.L?'tak samo':(tO.L>tC.L?'Ty wymagasz dłuższego':'Ty wymagasz krótszego')):'–', ...nt});""",
"""const gO=msSegs(own,a,b,isClosed), gC=msSegs(rv,a,b);
        rows.push({label:'Minimalny pobyt', hint:'Najkrótszy pobyt, na jaki jest oferta (zależy od dnia przyjazdu)', you:msBig(gO), youSub:gO.length>1?msList(gO):'', comp:msBig(gC), compSub:gC.length>1?msList(gC):'', diff:(gO.length>1||gC.length>1)?(gO.length>1&&gC.length<=1?'Ty zmieniasz w okresie':(gC.length>1&&gO.length<=1?'Konkurent zmienia w okresie':'Oba zmieniają w okresie')):((tO&&tC)?(tO.L===tC.L?'tak samo':(tO.L>tC.L?'Ty wymagasz dłuższego':'Ty wymagasz krótszego')):'–'), ...nt});""")
rep("Ostatnia kolumna pokazuje, jak wypadasz względem {{rivalName}}: pomarańczowy to drożej, zielony to taniej.</p>","Ostatnia kolumna pokazuje, jak wypadasz względem {{rivalName}}: pomarańczowy to drożej, zielony to taniej. Przy okresie na przełomie miesięcy średnią liczymy osobno dla każdego miesiąca, bo jedna średnia zasłania skok ceny.</p>'''+LOSBAR+'''")

# 6. calendars: fixed height
rep("padding:5px 5px 6px;min-height:58px;min-width:0","padding:5px 5px 6px;height:70px;box-sizing:border-box;overflow:hidden;min-width:0",4)
# delta only
k=src.index('{{duelDelta}}'); k2=src.index('padding:6px 6px 7px;min-height:66px;min-width:0',k)
src=src[:k2]+'padding:6px 6px 7px;height:80px;box-sizing:border-box;overflow:hidden;min-width:0'+src[k2+len('padding:6px 6px 7px;min-height:66px;min-width:0'):]
rep("font-size:14px;font-weight:700;color:{{c.fg}};line-height:1.25\">{{c.p}}","font-size:14px;font-weight:700;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis\">{{c.p}}",2)
rep("font-size:15px;font-weight:800;color:{{c.fg}};line-height:1.25\">{{c.p}}","font-size:15px;font-weight:800;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis\">{{c.p}}",2)
rep("font-size:16px;font-weight:800;color:{{c.fg}};line-height:1.25\">{{c.p}}","font-size:16px;font-weight:800;color:{{c.fg}};line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis\">{{c.p}}")
rep("p:'min. '+nl(m), n:'inny pobyt',","p:'min. '+m, n:(m===1?'noc':(m<5?'noce':'nocy')),")

# 7. availability map with L
rep("""<p style="margin:0 0 12px;color:#44506E;font-size:15px">Ile apartamentów ma dziś wolnych każdy z obiektów w danym dniu przyjazdu (pobyt na 7 nocy). Im ciemniejszy zielony, tym więcej wolnych. Różowy to dzień bez oferty, czyli prawdopodobnie wszystko zajęte.</p>""",
"""<p style="margin:0 0 12px;color:#44506E;font-size:15px">{{freeDesc}}</p>'''+LOSBAR+'''""")
rep("""mało wolnych<sc-for list="{{freeLeg}}" as="h" hint-placeholder-count="5"><span style="display:inline-block;width:20px;height:14px;border-radius:3px;background:{{h.bg}}"></span></sc-for>dużo wolnych</span>""",
"""<sc-if value="{{freeCnt}}" hint-placeholder-val="{{ true }}"><span style="display:inline-flex;align-items:center;gap:4px">mało wolnych<sc-for list="{{freeLeg}}" as="h" hint-placeholder-count="5"><span style="display:inline-block;width:20px;height:14px;border-radius:3px;background:{{h.bg}}"></span></sc-for>dużo wolnych</span></sc-if><sc-if value="{{freeYes}}" hint-placeholder-val="{{ false }}"><span style="display:inline-flex;align-items:center;gap:6px"><span style="display:inline-block;width:16px;height:14px;border-radius:3px;background:#5FBE8E"></span>jest oferta</span></sc-if>""")
# the original gradient span was wrapped in an outer <span>; fix the dangling opener
src=src.replace("""<span style="display:inline-flex;align-items:center;gap:4px"><sc-if value="{{freeCnt}}\"""","""<sc-if value="{{freeCnt}}\"""")
rep("duelFreeA:[], duelFreeB:[], freeLeg:[], freeNote:'',","duelFreeA:[], duelFreeB:[], freeLeg:[], freeNote:'', freeDesc:'', freeCnt:true, freeYes:false,")
rep("Każdy kwadrat to dzień przyjazdu. Procent pokazuje, o ile Twoja cena za noc jest wyższa (+) lub niższa (−) niż u {{rivalName}}. Pod spodem: Twoja cena / jego cena.</p>","Każdy kwadrat to dzień przyjazdu. Procent pokazuje, o ile Twoja cena za noc jest wyższa (+) lub niższa (−) niż u {{rivalName}}. Pod spodem: Twoja cena / jego cena.</p>'''+LOSBAR+'''")
rep("const freeCells=(o,skC)=>{","const cnt7=L===7;\n        const freeCells=(o,skC)=>{")
rep("            else if(fr>0){ const lv=","            else if(!cnt7 && price(o,i2,L)>0) c={bg:FG[3][0],bd:'transparent',fg:'#0B1B3A',fg2:'#0B1B3A',p:'jest',n:'oferta',tip:dlong(i2)+': Booking.com pokazuje ofertę na '+nl(L)};\n            else if(!cnt7 && hasOffer(o,i2)) { const m2=minDay(o,i2); c={bg:'#FFF4D6',bd:'#F0D488',fg:'#0B1B3A',fg2:'#44506E',p:'min. '+m2,n:(m2===1?'noc':(m2<5?'noce':'nocy')),tip:dlong(i2)+': brak oferty na '+nl(L)+', najkrótszy pobyt: '+nl(m2)}; }\n            else if(cnt7 && fr>0){ const lv=")
rep("else if(hasOffer(o,i2)) c={bg:'#FFF4D6',bd:'#F0D488',fg:'#0B1B3A',fg2:'#44506E',p:'inny',n:'pobyt',tip:dlong(i2)+': brak oferty na 7 nocy, jest na inną długość pobytu'};","else if(cnt7 && hasOffer(o,i2)) c={bg:'#FFF4D6',bd:'#F0D488',fg:'#0B1B3A',fg2:'#44506E',p:'inny',n:'pobyt',tip:dlong(i2)+': brak oferty na 7 nocy, jest na inną długość pobytu'};")
rep("base.freeNote='Jak to liczymy:","base.freeCnt=cnt7; base.freeYes=!cnt7;\n        base.freeDesc=cnt7?'Ile apartamentów ma dziś wolnych każdy z obiektów w danym dniu przyjazdu (pobyt na 7 nocy). Im ciemniejszy zielony, tym więcej wolnych. Różowy to dzień bez oferty, czyli prawdopodobnie wszystko zajęte.':'Pobyt na '+nl(L)+': zielony kwadrat oznacza, że Booking.com pokazuje ofertę na tę długość pobytu, różowy że oferty nie ma. Liczbę wolnych apartamentów mierzymy tylko dla pobytu na 7 nocy, więc przełącz na 7 nocy, żeby zobaczyć liczby.';\n        base.freeNote=!cnt7?'Dla pobytu innego niż 7 nocy wiemy tylko, czy Booking.com pokazuje ofertę, bez liczby wolnych apartamentów. Różowy dzień oznacza brak oferty na tę długość pobytu: wszystko zajęte, zablokowane albo wymagany inny pobyt (wtedy kwadrat jest żółty).':'Jak to liczymy:")
open('/tmp/gen_narz11.py','w',encoding='utf-8').write(src)
print('ok')
