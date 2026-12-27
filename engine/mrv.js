/* DeltaX MRV core: not a credit certification engine. */
(function(root){'use strict';
function createEngine(){
const R=6371008.8,rad=x=>x*Math.PI/180,finite=x=>typeof x==="number"&&Number.isFinite(x);
function ring(p){if(p.length<4||p.some(a=>!Array.isArray(a)||a.length!==2||!a.every(finite)||Math.abs(a[0])>180||Math.abs(a[1])>90))throw Error("Vértices inválidos");if(p[0].join()!==p.at(-1).join())throw Error("Anillo no cerrado");const x=p.map(a=>a[0]),y=p.map(a=>a[1]),bbox=[Math.min(...x),Math.min(...y),Math.max(...x),Math.max(...y)];if(bbox[2]-bbox[0]>=180)throw Error("Cruce antimeridiano no soportado");
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),on=(a,b,c)=>Math.abs(cross(a,b,c))<1e-12&&c[0]>=Math.min(a[0],b[0])-1e-12&&c[0]<=Math.max(a[0],b[0])+1e-12&&c[1]>=Math.min(a[1],b[1])-1e-12&&c[1]<=Math.max(a[1],b[1])+1e-12;
for(let i=0;i<p.length-1;i++){if(p[i].join()===p[i+1].join())throw Error("Vértice duplicado");for(let j=i+2;j<p.length-1;j++){if(i===0&&j===p.length-2)continue;const [a,b,c,d]=[p[i],p[i+1],p[j],p[j+1]];if(cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0||on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b))throw Error("Autointersección")}}
let area=0;for(let i=0;i<p.length-1;i++)area+=rad(p[i+1][0]-p[i][0])*(Math.sin(rad(p[i][1]))+Math.sin(rad(p[i+1][1])));const hectares=Math.abs(area)*R*R/2/10000;if(!finite(hectares)||hectares<=0)throw Error("Área inválida");return{bbox,hectares}}
function polygon(g){
if(g?.type==="Feature")g=g.geometry;
const polys=g?.type==="Polygon"?[g.coordinates]:g?.type==="MultiPolygon"?g.coordinates:null;
if(!Array.isArray(polys)||!polys.length)throw Error("Se requiere Polygon o MultiPolygon GeoJSON WGS84");
let hectares=0,bbox=[Infinity,Infinity,-Infinity,-Infinity];
for(const p of polys){
if(!Array.isArray(p)||!p.length)throw Error("Polígono vacío");
const outer=ring(p[0]);let area=outer.hectares;
for(const hole of p.slice(1)){const h=ring(hole);if(h.bbox[0]<outer.bbox[0]||h.bbox[1]<outer.bbox[1]||h.bbox[2]>outer.bbox[2]||h.bbox[3]>outer.bbox[3])throw Error("Hueco fuera del polígono");area-=h.hectares}
if(area<=0)throw Error("Área inválida");hectares+=area;
bbox=[Math.min(bbox[0],outer.bbox[0]),Math.min(bbox[1],outer.bbox[1]),Math.max(bbox[2],outer.bbox[2]),Math.max(bbox[3],outer.bbox[3])];
}
if(bbox[2]-bbox[0]>=180)throw Error("Cruce antimeridiano no soportado");
return{geometry:g,bbox,hectares}}

function fromBounds(b){if(!Array.isArray(b)||b.length!==4||!b.every(finite)||b[0]>=b[2]||b[1]>=b[3])throw Error("Bounding box inválido");return polygon({type:"Polygon",coordinates:[[[b[0],b[1]],[b[2],b[1]],[b[2],b[3]],[b[0],b[3]],[b[0],b[1]]]]})}
function period(s,e){for(const d of [s,e])if(!/^\d{4}-\d{2}-\d{2}$/.test(d)||!Number.isFinite(Date.parse(d))||new Date(d).toISOString().slice(0,10)!==d)throw Error("Fecha inválida");if(s>e)throw Error("Fechas invertidas");return[s+"T00:00:00Z",e+"T23:59:59Z"]}
function query(base,p){return base+"?"+Object.entries(p).map(([k,v])=>encodeURIComponent(k)+"="+encodeURIComponent(v)).join("&")}
function catalogURL(source,area,start,end,{limit=30,cloud=100,gediVersion="003"}={}){const a=polygon(area.geometry??area),t=period(start,end);if(!Number.isInteger(limit)||limit<1||limit>100)throw Error("Límite inválido");if(source==="sentinel2"){if(!finite(cloud)||cloud<0||cloud>100)throw Error("Nubosidad inválida");return query("https://stac.dataspace.copernicus.eu/v1/search",{collections:"sentinel-2-l2a",intersects:JSON.stringify(a.geometry),datetime:t.join("/"),limit,"filter-lang":"cql2-text",filter:"eo:cloud_cover <= "+cloud})}if(["GEDI02_A","GEDI02_B"].includes(source)){if(!["002","003"].includes(gediVersion))throw Error("Versión GEDI inválida");return query("https://cmr.earthdata.nasa.gov/search/granules.json",{short_name:source,version:gediVersion,bounding_box:a.bbox.join(","),temporal:t.join(","),page_size:limit})}throw Error("Fuente no soportada")}
async function search(source,area,start,end,options={},fetcher=fetch){
const url=catalogURL(source,area,start,end,options),records=[],seen=new Set(),visited=new Set(),pages=[];
let next=url,init={},page=1;
while(next){
const key=next+JSON.stringify(init);if(visited.has(key))throw Error("Repeated catalog page");visited.add(key);
const r=await fetcher(next,init);if(!r.ok)throw Error(source+" HTTP "+r.status);
const raw=await r.json(),entries=source==="sentinel2"?raw.features:raw.feed?.entry;
if(!Array.isArray(entries))throw Error("Respuesta no reconocida");pages.push(raw);
for(const x of entries){if(seen.has(x.id))continue;seen.add(x.id);records.push(source==="sentinel2"?{id:x.id,date:x.properties?.datetime??null,cloud:x.properties?.["eo:cloud_cover"]??null,assets:x.assets??{}}:{id:x.id,date:x.time_start??null,links:x.links??[]})}
if(source==="sentinel2"){const link=raw.links?.find(x=>x.rel==="next");next=link?new URL(link.href,next).href:null;init=link?.method?.toUpperCase()==="POST"?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(link.body??{})}:{}}
else{const size=options.limit??30;if(entries.length<size){next=null}else{page++;const u=new URL(url);u.searchParams.set("page_num",String(page));next=u.href}}
}
return{source,url,retrieved_at:new Date().toISOString(),type:"catalog_metadata_not_measurement",records,raw:pages[0],pages}}

