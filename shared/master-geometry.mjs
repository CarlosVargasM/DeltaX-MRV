// Territories and polygons of the DeltaX-MRV masters, read once per page and checked against their SHA-256.
import {GEOMETRY_URL,loadMaster} from './cooperative-context.mjs';

export function onceFetcher(fetcher=fetch){
  const pending=new Map();
  return url=>{
    if(!pending.has(url))pending.set(url,(async()=>{
      try{const r=await fetcher(url,{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);const body=await r.json();return {ok:true,json:async()=>body}}
      catch(e){pending.delete(url);throw e}
    })());
    return pending.get(url);
  };
}
export async function decodeGeometry(record,name=''){
  if(record?.geometry)return {type:'FeatureCollection',features:[{type:'Feature',id:record.territory_id,properties:{name:record.name},geometry:record.geometry}]};
  if(!record?.geometry_gzip)throw Error('El maestro no tiene geometría para '+name);
  const packed=Uint8Array.from(atob(record.geometry_gzip),c=>c.charCodeAt(0));
  const raw=await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',raw))].map(b=>b.toString(16).padStart(2,'0')).join('');
  if(digest!==record.sha256)throw Error('La geometría de '+name+' no coincide con su huella SHA-256');
  return JSON.parse(new TextDecoder().decode(raw));
}
export function bounds(collection){
  const box=[Infinity,Infinity,-Infinity,-Infinity];
  const visit=c=>{if(typeof c[0]==='number'){box[0]=Math.min(box[0],c[0]);box[1]=Math.min(box[1],c[1]);box[2]=Math.max(box[2],c[0]);box[3]=Math.max(box[3],c[1])}else c.forEach(visit)};
  collection.features.forEach(f=>visit(f.geometry.coordinates));
  if(!box.every(Number.isFinite))throw Error('Geometría sin coordenadas');
  return box;
}
export async function loadTerritories(fetcher=fetch){
  const once=onceFetcher(fetcher),rows=await loadMaster(once),geometry=await (await once(GEOMETRY_URL)).json();
  const record=id=>geometry.cooperatives?.[id]??geometry.additional_sites?.[id];
  return {rows,record,polygons:id=>decodeGeometry(record(id),id)};
}
export const STOCK_URL='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-EarthEngine/main/site/territorial-stock/';
// Latest calculated month; null when it was computed with a geometry that is no longer in the master.
export async function latestStock(id,record,fetcher=fetch){
  const r=await fetcher(STOCK_URL+encodeURIComponent(id)+'.json',{cache:'no-cache'});if(!r.ok)throw Error('HTTP '+r.status);
  const d=await r.json();if(d.schema!=='deltax.territorial-stock/1'||d.territory?.id!==id)throw Error('Serie no reconocida');
  if(record?.sha256&&record.sha256!==d.territory.geometry_sha256)return null;
  return d.months.filter(m=>m.status==='calculated').at(-1)??null;
}
