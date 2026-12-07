/* DeltaX MRV core: not a credit certification engine. */
(function(root){'use strict';
function createEngine(){
const R=6371008.8,rad=x=>x*Math.PI/180,finite=x=>typeof x==="number"&&Number.isFinite(x);
function polygon(g){if(g?.type==="Feature")g=g.geometry;if(g?.type!=="Polygon"||g.coordinates?.length!==1)throw Error("Se requiere Polygon GeoJSON WGS84 sin huecos.");const p=g.coordinates[0];if(p.length<4||p.some(a=>!Array.isArray(a)||a.length!==2||!a.every(finite)||Math.abs(a[0])>180||Math.abs(a[1])>90))throw Error("Vértices inválidos");if(p[0].join()!==p.at(-1).join())throw Error("Anillo no cerrado");const x=p.map(a=>a[0]),y=p.map(a=>a[1]),bbox=[Math.min(...x),Math.min(...y),Math.max(...x),Math.max(...y)];if(bbox[2]-bbox[0]>=180)throw Error("Cruce antimeridiano no soportado");
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),on=(a,b,c)=>Math.abs(cross(a,b,c))<1e-12&&c[0]>=Math.min(a[0],b[0])-1e-12&&c[0]<=Math.max(a[0],b[0])+1e-12&&c[1]>=Math.min(a[1],b[1])-1e-12&&c[1]<=Math.max(a[1],b[1])+1e-12;
for(let i=0;i<p.length-1;i++){if(p[i].join()===p[i+1].join())throw Error("Vértice duplicado");for(let j=i+2;j<p.length-1;j++){if(i===0&&j===p.length-2)continue;const [a,b,c,d]=[p[i],p[i+1],p[j],p[j+1]];if(cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0||on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b))throw Error("Autointersección")}}
let area=0;for(let i=0;i<p.length-1;i++)area+=rad(p[i+1][0]-p[i][0])*(Math.sin(rad(p[i][1]))+Math.sin(rad(p[i+1][1])));const hectares=Math.abs(area)*R*R/2/10000;if(!finite(hectares)||hectares<=0)throw Error("Área inválida");return{geometry:g,bbox,hectares}}
function fromBounds(b){if(!Array.isArray(b)||b.length!==4||!b.every(finite)||b[0]>=b[2]||b[1]>=b[3])throw Error("Bounding box inválido");return polygon({type:"Polygon",coordinates:[[[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]],[b[0],b[1]]]]})}
function period(s,e){for(const d of [s,e])if(!/^\d{4}-\d{2}-\d{2}$/.test(d)||!Number.isFinite(Date.parse(d))||new Date(d).toISOString().slice(0,10)!==d)throw Error("Fecha inválida");if(s>e)throw Error("Fechas invertidas");return[s+"T00:00:00Z",e+"T23:59:59Z"]}
function query(base,p){return base+"?"+Object.entries(p).map(([k,v])=>encodeURIComponent(k)+"="+encodeURIComponent(v)).join("&")}
function catalogURL(source,area,start,end,{limit=30,cloud=100}={}){const a=polygon(area.geometry??area),t=period(start,end);if(!Number.isInteger(limit)||limit<1||limit>100)throw Error("Límite inválido");if(source==="sentinel2"){if(!finite(cloud)||cloud<0||cloud>100)throw Error("Nubosidad inválida");return query("https://stac.dataspace.copernicus.eu/v1/search",{collections:"sentinel-2-l2a",intersects:JSON.stringify(a.geometry),datetime:t.join("/"),limit,"filter-lang":"cql2-text",filter:"eo:cloud_cover <= "+cloud})}if(["GEDI02_A","GEDI02_B"].includes(source))return query("https://cmr.earthdata.nasa.gov/search/granules.json",{short_name:source,version:"002",bounding_box:a.bbox.join(","),temporal:t.join(","),page_size:limit});throw Error("Fuente no soportada")}
async function searchStacPages(initialUrl,{maxPages=1000,onProgress=()=>{},signal}={},fetcher=fetch){
  if(!Number.isInteger(maxPages)||maxPages<1||maxPages>1000)throw Error("Límite de páginas inválido");
  const origin="https://stac.dataspace.copernicus.eu";
  function safeUrl(href,base){
    const u=new URL(href,base);
    if(u.origin!==origin||u.pathname!=="/v1/search"||u.username||u.password||u.hash)throw Error("Enlace STAC no autorizado");
    return u.href;
  }
  let next=safeUrl(initialUrl,origin),first=null,pages=0,matched=null,duplicates=0;
  const visited=new Set(),features=new Map(),requests=[];
  while(next){
    if(visited.has(next))throw Error("Ciclo de paginación STAC; consulta incompleta");
    if(pages>=maxPages)throw Error("Límite de páginas alcanzado; divide el período o territorio");
    visited.add(next);
    const timeout=typeof AbortSignal.timeout==="function"?AbortSignal.timeout(30000):undefined;
    const requestSignal=signal&&timeout&&typeof AbortSignal.any==="function"?AbortSignal.any([signal,timeout]):signal||timeout;
    const r=await fetcher(next,{signal:requestSignal,redirect:"error"});
    if(!r.ok)throw Error("Copernicus HTTP "+r.status+"; consulta incompleta");
    const data=await r.json();
    if(!Array.isArray(data.features)||!Array.isArray(data.links??[]))throw Error("Respuesta STAC no reconocida");
    if(first===null)first=data;
    const reported=data.numberMatched??data.context?.matched;
    if(Number.isSafeInteger(reported)&&reported>=0){
      if(matched!==null&&matched!==reported)throw Error("El total del catálogo cambió durante la consulta; repite la búsqueda");
      matched=reported;
    }
    for(const f of data.features){
      if(typeof f?.id!=="string"||!f.id.trim())throw Error("Escena STAC sin identificador");
      if(features.has(f.id)){duplicates++;continue;}
      features.set(f.id,f);
    }
    pages++;requests.push({url:next,returned:data.features.length});
    const links=(data.links??[]).filter(l=>l?.rel==="next");
    if(links.length>1)throw Error("Paginación STAC ambigua");
    if(links.length){
      const link=links[0];
      if(typeof link.href!=="string"||!link.href.trim()||(link.method??"GET").toUpperCase()!=="GET"||link.body!=null||link.headers!=null)throw Error("Enlace de paginación STAC no compatible");
      next=safeUrl(link.href,next);
    }else next=null;
    onProgress({pages,scenes:features.size,duplicates});
  }
  if(matched!==null&&matched!==features.size)throw Error("Total del catálogo no coincide; consulta incompleta");
  if(matched===null&&features.size>=10000)throw Error("Posible límite del catálogo; divide el período o territorio");
  const all=[...features.values()];
  const raw={...first,features:all,numberReturned:all.length,links:(first.links??[]).filter(l=>!["next","prev","first","last"].includes(l.rel))};
  if(raw.context)raw.context={...raw.context,returned:all.length};
  return {raw,pagination:{complete:true,pages,duplicates,matched,returned:all.length,requests}};
}
async function search(source,area,start,end,options={},fetcher=fetch){
  const url=catalogURL(source,area,start,end,options);
  let raw,pagination;
  if(source==="sentinel2"){({raw,pagination}=await searchStacPages(url,options,fetcher));}
  else{const r=await fetcher(url);if(!r.ok)throw Error(source+" HTTP "+r.status);raw=await r.json();}
  const entries=source==="sentinel2"?raw.features:raw.feed?.entry;
  if(!Array.isArray(entries))throw Error("Respuesta no reconocida");
  return{source,url,retrieved_at:new Date().toISOString(),type:"catalog_metadata_not_measurement",records:entries.map(x=>source==="sentinel2"?{id:x.id,date:x.properties?.datetime??null,cloud:x.properties?.["eo:cloud_cover"]??null,assets:x.assets??{}}:{id:x.id,date:x.time_start??null,links:x.links??[]}),raw,...(pagination?{pagination}:{})};
}
function ndvi(red,nir,mask=null){if(!red||!nir||red.length!==nir.length||mask&&mask.length!==red.length)throw Error("Bandas desalineadas");let valid=0,sum=0,min=Infinity,max=-Infinity;const values=Array.from(red,(r,i)=>{const n=nir[i];if(mask&&!mask[i]||!finite(r)||!finite(n)||r<0||n<0||n+r===0)return null;const v=(n-r)/(n+r);valid++;sum+=v;min=Math.min(min,v);max=Math.max(max,v);return v});return{values,valid,total:red.length,mean:valid?sum/valid:null,min:valid?min:null,max:valid?max:null}}
function biomassStock({densityMgHa,areaHa,carbonFraction}){if(![densityMgHa,areaHa,carbonFraction].every(finite)||densityMgHa<0||areaHa<=0||carbonFraction<=0||carbonFraction>1)throw Error("Parámetros inválidos");return{type:"aboveground_carbon_stock_not_credits",biomassMg:densityMgHa*areaHa,carbonMg:densityMgHa*areaHa*carbonFraction,co2eMg:densityMgHa*areaHa*carbonFraction*44/12}}
function carbonChange({biomassMg,changeFactor}){if(!finite(biomassMg)||biomassMg<0)throw Error("Biomasa inicial inválida");if(changeFactor===null||changeFactor===undefined)return{biomassMg:null,carbonMg:null,co2eMg:null,incrementBiomassMg:null,incrementCo2eMg:null};if(!finite(changeFactor))throw Error("Variación inválida");const incrementBiomassMg=biomassMg*Math.max(changeFactor,0),b=biomassMg+incrementBiomassMg;return{biomassMg:b,carbonMg:b*.47,co2eMg:b*.47*44/12,incrementBiomassMg,incrementCo2eMg:incrementBiomassMg*.47*44/12}}
function pixelChanges(current,historical){return Object.fromEntries(["NDVI","EVI","SAVI","NDRE","NDMI","NBR"].map(k=>[k,finite(current?.[k])&&finite(historical?.[k])?current[k]-historical[k]:null]))}
return{polygon,fromBounds,period,catalogURL,search,searchStacPages,ndvi,biomassStock,carbonChange,pixelChanges}}
const api=createEngine();if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.DeltaXEngine=api;
})(globalThis);
