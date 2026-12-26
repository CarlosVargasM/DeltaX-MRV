import {loadTerritories} from '../shared/master-geometry.mjs';
import {indicators,loadHistory,loadBiomass,monthSeries,cellQuality,cellRecords} from '../shared/history.mjs';
const $=id=>document.getElementById(id),f=(x,d=4)=>Number.isFinite(x)?x.toLocaleString('es-CL',{maximumFractionDigits:d}):'—';
const colors={pass:'#278450',mixed:'#e3a346',missing:'#777f88'},charts={},cache=new Map();
let master,esa=null,archive=null,id='',indicator='NDVI',map,layer=null,request=0;
function el(tag,text){const a=document.createElement(tag);if(text!==undefined)a.textContent=text;return a}
function chart(name,labels,series,axes){charts[name]?.setOption({animation:false,textStyle:{color:'#bbcad6',fontSize:10},legend:{textStyle:{color:'#bbcad6',fontSize:9}},tooltip:{trigger:'axis'},grid:{left:58,right:48,top:30,bottom:28},xAxis:{type:'category',data:labels},yAxis:axes,series},true)}
for(const k of indicators){const b=el('button',k);b.dataset.key=k;b.onclick=()=>{indicator=k;render(false)};$('indicators').append(b)}

function trend(data){
  chart('trend',data.map(r=>r.month),[{name:indicator+' (mes completo)',type:'line',connectNulls:false,showSymbol:false,data:data.map(r=>r.status==='complete'?r.mean:null)},{name:'Cobertura área %',type:'bar',yAxisIndex:1,data:data.map(r=>({value:r.coverage===null?null:100*r.coverage,itemStyle:{color:r.status==='complete'?'#456e83':'#e7a85d'}}))}],[{type:'value',name:indicator,scale:true},{type:'value',name:'%',min:0,max:100}]);
  const missing=data.filter(r=>r.status!=='complete').length;
  $('focus').textContent=data.length?'Meses incompletos: '+missing+'. Su media se omite; no se imputan valores.':'La serie mensual de este territorio aún no está calculada con la geometría vigente.';
}
function biomass(){
  const t=esa?.territories?.[id],rows=(t?.years??[]).filter(r=>r.status==='calculated'),c=t?.change;
  chart('carbon',rows.map(r=>String(r.year)),[{name:'CO₂ almacenado estimado t',type:'bar',data:rows.map(r=>r.co2_t),itemStyle:{color:'#55bfa6'}}],{type:'value',name:'t CO₂'});
  $('carbonNote').textContent=rows.length?'Mapa ESA de ~100 m, estimación y no medición. '+rows.at(-1).year+': '+f(rows.at(-1).biomass_t_ha,1)+' ± '+f(rows.at(-1).biomass_sd_t_ha,1)+' t/ha de biomasa leñosa aérea.'+(c?' Cambio '+c.from+'–'+c.to+': '+f(c.biomass_t_ha,1)+' t/ha, '+(c.distinguishable?'mayor':'menor')+' que la incertidumbre del mapa.':'')+' Existencias almacenadas, no captura anual.':'Sin estimación publicada.';
}
function cells(fit){
  if(layer){map.removeLayer(layer);layer=null}
  $('cell').textContent='Seleccione una celda H3 para ver sus parcelas.';
  if(!map||!window.h3||!archive?.cells_month)return;
  layer=L.featureGroup(Object.keys(archive.cells).map(cell=>L.polygon(h3.cellToBoundary(cell),{color:colors[cellQuality(archive,cell,indicator)],weight:1,fillOpacity:.55}).on('click',()=>{
    $('cell').replaceChildren(el('b',cell+' · '+archive.cells_month),...cellRecords(archive,cell,indicator).map(r=>el('div','Parcela '+r.parcel.slice(0,8)+' · '+f(r.area,3)+' ha · '+(r.mean===null?'sin observación aceptada':indicator+' '+f(r.mean)+' · '+r.days+' días'))));
  }))).addTo(map);
  if(fit&&layer.getBounds().isValid())map.fitBounds(layer.getBounds(),{padding:[12,12]});
}
function render(fit=true){
  for(const b of $('indicators').children)b.classList.toggle('active',b.dataset.key===indicator);
  const row=master.rows.find(r=>r.id===id),data=archive?monthSeries(archive,indicator):[],complete=data.filter(r=>r.status==='complete'),latest=complete.at(-1);
  $('scope').textContent=row.name+' · geometría del maestro DeltaX'+(archive?' · calculado el '+archive.calculated_at:'');
  $('tiles').replaceChildren(...[['Parcelas',archive?.expected_parcels??'—'],['Meses completos',data.length?complete.length+'/'+data.length:'—'],['Último '+indicator+(latest?' ('+latest.month+')':''),f(latest?.mean)],['Cobertura de ese mes',latest?f(latest.coverage*100,1)+' %':'—']].map(([n,v])=>{const d=el('div',n);d.append(el('strong',String(v)));return d}));
  trend(data);biomass();cells(fit);
  $('mapNote').textContent=(archive?.cells_month?'Mes '+archive.cells_month+'. ':'')+'Verde: todas las parcelas de la celda con observación aceptada · ámbar: parte · gris: ninguna.';
  const t=el('table'),head=t.createTHead().insertRow();['Mes','Media aceptada','Área %','Escenas','Estado'].forEach(x=>head.append(el('th',x)));
  for(const r of data.slice().reverse()){const tr=t.insertRow(),ok=r.status==='complete';[r.month,ok?f(r.mean):'—',r.coverage===null?'—':f(r.coverage*100,1),r.scenes??'—',ok?'Completo':'Incompleto'].forEach(x=>tr.insertCell().textContent=x);if(!ok)tr.className='review'}
  $('history').replaceChildren(t);
}
async function open(next){
  const mine=++request;id=next;archive=null;$('status').textContent='Leyendo '+id+'…';render();
  try{
    const record=master.record(id),sha=esa?.territories?.[id]?.geometry_sha256??record.sha256;
    if(!cache.has(id))cache.set(id,loadHistory(id,sha));
    const found=await cache.get(id);if(mine!==request)return;archive=found;$('status').textContent='';render();
  }catch(e){cache.delete(id);if(mine===request)$('status').textContent='Serie no disponible: '+e.message}
}
if(window.L){map=L.map('map').setView([13.7,-88.5],8);L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'© OpenStreetMap'}).addTo(map);new ResizeObserver(()=>map.invalidateSize()).observe($('map'))}
if(window.echarts)for(const k of ['trend','carbon']){charts[k]=echarts.init($(k));new ResizeObserver(()=>charts[k].resize()).observe($(k))}
try{
  [master,esa]=await Promise.all([loadTerritories(),loadBiomass().catch(()=>null)]);
  const select=$('territory');select.replaceChildren(...master.rows.map(r=>new Option(r.name,r.id)));select.disabled=false;
  const wanted=new URLSearchParams(location.search).get('territory');if(master.rows.some(r=>r.id===wanted))select.value=wanted;
  select.onchange=()=>open(select.value);await open(select.value);
}catch(e){$('status').textContent='No se pudo leer el maestro: '+e.message}
