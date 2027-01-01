import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {CIRCLES_URL,INDICES,PARCELS_URL,circleMonths,commonMonth,latest,loadScopes,parcelMonths} from './territorio-completo.mjs';
const head='territorio,mes,ambito,variable,valor,unidad,superficie_ha,pixeles_usados,fechas,estado\n';
const line=(id,m,v,x,s='calculado')=>`${id},${m},territorio completo,${v},${x},índice,98,solo vegetación,4,${s}\n`;
const csv=head+line('SV-01','2026-10','NDVI',.7)+line('SV-01','2026-10','vegetación_pct',86.1)+line('SV-01','2026-11','NDVI','','nubes')+line('SV-01','2026-11','vegetación_pct','','nubes')+line('SV-02','2026-10','NDVI',.9);
const history={schema:'deltax.monthly-history/1',territory:'SV-01',area_ha:40,monthly:[{month:'2026-10',status:'complete',totals:{NDVI:{area_weighted_mean:.5}}}]};
const net=(text=csv,h=history)=>async u=>u===CIRCLES_URL?{ok:true,status:200,text:async()=>text}:h?{ok:true,status:200,json:async()=>h}:{ok:false,status:404};
test('the two scopes stay apart, each with its own area and pixels',async()=>{
  const d=await loadScopes('SV-01',net());
  assert.deepEqual([d.territory.area_ha,d.parcels.area_ha],[98,40]);assert.notEqual(d.territory.pixels,d.parcels.pixels);
  assert.deepEqual([d.territory.months[0].indices.NDVI,d.parcels.months[0].indices.NDVI],[.7,.5]);
  assert.ok(!('cover' in d.parcels.months[0]));assert.ok(!JSON.stringify(d).match(/co2|total|difference/i));
});
test('a cloudy month stays empty and keeps its reason',async()=>{
  const d=await loadScopes('SV-01',net());assert.equal(d.territory.months[1].indices.NDVI,null);assert.equal(d.territory.months[1].state,'nubes');assert.equal(latest(d.territory).month,'2026-10');
});
test('a territory without circles keeps its parcels',async()=>{
  const d=await loadScopes('SV-01',net(head+line('SV-02','2026-10','NDVI',.9)));
  assert.equal(d.territory.months.length,0);assert.equal(d.parcels.months.length,1);
});
test('a mixed scope or an unknown history is refused',()=>{
  assert.throws(()=>circleMonths([{territorio:'SV-01',mes:'2026-10',ambito:'parcelas',variable:'NDVI',valor:'1'}],'SV-01'));
  assert.throws(()=>parcelMonths({...history,territory:'SV-02'},'SV-01'));assert.ok(PARCELS_URL.includes('/data/history/'));
});
test('the published table gives 25 cooperatives with every index',async()=>{
  let text;try{text=await readFile(new URL('../panama-dashboard-2027/datos/cientificos/indicadores_circulos.csv',import.meta.url),'utf8')}catch{return}
  const ids=[...new Set(text.trim().split('\n').slice(1).map(l=>l.split(',')[0]))];assert.equal(ids.length,25);
  const rows=text.trim().split('\n').slice(1).map(l=>{const c=l.split(',');return Object.fromEntries(head.trim().split(',').map((k,i)=>[k,c[i]]))});
  for(const id of ids){const d=circleMonths(rows,id);assert.ok(d.months.length>=25&&d.area_ha>0,id);assert.ok(INDICES.every(k=>k in d.months[0].indices),id);
    for(const m of d.months){const s=Object.values(m.cover);if(s.every(v=>v!==null))assert.ok(Math.abs(s.reduce((a,b)=>a+b)-100)<.05,id+m.month)}}
});
test('it opens with the last month that both scopes have',async()=>{
  const d=await loadScopes('SV-01',net(csv+line('SV-01','2026-12','NDVI',.8)));
  assert.equal(latest(d.territory).month,'2026-12');assert.equal(commonMonth(d),'2026-10');
});
