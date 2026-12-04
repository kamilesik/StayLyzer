import re
s=open('Main.dc.html',encoding='utf-8').read()
s=s.replace(' W 3 dniach nie masz oferty.</p>','</p>')
lines=s.split('\n')
i=[k for k,l in enumerate(lines) if 'Ceny dzień po dniu' in l][0]
def card(svg,label):
    return ('<div style="background:#fff;border:1px solid #DDE3F0;border-radius:18px;padding:10px 10px 12px;display:flex;flex-direction:column;gap:10px">'
      '<div style="background:#F4F6FB;border-radius:12px;height:76px;display:flex;align-items:center;justify-content:center">'+svg+'</div>'
      '<span style="font-size:17px;font-weight:700;line-height:1.2;padding:0 4px">'+label+'</span></div>')
B='#2450F0';T='#0F9D8A';Y='#FFC83D'
c1='<svg width="110" height="62" viewBox="0 0 110 62" aria-hidden="true"><rect x="2" y="2" width="106" height="58" rx="10" fill="#fff" stroke="#DDE3F0" stroke-width="2"/><polyline points="12,44 30,36 46,42 66,22 98,14" fill="none" stroke="%s" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><polyline points="12,50 30,46 46,49 66,36 98,32" fill="none" stroke="%s" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><rect x="12" y="8" width="30" height="11" rx="5.5" fill="%s"/></svg>'%(B,T,Y)
cells=''
for r in range(3):
    for c in range(5):
        x=14+c*17;y=10+r*15
        bad=(r,c) in [(1,1),(1,2),(1,3)]
        cells+='<rect x="%d" y="%d" width="13" height="11" rx="3.5" fill="%s"/>'%(x,y,'#F6B8B8' if bad else '#DDE3F0')
        if bad: cells+='<path d="M%d %dl5 5M%d %dl-5 5" stroke="#C23B3B" stroke-width="2" stroke-linecap="round"/>'%(x+4,y+3,x+9,y+3)
c2='<svg width="110" height="62" viewBox="0 0 110 62" aria-hidden="true"><rect x="2" y="2" width="106" height="58" rx="10" fill="#fff" stroke="#DDE3F0" stroke-width="2"/>'+cells+'</svg>'
cells=''
for r in range(3):
    for c in range(5):
        x=14+c*17;y=10+r*15
        col='#BFE8D0' if (r*5+c)%4 else '#1E8E5A'
        if (r,c) in [(0,4),(2,0)]: col='#DDE3F0'
        cells+='<rect x="%d" y="%d" width="13" height="11" rx="3.5" fill="%s"/>'%(x,y,col)
c3='<svg width="110" height="62" viewBox="0 0 110 62" aria-hidden="true"><rect x="2" y="2" width="106" height="58" rx="10" fill="#fff" stroke="#DDE3F0" stroke-width="2"/>'+cells+'</svg>'
c4='<svg width="110" height="62" viewBox="0 0 110 62" aria-hidden="true"><rect x="2" y="2" width="106" height="58" rx="10" fill="#fff" stroke="#DDE3F0" stroke-width="2"/><circle cx="34" cy="28" r="15" fill="%s"/><rect x="28" y="42" width="12" height="7" rx="3" fill="#B57A00"/><path d="M28 28l5 5 8-9" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/><rect x="58" y="16" width="38" height="11" rx="5.5" fill="#E3F4EA"/><rect x="58" y="33" width="28" height="11" rx="5.5" fill="#FFE9D6"/></svg>'%Y
grid='<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;max-width:520px;margin:0 0 30px">'+card(c1,'Ceny dzień po dniu')+card(c2,'Dni bez oferty')+card(c3,'Dostępność')+card(c4,'Konkretne zalecenia')+'</div>'
lines[i]=grid
open('Main.dc.html','w',encoding='utf-8').write('\n'.join(lines))
