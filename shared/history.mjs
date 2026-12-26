// Published satellite series of the master territories: monthly indices and ESA biomass.
export const indicators=['NDVI','EVI','SAVI','NDRE','NDMI','NBR'];
const finite=x=>Number.isFinite(x)?x:null,ROOT=new URL('../data/',import.meta.url);
async function json(path,fetcher){const r=await fetcher(new URL(path,ROOT),{cache:'no-cache'});if(r.status===404)return null;if(!r.ok)throw Error('HTTP '+r.status);return r.json()}

// A series is shown only when it was calculated with the geometry that the master has now.
export async function loadHistory(id,sha,fetcher=fetch){
  const d=await json('history/'+encodeURIComponent(id)+'.json',fetcher);if(!d)return null;
  if(d.schema!=='deltax.monthly-history/1'||d.territory!==id)throw Error('Serie mensual no reconocida');
  return d.geometry_sha256===sha?d:null;
}
export async function loadBiomass(fetcher=fetch){
  const d=await json('esa-biomass/territories.json',fetcher);if(d?.schema!=='deltax.esa-biomass/1')throw Error('Biomasa ESA no reconocida');return d;
}
export function monthSeries(archive,indicator){
  if(!indicators.includes(indicator)||!Array.isArray(archive?.monthly))throw Error('Archivo mensual inválido');
  const rows=archive.monthly.map(m=>{const t=m.totals?.[indicator]??{};return {month:m.month,status:m.status,mean:finite(t.area_weighted_mean),coverage:finite(t.area_coverage_fraction),accepted:finite(t.accepted_parcels),reported:finite(t.reported_parcels),scenes:finite(t.unique_scenes),area:finite(t.accepted_area_ha)}});
  if(rows.some(r=>!/^\d{4}-\d{2}$/.test(r.month))||new Set(rows.map(r=>r.month)).size!==rows.length)throw Error('Meses inválidos o duplicados');
  return rows.sort((a,b)=>a.month.localeCompare(b.month));
}
const weighted=list=>{let sum=0,area=0,days=0;for(const {value:[mean,n],ha} of list)if(Number.isFinite(mean)){sum+=mean*ha;area+=ha;days=Math.max(days,n)}return area?{mean:sum/area,days}:{mean:null,days:0}};
// Parcels of the last complete month; from their cells when the file has no value of its own. Without an accepted observation the value is null.
export function parcelValues(archive,indicator){
  if(Object.keys(archive?.parcels??{}).length)return new Map(Object.entries(archive.parcels).map(([id,v])=>[id,{mean:finite(v[indicator]?.[0]),days:v[indicator]?.[1]??0}]));
  const by=new Map();
  for(const records of Object.values(archive?.cells??{}))for(const r of records){if(!by.has(r.parcel_id))by.set(r.parcel_id,[]);by.get(r.parcel_id).push({value:r.indices?.[indicator]??[null,0],ha:r.area_ha})}
  return new Map([...by].map(([id,list])=>[id,weighted(list)]));
}
export function cellRecords(archive,cell,indicator){return (archive?.cells?.[cell]??[]).map(r=>({parcel:r.parcel_id,area:r.area_ha,mean:finite(r.indices?.[indicator]?.[0]),days:r.indices?.[indicator]?.[1]??0}))}
export function cellQuality(archive,cell,indicator){const r=cellRecords(archive,cell,indicator),n=r.filter(x=>x.mean!==null).length;return !n?'missing':n===r.length?'pass':'mixed'}
