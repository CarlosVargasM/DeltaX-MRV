// Territory selector of the main page: names, areas and polygons come from the masters.
import {bounds,latestStock,loadTerritories} from './shared/master-geometry.mjs';
import {panel} from './shared/territorio-completo.mjs';
const $=id=>document.getElementById(id),f=(x,n=2)=>Number.isFinite(x)?x.toLocaleString('es-CL',{maximumFractionDigits:n}):'—';
let master,layer,request=0;
const scopes=panel($('territoryStock').parentElement);
async function select(id){
  const mine=++request,row=master.rows.find(r=>r.id===id);
  if(layer){layer.remove();layer=null}$('territoryStock').textContent='';
  scopes.set(row?{id:row.id,label:row.name}:null);if(!row){$('territoryInfo').textContent='';return}
  const record=master.record(id),area=record?.union_area_ha??record?.area_ha;
  $('territoryInfo').textContent=[row.name,row.location,'superficie registrada: '+(row.reported_area_ha==null?'sin dato':f(row.reported_area_ha)+' ha'),'geometría del maestro: '+(area==null?'área no publicada':f(area)+' ha')].filter(Boolean).join(' · ');
  try{
    const polygons=await master.polygons(id);if(mine!==request)return;
    ['west','south','east','north'].forEach((k,i)=>$(k).value=bounds(polygons)[i].toFixed(6));
    showArea();if(map)layer=L.geoJSON(polygons,{style:{color:'#278450',weight:1,fillOpacity:.3}}).addTo(map);
    msg(row.name+': '+polygons.features.length+' polígono(s). Pulsa Consultar Copernicus para buscar escenas.');
  }catch(e){if(mine===request)msg('Geometría no disponible: '+e.message)}
  try{
    const m=await latestStock(id,record);if(mine!==request)return;
    $('territoryStock').textContent=m?`Estimación exploratoria de ${m.month}${m.partial?' (mes parcial)':''}: biomasa ${f(m.biomass_t)} t · CO₂ almacenado ${f(m.co2_t)} t (${f(m.co2_t_ha)} t/ha) sobre ${f(m.area_valid_ha)} ha con dato válido. Existencias modeladas, no captura ni medición de campo. `:'La estimación publicada corresponde a una geometría anterior; está pendiente de recalcular. ';
    const a=document.createElement('a');a.href='https://carlosvargasm.github.io/DeltaX-EarthEngine/?territory='+encodeURIComponent(id);a.textContent='Serie mensual';$('territoryStock').append(a);
  }catch(e){if(mine===request)$('territoryStock').textContent='Estimación mensual no disponible: '+e.message}
}
try{
  master=await loadTerritories();
  $('territory').replaceChildren(...master.rows.map(r=>new Option(r.name,r.id)));$('territory').disabled=false;
  const wanted=new URLSearchParams(location.search).get('territory');if(master.rows.some(r=>r.id===wanted))$('territory').value=wanted;
  $('territory').onchange=()=>select($('territory').value);await select($('territory').value);
}catch(e){$('territory').replaceChildren(new Option('Maestro no disponible',''));$('territoryInfo').textContent='No se pudo leer el maestro: '+e.message}
