// Territory selector of the parcel viewer: parcels come from the master, indicators from its published series.
import {loadTerritories} from '../shared/master-geometry.mjs';
import {indicators,loadBiomass,loadHistory,parcelValues} from '../shared/history.mjs';
const select=document.getElementById('territory'),status=document.getElementById('discoveryStatus');
let master,esa,request=0;
function lastMonth(archive){
  if(!archive?.cells_month)return null;
  const parcels=new Map();
  for(const n of indicators)for(const [id,v] of parcelValues(archive,n))parcels.set(id,{...parcels.get(id),[n+'_mean']:v.mean,[n+'_quality']:v.mean===null?'insufficient':'passes_coverage_screen',[n+'_date']:archive.cells_month});
  return {month:archive.cells_month,area_ha:archive.area_ha,cells:archive.cells,parcels};
}
async function open(id,chosen){
  const mine=++request,row=master.rows.find(r=>r.id===id);status.textContent='Leyendo parcelas de '+row.name+'…';
  try{
    const biomass=esa?.territories?.[id],sha=biomass?.geometry_sha256??master.record(id).sha256;
    const [polygons,archive]=await Promise.all([master.polygons(id),loadHistory(id,sha).catch(()=>null)]);
    if(mine===request)showTerritory(polygons,row.name,chosen,lastMonth(archive),biomass);
  }catch(e){if(mine===request)status.textContent='Geometría no disponible: '+e.message}
}
try{
  [master,esa]=await Promise.all([loadTerritories(),loadBiomass().catch(()=>null)]);
  select.replaceChildren(...master.rows.map(r=>new Option(r.name,r.id)));select.disabled=false;
  const wanted=new URLSearchParams(location.search).get('territory');if(master.rows.some(r=>r.id===wanted))select.value=wanted;
  select.onchange=()=>open(select.value,true);await open(select.value,false);
}catch(e){select.replaceChildren(new Option('Maestro no disponible',''));status.textContent='No se pudo leer el maestro: '+e.message}
