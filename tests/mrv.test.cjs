const E=require('../engine/mrv.js');
async function test(E){let n=0;const check=b=>{if(!b)throw Error("test failed "+n);n++},reject=f=>{try{f();return false}catch{return true}};const a=E.fromBounds([-88.203333,13.76675,-88.193333,13.77675]);check(a.hectares>119&&a.hectares<122);check(reject(()=>E.fromBounds([1,1,0,0])));check(reject(()=>E.polygon({type:"Polygon",coordinates:[[[0,0],[1,1],[0,1],[1,0],[0,0]]]})));check(reject(()=>E.period("2026-02-30","2026-03-01")));check(reject(()=>E.period("2026-05-01","2026-04-01")));check(E.catalogURL("sentinel2",a,"2026-04-01","2026-04-30").includes("intersects="));check(E.catalogURL("GEDI02_A",a,"2025-01-01","2025-04-30").includes("short_name=GEDI02_A"));const v=E.ndvi([2,0,1,1],[6,0,3,1],[1,1,0,1]);check(v.valid===2&&v.mean===.25&&v.values[1]===null&&v.values[2]===null);check(reject(()=>E.ndvi([1],[1,2])));check(Math.abs(E.biomassStock({densityMgHa:100,areaHa:2,carbonFraction:.47}).co2eMg-344.6666666667)<1e-6);check(reject(()=>E.biomassStock({densityMgHa:100,areaHa:0,carbonFraction:.47})));const q=await E.search("GEDI02_B",a,"2025-01-01","2025-04-30",{},async()=>({ok:true,json:async()=>({feed:{entry:[{id:"fixture",time_start:"2025-01-02"}]}})}));check(q.records.length===1&&q.type==="catalog_metadata_not_measurement");return n}

async function paginationTests(){
  const assert=require('node:assert/strict');
  const base='https://stac.dataspace.copernicus.eu/v1/search';
  const feature=id=>({type:'Feature',id,properties:{}});
  const page=(ids,links=[],numberMatched=undefined)=>({type:'FeatureCollection',features:ids.map(feature),links,numberMatched});
  const next=href=>({rel:'next',href});
  const response=data=>({ok:true,json:async()=>data});
  const requested=[],progress=[];
  const result=await E.searchStacPages(base+'?limit=2',{onProgress:x=>progress.push(x)},async url=>{
    requested.push(url);
    return response(requested.length===1?page(['a','b'],[next('?page=2')],3):page(['b','c'],[],3));
  });
  assert.deepEqual(result.raw.features.map(x=>x.id),['a','b','c']);
  assert.equal(result.pagination.pages,2);
  assert.equal(result.pagination.duplicates,1);
  assert.equal(result.pagination.complete,true);
  assert.equal(result.raw.numberReturned,3);
  assert.equal(requested[1],base+'?page=2');
  assert.equal(progress[1].scenes,3);
  const empty=await E.searchStacPages(base,{},async()=>response(page([],[],0)));
  assert.equal(empty.raw.features.length,0);
  await assert.rejects(()=>E.searchStacPages(base,{},async()=>response(page(['a'],[next(base)]))),/Ciclo/);
  await assert.rejects(()=>E.searchStacPages(base,{},async()=>response(page(['a'],[next('https://example.com/v1/search')]))),/no autorizado/);
  await assert.rejects(()=>E.searchStacPages(base,{maxPages:1},async()=>response(page(['a'],[next('?page=2')]))),/Límite/);
  await assert.rejects(()=>E.searchStacPages(base,{},async()=>response(page(['a'],[],2))),/no coincide/);
  await assert.rejects(()=>E.searchStacPages(base,{},async url=>url===base?response(page(['a'],[next('?page=2')])):{ok:false,status:503}),/503/);
  console.log('13 pagination assertions passed (controlled STAC fixtures)');
}

test(E).then(async n=>{console.log(n+' assertions passed');await paginationTests()}).catch(e=>{console.error(e);process.exitCode=1});
