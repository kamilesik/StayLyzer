const fs=require('fs');
let js=fs.readFileSync('/tmp/v5script.js','utf8');
global.DCLogic=class{constructor(p){this.props=p;} setState(s){Object.assign(this.state,s);} };
global.window={scrollTo(){}};
const C=eval('(()=>{'+js+'; return Component;})()');
function run(st){ const c=new C({}); Object.assign(c.state,st); return c.renderVals(); }
const own='g815488-d15847702';
let v=run({step:'report',ownId:own,comps:['g815488-d26578160'],from:'2027-08-13',to:'2027-09-12',unlocked:true,los:5,minSet:'7'});
console.log(v.kpis.map(k=>k.value+' | '+k.label).join('\n'));
console.log(v.duelRows.map(r=>[r.label,r.you,r.youSub,r.comp,r.compSub,r.diff].join(' ; ')).join('\n'));
console.log(v.losDesc); console.log(v.losText); console.log(v.lGrid.map(g=>g.label).join(','), v.lDots.length);
v=run({step:'diag',ownId:own,from:'2027-08-13',to:'2027-09-12',los:14,minSet:'7'}); console.log(v.dTiles[1].big,'|',v.dTiles[1].sub); console.log(v.dTiles[2].big,'|',v.dTiles[2].sub); console.log(v.insights.map(i=>i.title+': '+i.text).join('\n'));
