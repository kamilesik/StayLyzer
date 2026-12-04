const fs=require('fs');
let js=fs.readFileSync('/tmp/v5script.js','utf8');
global.DCLogic=class{constructor(p){this.props=p;} setState(s){Object.assign(this.state,s);} };
global.window={scrollTo(){}};
const C=eval('(()=>{'+js+'; return Component;})()');
function run(st){ const c=new C({}); Object.assign(c.state,st); return c.renderVals(); }
const own='g815488-d15847702';
for (const [from,to,rv,los] of [['2027-08-13','2027-09-12','g815488-d26578160',3],['2027-08-13','2027-09-12','g815488-d26578160',7]]){
let v=run({step:'report',ownId:own,comps:[rv],from,to,unlocked:true,los});
console.log('--- los',los,v.rivalName);
console.log(v.kpis.map(k=>k.value+' | '+k.label).join('\n'));
console.log(v.duelTiles.map(t=>t.label+': '+t.big+' | '+t.sub).join('\n'));
console.log(v.duelRows.map(r=>[r.label,r.you,r.youSub,r.comp,r.compSub,r.diff].join(' ; ')).join('\n'));
console.log(v.freeDesc, v.freeCnt, v.duelFreeA.slice(3,8).map(c=>c.p+'/'+c.n).join(' '), v.duelCalA.slice(6,10).map(c=>c.p+'/'+c.n).join(' '));
}
let v=run({step:'diag',ownId:own,from:'2027-08-13',to:'2027-09-12'}); console.log(v.dTiles[1].big,'|',v.dTiles[1].sub);
