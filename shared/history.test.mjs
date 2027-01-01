import test from 'node:test';import assert from 'node:assert/strict';import {readFile,readdir} from 'node:fs/promises';
import {loadHistory,loadBiomass,monthSeries,parcelValues,cellQuality,cellRecords} from './history.mjs';
const month=(m,mean)=>({month:m,status:mean===null?'incomplete':'complete',totals:{NDVI:{area_weighted_mean:mean,area_coverage_fraction:1}}});
const archive={schema:'deltax.monthly-history/1',territory:'T-1',geometry_sha256:'a',monthly:[month('2026-11',.5),month('2026-10',null)],cells:{x:[{parcel_id:'p',area_ha:1,indices:{NDVI:[.2,3]}},{parcel_id:'q',area_ha:1,indices:{NDVI:[null,0]}}],y:[{parcel_id:'p',area_ha:3,indices:{NDVI:[.6,5]}}]}};
const reply=(body,status=200)=>async()=>({ok:status===200,status,json:async()=>body});
test('months are ordered and a missing value is not zero',()=>{const r=monthSeries(archive,'NDVI');assert.deepEqual(r.map(x=>[x.month,x.mean]),[['2026-10',null],['2026-11',.5]]);assert.throws(()=>monthSeries({monthly:[month('2026-11',1),month('2026-11',1)]},'NDVI'))});
test('parcels weigh their cells by area',()=>{const v=parcelValues(archive,'NDVI');assert.ok(Math.abs(v.get('p').mean-.5)<1e-12);assert.equal(v.get('p').days,5);assert.equal(v.get('q').mean,null)});
test('the value of the parcel itself is preferred',()=>{const v=parcelValues({...archive,parcels:{p:{NDVI:[.55,6]}}},'NDVI');assert.deepEqual(v.get('p'),{mean:.55,days:6})});
test('cell quality keeps each intersection',()=>{assert.equal(cellQuality(archive,'x','NDVI'),'mixed');assert.equal(cellQuality(archive,'y','NDVI'),'pass');assert.equal(cellQuality(archive,'x','NBR'),'missing');assert.equal(cellRecords(archive,'z','NDVI').length,0)});
test('a series of another geometry or territory is not shown',async()=>{assert.equal(await loadHistory('T-1','b',reply(archive)),null);assert.equal((await loadHistory('T-1','a',reply(archive))).territory,'T-1');assert.equal(await loadHistory('T-1','a',reply(null,404)),null);await assert.rejects(loadHistory('T-2','a',reply(archive)))});
test('published files follow the contract',async()=>{
  const local=async url=>{try{const text=await readFile(url,'utf8');return {ok:true,status:200,json:async()=>JSON.parse(text)}}catch{return {ok:false,status:404}}};
  const esa=await loadBiomass(local);assert.ok(Object.keys(esa.territories).length>0);
  const files=(await readdir(new URL('../data/history/',import.meta.url)).catch(()=>[])).filter(f=>f!=='index.json');
  for(const f of files){const id=f.slice(0,-5),d=await loadHistory(id,esa.territories[id].geometry_sha256,local);assert.ok(d,id+' was calculated with another geometry');monthSeries(d,'NDVI')}
});
