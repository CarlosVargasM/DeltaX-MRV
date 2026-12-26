import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {applyFields,context,loadMaster,MASTER_URL} from './cooperative-context.mjs';
const engine=new URL('../engine/',import.meta.url),read=async n=>JSON.parse(await readFile(new URL(n,engine),'utf8'));
const master=await read('DeltaX-Master-Cooperatives.json'),geometry=await read('DeltaX-Master-Geometries.json');
const fetcher=(rows,g=geometry)=>async url=>url===MASTER_URL?{ok:true,json:async()=>rows}:g?{ok:true,json:async()=>g}:{ok:false,status:503};
const control=(options)=>({tagName:options?'SELECT':'INPUT',value:'previous',selectedIndex:0,options:(options??[]).map(value=>({value})),events:0,dispatchEvent(){this.events++}});

test('every territory of the real master has a name and a coordinate',async()=>{
  const rows=await loadMaster(fetcher(master));
  assert.deepEqual(rows.map(r=>r.id),master.map(r=>r.id));
  for(const row of rows){const c=context(row);assert.ok(Number.isFinite(c.lat)&&Number.isFinite(c.lon),row.id);assert.equal(c.area,row.reported_area_ha);assert.equal(row.geometry_status,'available',row.id)}
});
test('additions, corrections and removals reach the consumers',async()=>{
  const added={id:'NEW-01',name:'Nuevo',country:'PE',reported_area_ha:3};
  assert.ok((await loadMaster(fetcher([...master,added]))).some(r=>r.id==='NEW-01'));
  assert.equal((await loadMaster(fetcher(master.slice(1)))).length,master.length-1);
  const [first]=await loadMaster(fetcher([{...master[0],name:'Corregido',reported_area_ha:master[0].reported_area_ha+1}]));
  assert.equal(context(first).name,'Corregido');assert.equal(first.geometry_status,'area_changed');
  assert.deepEqual(await loadMaster(fetcher([master[0],master[0],null,{id:' '}])),[]);
});
test('countries of every application vocabulary are recognised',async()=>{
  const rows=await loadMaster(fetcher(master)),pa=context(rows.find(r=>r.country==='PA'));
  for(const options of [['SV','PA'],['SLV','PER','DOM','PAN'],['El Salvador','Perú','República Dominicana','Panamá']]){
    const select=control(options);applyFields(pa,{'#country':'country'},{querySelector:()=>select});assert.equal(select.value,options.at(-1));
  }
  const other=control(['CL']);applyFields(pa,{'#country':'country'},{querySelector:()=>other});assert.equal(other.selectedIndex,-1);
});
test('a missing geometry keeps the names and clears the previous coordinate',async()=>{
  const rows=await loadMaster(fetcher(master,null)),el=control();
  assert.equal(rows.length,master.length);applyFields(context(rows[0]),{'#lat':'lat'},{querySelector:()=>el});assert.equal(el.value,'');assert.ok(el.events);
});
test('an unavailable or invalid master is an error, not an empty list',async()=>{
  await assert.rejects(loadMaster(async()=>({ok:false,status:500})));
  await assert.rejects(loadMaster(fetcher({})));
});
