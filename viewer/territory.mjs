// Territory selector of the parcel viewer: parcels come from the master geometries.
import {loadTerritories} from '../shared/master-geometry.mjs';
const select=document.getElementById('territory'),status=document.getElementById('discoveryStatus');
let master,request=0;
async function open(id,chosen){
  const mine=++request,row=master.rows.find(r=>r.id===id);status.textContent='Leyendo parcelas de '+row.name+'…';
  try{const polygons=await master.polygons(id);await demoReady;if(mine===request)showTerritory(polygons,row.name,chosen)}
  catch(e){if(mine===request)status.textContent='Geometría no disponible: '+e.message}
}
try{
  master=await loadTerritories();
  select.replaceChildren(...master.rows.map(r=>new Option(r.name,r.id)));select.disabled=false;
  const wanted=new URLSearchParams(location.search).get('territory');if(master.rows.some(r=>r.id===wanted))select.value=wanted;
  select.onchange=()=>open(select.value,true);await open(select.value,false);
}catch(e){select.replaceChildren(new Option('Maestro no disponible',''));status.textContent='No se pudo leer el maestro: '+e.message}
