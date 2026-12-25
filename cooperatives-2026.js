"use strict";
(() => {
const $=id=>document.getElementById(id);
const months=Array.from({length:12},(_,i)=>"2026-"+String(i+1).padStart(2,"0"));
const monthNames=["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"];
const fields=["biomass_t","carbon_t","co2_stock_t","co2_change_t"];
const number=x=>typeof x==="number"&&Number.isFinite(x);
const fmt=x=>number(x)?x.toLocaleString("es-SV",{maximumFractionDigits:3}):"—";
const states={pending_boundary:"Delimitación pendiente",pending_processing:"Procesamiento pendiente",no_data:"Sin datos comprobados",error:"Error de procesamiento",partial:"Estimación parcial",estimated:"Estimación DeltaX"};
let data, records, map, parcelLayer, mapRevision=0, geometryPromise;
const geometryURL='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Geometries.json';
const svgNS="http://www.w3.org/2000/svg";
function svg(tag,attrs,text){const n=document.createElementNS(svgNS,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));if(text!==undefined)n.textContent=text;return n}
function valid(row,c){return row&&row.cooperative_id===c.id&&c.territory_id&&row.territory_id===c.territory_id&&row.territory_version&&row.model_version&&row.evidence_ref&&row.observation_dates&&number(row.measured_area_ha)&&row.measured_area_ha>0&&["estimated","partial"].includes(row.status)}
function lookup(c,m){const row=records.get(c.id+"|"+m);if(!row)return {cooperative_id:c.id,month:m,status:c.territory_id?"pending_processing":"pending_boundary"};if(fields.some(k=>number(row[k]))&&!valid(row,c))return {cooperative_id:c.id,month:m,status:"error"};return row}
function lineChart(a,b){const chart=$("coopChart");chart.replaceChildren();const series=[a,b].filter(Boolean);const values=series.flatMap(s=>s.map(r=>r.co2_stock_t).filter(number));if(!values.length){$("coopChartNote").textContent="Sin estimaciones de CO₂ almacenado publicadas para la selección; no se dibujan ceros.";return}
const min=Math.min(...values),max=Math.max(...values),span=max-min||1;const x=i=>55+i*47,y=v=>140-(v-min)/span*115;
chart.append(svg("line",{x1:48,y1:140,x2:585,y2:140,stroke:"#a8b9af"}));
monthNames.forEach((m,i)=>chart.append(svg("text",{x:x(i),y:158,"font-size":9,"text-anchor":"middle",fill:"#52685d"},m.slice(0,3))));
series.forEach((s,j)=>{let prev=null;const color=j?"#b07c23":"#278450";s.forEach((r,i)=>{if(!number(r.co2_stock_t)){prev=null;return}const p=[x(i),y(r.co2_stock_t)];if(prev)chart.append(svg("line",{x1:prev[0],y1:prev[1],x2:p[0],y2:p[1],stroke:color,"stroke-width":2}));chart.append(svg("circle",{cx:p[0],cy:p[1],r:4,fill:color}));prev=p})});$("coopChartNote").textContent="CO₂ almacenado: verde = seleccionada; dorado = comparación. Los períodos faltantes no se interpolan."}
async function geometryFor(c){
  geometryPromise ||= fetch(geometryURL,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("FTW HTTP "+r.status);return r.json()}).catch(e=>{geometryPromise=null;throw e});
  const master=await geometryPromise, rec=master.cooperatives[c.id];
  if(!rec||rec.status!=="validated"||rec.cooperative_id!==c.id||rec.target_ha!==c.reported_area_ha||rec.reference.lat!==c.reference.lat||rec.reference.lon!==c.reference.lon)throw Error("Geometría no vinculada al registro");
  const bytes=Uint8Array.from(atob(rec.geometry_gzip),x=>x.charCodeAt(0));
  const raw=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",raw)),x=>x.toString(16).padStart(2,"0")).join("");
  if(sha!==rec.sha256)throw Error("Integridad FTW incorrecta");
  const fc=JSON.parse(new TextDecoder().decode(raw));
  if(fc.type!=="FeatureCollection"||fc.features.length!==rec.parcel_count||fc.features.some(f=>!["Polygon","MultiPolygon"].includes(f.geometry?.type)))throw Error("Geometría FTW inválida");
  return {fc,rec};
}
async function renderMap(c){
  if(!window.L)return;
  const host=$("coopGeoMap"),rev=++mapRevision;
  if(!map){map=L.map(host).setView([13.7,-88.9],8);L.control.scale({imperial:false}).addTo(map)}
  if(parcelLayer){parcelLayer.remove();parcelLayer=null}
  host.dataset.geometryStatus="loading";host.dataset.cooperativeId=c.id;delete host.dataset.parcelCount;delete host.dataset.areaHa;
  try{
    const {fc,rec}=await geometryFor(c);if(rev!==mapRevision)return;
    parcelLayer=L.geoJSON(fc,{style:{color:"#278450",weight:1.5,fillOpacity:.28}}).addTo(map);
    map.fitBounds(parcelLayer.getBounds(),{padding:[12,12]});
    host.dataset.parcelCount=String(parcelLayer.getLayers().length);host.dataset.areaHa=String(rec.union_area_ha);
    host.dataset.geometryStatus="ready";host.setAttribute("aria-label",c.name+" — "+rec.parcel_count+" parcelas FTW; "+rec.union_area_ha+" hectáreas candidatas");
  }catch(e){if(rev!==mapRevision)return;host.dataset.geometryStatus="error";host.setAttribute("aria-label","Geometría FTW no disponible: "+e.message);map.setView([c.reference.lat,c.reference.lon],13)}
}
function selected(){const a=data.cooperatives.find(c=>c.id===$("coopSelect").value);const b=data.cooperatives.find(c=>c.id===$("coopCompare").value&&c.id!==a.id);return [a,b]}
function render(){const [a,b]=selected();if(!a)return;const series=months.map(m=>lookup(a,m));const comparison=b?months.map(m=>lookup(b,m)):null;
$("coopInfo").textContent=a.name+" · "+a.location+" · "+a.activity;
$("coopDetails").textContent=a.legal_name+" | Superficie histórica informada: "+(number(a.reported_area_ha)?fmt(a.reported_area_ha)+" ha (no delimitadas)":a.area_status==="not_applicable"?"No aplica superficie terrestre":"No informada")+" | "+(a.reference?"Referencia geográfica: "+a.reference.lat+", "+a.reference.lon+" ("+a.reference.scope+")":"Sin punto de referencia registrado")+" | "+(a.territory_id?"Territorio: "+a.territory_id:"Territorio productivo pendiente de delimitación");
$("coopSummary").textContent=series.filter(r=>number(r.co2_stock_t)).length+" de 12 meses con estimación de CO₂ almacenado.";
const body=$("coopMonths");body.replaceChildren();series.forEach((r,i)=>{const tr=document.createElement("tr");const status=(states[r.status]||r.status)+(i===11?" · diciembre en curso":"")+(r.evidence_ref?" · "+r.evidence_ref:"")+(r.observation_dates?" · fechas: "+r.observation_dates:"")+(r.uncertainty?" · incertidumbre: "+r.uncertainty:"");[monthNames[i],...fields.map(k=>fmt(r[k])),fmt(comparison?.[i]?.co2_stock_t),fmt(r.measured_area_ha),status].forEach(v=>{const td=document.createElement("td");td.textContent=v;tr.append(td)});body.append(tr)});lineChart(series,comparison);renderMap(a);
$("coopDownload").onclick=()=>{const escape=v=>'"'+String(v??"").replace(/"/g,'""')+'"';const keys=["cooperative_id","month","territory_id","territory_version","status",...fields,"measured_area_ha","model_version","evidence_ref","observation_dates","uncertainty"];const csv=[keys.join(","),...[...series,...(comparison||[])].map(r=>keys.map(k=>escape(r[k])).join(","))].join("\n");const u=URL.createObjectURL(new Blob(["\uFEFF"+csv],{type:"text/csv;charset=utf-8"}));const link=document.createElement("a");link.href=u;link.download=a.id+"-MRV-2026.csv";link.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}}
async function start(){const urls=["/api/cooperatives/2026","https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json"];for(const u of urls){try{const r=await fetch(u);if(!r.ok)continue;const payload=await r.json();const d=Array.isArray(payload)?{year:2026,cooperatives:payload.filter(c=>c.entity_type!=="monitoring_site"),results:[]}:payload;if(d.year===2026&&d.cooperatives?.length&&new Set(d.cooperatives.map(c=>c.id)).size===d.cooperatives.length&&Array.isArray(d.results)){data=d;break}}catch{}}if(!data){$("coopInfo").textContent="No se pudo cargar el padrón de cooperativas.";return}try{const geometry=await (geometryPromise ||= fetch(geometryURL,{cache:"no-cache"}).then(r=>{if(!r.ok)throw Error("FTW HTTP "+r.status);return r.json()}));data.cooperatives=data.cooperatives.map(c=>{const rec=geometry.cooperatives[c.id];if(!rec||rec.target_ha!==c.reported_area_ha||!rec.reference)throw Error("Referencia no vinculada: "+c.id);return {...c,reference:rec.reference}})}catch(e){$("coopInfo").textContent="No se pudo cargar el maestro de coordenadas: "+e.message;return}records=new Map(data.results.map(r=>[r.cooperative_id+"|"+r.month,r]));const a=$("coopSelect"),b=$("coopCompare");a.replaceChildren();data.cooperatives.forEach(c=>{a.append(new Option(c.name,c.id));b.append(new Option(c.name,c.id))});const requested=new URLSearchParams(location.search).get("cooperative");if(data.cooperatives.some(c=>c.id===requested))a.value=requested;else a.value="SV-05";a.disabled=b.disabled=$("coopDownload").disabled=false;a.onchange=()=>{if(b.value===a.value)b.value="";render()};b.onchange=render;render()}
start();
})();