function ndvi(red,nir,mask=null){if(!red||!nir||red.length!==nir.length||mask&&mask.length!==red.length)throw Error("Bandas desalineadas");let valid=0,sum=0,min=Infinity,max=-Infinity;const values=Array.from(red,(r,i)=>{const n=nir[i];if(mask&&!mask[i]||!finite(r)||!finite(n)||r<0||n<0||n+r===0)return null;const v=(n-r)/(n+r);valid++;sum+=v;min=Math.min(min,v);max=Math.max(max,v);return v});return{values,valid,total:red.length,mean:valid?sum/valid:null,min:valid?min:null,max:valid?max:null}}
function biomassStock({densityMgHa,areaHa,carbonFraction}){if(![densityMgHa,areaHa,carbonFraction].every(finite)||densityMgHa<0||areaHa<=0||carbonFraction<=0||carbonFraction>1)throw Error("Parámetros inválidos");return{type:"aboveground_carbon_stock_not_credits",biomassMg:densityMgHa*areaHa,carbonMg:densityMgHa*areaHa*carbonFraction,co2eMg:densityMgHa*areaHa*carbonFraction*44/12}}
function carbonChange({biomassMg,changeFactor}){if(!finite(biomassMg)||biomassMg<0)throw Error("Biomasa inicial inválida");if(changeFactor===null||changeFactor===undefined)return{biomassMg:null,carbonMg:null,co2eMg:null,incrementBiomassMg:null,incrementCo2eMg:null};if(!finite(changeFactor))throw Error("Variación inválida");if(changeFactor < -1)throw Error("Variación inferior a pérdida total de biomasa");const incrementBiomassMg=biomassMg*changeFactor,b=biomassMg+incrementBiomassMg;return{biomassMg:b,carbonMg:b*.47,co2eMg:b*.47*44/12,incrementBiomassMg,incrementCo2eMg:incrementBiomassMg*.47*44/12}}
function pixelChanges(current,historical){return Object.fromEntries(["NDVI","EVI","SAVI","NDRE","NDMI","NBR"].map(k=>[k,finite(current?.[k])&&finite(historical?.[k])?current[k]-historical[k]:null]))}
return{polygon,fromBounds,period,catalogURL,search,ndvi,biomassStock,carbonChange,pixelChanges}}
const api=createEngine();if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.DeltaXEngine=api;
})(globalThis);
