import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {MASTER_URL} from './cooperative-context.mjs';
import {bounds,decodeGeometry,latestStock,loadTerritories} from './master-geometry.mjs';
const engine=new URL('../engine/',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,engine),'utf8'));
const master=await read('DeltaX-Master-Cooperatives.json'),geometry=await read('DeltaX-Master-Geometries.json');
let calls=0;const fetcher=async url=>{calls++;return {ok:true,json:async()=>url===MASTER_URL?master:geometry}};

test('every territory of the master opens its own polygons, reading each file once',async()=>{
  const t=await loadTerritories(fetcher);assert.equal(t.rows.length,master.length);assert.equal(calls,2);
  for(const row of t.rows){
    const c=await t.polygons(row.id),b=bounds(c),count=geometry.cooperatives[row.id]?.parcel_count??1;
    assert.equal(c.features.length,count,row.id);assert.ok(b[0]<b[2]&&b[1]<b[3],row.id);
  }
});
test('an altered geometry is rejected',async()=>{
  const id=master[0].id;await assert.rejects(decodeGeometry({...geometry.cooperatives[id],sha256:'0'.repeat(64)},id),/huella/);
  await assert.rejects(decodeGeometry(undefined,'X'),/no tiene geometría/);
});
test('the estimate of another geometry is not shown as current',async()=>{
  const id=master[0].id,rec=geometry.cooperatives[id];
  const d=sha=>async()=>({ok:true,json:async()=>({schema:'deltax.territorial-stock/1',territory:{id,geometry_sha256:sha},months:[{month:'2026-01',status:'calculated'},{month:'2026-02',status:'no_data'}]})});
  assert.equal((await latestStock(id,rec,d(rec.sha256))).month,'2026-01');assert.equal(await latestStock(id,rec,d('other')),null);
  await assert.rejects(latestStock(id,rec,async()=>({ok:false,status:404})),/404/);
});
