/* DeltaX: read-only parcel exhibition. No enrollment, marking or model writes. */
(function(root) {
  'use strict';
  const stages = [
    {at:0,title:'Territorio',sub:'Geometrías del maestro · candidatas FTW'},
    {at:7,title:'Lectura satelital',sub:'Observaciones aceptadas por control preliminar'},
    {at:15,title:'Una parcela de cerca',sub:'Ejemplo observado, no representativo del conjunto'},
    {at:24,title:'Carbono almacenado',sub:'Existencias estimadas · no créditos de carbono'}
  ];
  const duration = 34;
  const safeNum = (x,d=2) => typeof x==='number' && Number.isFinite(x) ? x.toLocaleString('es-CL',{minimumFractionDigits:d,maximumFractionDigits:d}) : '—';
  function summarize(features,record,area) {
    const entries=(features||[]).filter(f=>f&&['Polygon','MultiPolygon'].includes(f.geometry?.type)).map(f=>({f,r:record(f)||{}}));
    const accepted=entries.filter(e=>typeof e.r.value==='number'&&Number.isFinite(e.r.value));
    return {total:entries.length,accepted:accepted.length,area:typeof area==='number'&&Number.isFinite(area)?area:null,focus:(accepted[0]||entries[0]||null)};
  }
  function stageAt(t){let k=0; for(let i=1;i<stages.length;i++)if(t>=stages[i].at)k=i; return k}
  if(typeof module==='object'&&module.exports)module.exports={summarize,stageAt,safeNum,stages,duration};
  if(!root?.document)return;
  root.createDXParcelExhibit=function({map,L,record,indicator,statusText,onEnter,onExit}) {
    const doc=root.document,$=id=>doc.getElementById(id);
    let snapshot=null,active=false,paused=false,t=0,last=0,frame=0,stage=-1,focusLayer=null,kind=null,originalView=null,width=0;
    const reduce=root.matchMedia('(prefers-reduced-motion: reduce)');
    const hud=$('dx-exhibit-hud'),cards=$('dx-exhibit-cards'),note=$('dx-exhibit-note'),progress=$('dx-exhibit-progress'),play=$('dx-exhibit-play'),launcher=$('dx-exhibit-start');
    const valid=()=>Boolean(snapshot?.collection?.features?.length);
    const clearFocus=()=>{if(focusLayer){map.removeLayer(focusLayer);focusLayer=null}};
    const fly=b=>{if(!b?.isValid())return;map.stop();if(reduce.matches){map.fitBounds(b,{padding:[24,24],maxZoom:17,animate:false})}else{map.flyToBounds(b,{padding:[30,30],maxZoom:17,duration:1.9,easeLinearity:.24})}};
    function allBounds(){try{return L.geoJSON(snapshot.collection).getBounds()}catch{return null}}
    function showFocus(f){clearFocus();if(!f)return null;try{focusLayer=L.geoJSON(f,{interactive:false,style:{color:'#f7d98d',weight:3,opacity:1,fillColor:'#f7d98d',fillOpacity:.11,className:'dx-exhibit-outline'}}).addTo(map);return focusLayer.getBounds()}catch{return null}}
    function card(label,value,caption='') {
      const e=doc.createElement('article');e.className='dx-exhibit-card';
      const a=doc.createElement('span');a.textContent=label;
      const b=doc.createElement('strong');b.textContent=value;
      e.append(a,b);
      if(caption){const c=doc.createElement('small');c.textContent=caption;e.append(c)}
      return e;
    }
    function render(k){
      stage=k;const s=stages[k],summary=summarize(snapshot.collection.features,record,snapshot.collection.metadata?.union_area_ha);
      $('dx-exhibit-stage').textContent=s.title;
      $('dx-exhibit-subtitle').textContent=s.sub;
      $('dx-exhibit-step').textContent=(k+1)+' / '+stages.length;
      cards.replaceChildren();
      note.textContent='';
      if(k===0){
        clearFocus();fly(allBounds());
        cards.append(card('Parcelas candidatas',String(summary.total),'Polígonos del maestro; no deslindes legales'),card('Área de unión',safeNum(summary.area)+' ha','Superficie de las geometrías publicadas'));
        note.textContent='Este mapa representa las geometrías candidatas publicadas por DeltaX; no acredita propiedad ni identifica todos los cafetales.';
      } else if(k===1) {
        clearFocus();fly(allBounds());
        cards.append(card('Indicador activo',indicator(),snapshot.month?'Último mes completo: '+snapshot.month:'Serie mensual no publicada'),card('Resultados aceptados',String(summary.accepted)+' / '+summary.total,'Control preliminar de cobertura y calidad'));
        note.textContent='DeltaX muestra únicamente el resultado aceptado por el motor. Las observaciones ausentes se conservan sin dato.';
      } else if(k===2) {
        const e=summary.focus;if(e){const f=e.f,p=f.properties||{},r=e.r;fly(showFocus(f));
          cards.append(card('Parcela candidata',String(p.selection_order??f.id??'—'),'ID: '+String(f.id??'—')),card('Superficie',safeNum(p.computed_area_ha,4)+' ha','Área calculada de la geometría'),card(indicator(),safeNum(r.value,4),statusText(r.quality)),card('Fecha de observación',r.date||'—','Fuente: serie Sentinel-2 publicada'));
          note.textContent='Foco visual sobre la primera parcela con resultado aceptado, si existe. No la marca ni la registra para monitoreo.';
        }else{clearFocus();cards.append(card('Observación','—','No hay una geometría candidata disponible.'));note.textContent='No se fabrican polígonos ni cifras.';}
      } else {
        clearFocus();fly(allBounds());const y=snapshot.biomass;
        cards.append(card('Biomasa leñosa aérea',y?safeNum(y.biomass_t_ha,2)+' t/ha':'—',y?'ESA CCI Biomass · '+y.year:'Sin estimación publicada'),card('CO₂ almacenado',y?safeNum(y.co2_t,2)+' t':'—',y?'Estimación espacial del stock, no captura anual':'Sin estimación publicada'));
        note.textContent='La resolución de ESA CCI Biomass es aproximadamente 100 m. No corresponde a una medición individual de planta ni a créditos emitidos.';
      }
      cards.dataset.stage=String(k);
      if(!reduce.matches&&typeof cards.animate==='function')cards.animate([{opacity:.25,transform:'translateY(9px)'},{opacity:1,transform:'translateY(0)'}],{duration:460,easing:'ease-out'});
    }
    function advance(now) {
      if(!active||paused)return;
      if(!last)last=now;t+=Math.min(0.25,(now-last)/1000);last=now;
      if(t>=duration){t=0;stage=-1}
      const n=stageAt(t);if(n!==stage)render(n);
      progress.value=t;
      frame=root.requestAnimationFrame(advance);
    }
    function resize(){if(!active)return;map.invalidateSize({pan:false});const w=$('map').clientWidth;if(w!==width){width=w;stage=-1;}}
    function start() {
      if(active||!valid())return;
      originalView={center:map.getCenter(),zoom:map.getZoom()};onEnter?.();active=true;paused=false;t=0;last=0;stage=-1;
      $('dx-exhibit-territory').textContent=snapshot.name+' · '+snapshot.id;
      doc.body.classList.add('dx-exhibit-mode');hud.removeAttribute('hidden');$('dx-exhibit-sidebar').removeAttribute('hidden');$('dx-exhibit-footer').removeAttribute('hidden');
      play.textContent='Pausar';progress.max=duration;progress.value=0;
      root.requestAnimationFrame(()=>{if(!active)return;map.invalidateSize({pan:false});width=$('map').clientWidth;render(0);frame=root.requestAnimationFrame(advance)});
    }
    function pause(){if(!active)return;paused=!paused;play.textContent=paused?'Continuar':'Pausar';if(paused){root.cancelAnimationFrame(frame);map.stop()}else{last=0;frame=root.requestAnimationFrame(advance)}}
    function exit(){
      if(!active)return;active=false;paused=false;root.cancelAnimationFrame(frame);map.stop();clearFocus();
      doc.body.classList.remove('dx-exhibit-mode');onExit?.();hud.hidden=true;$('dx-exhibit-sidebar').hidden=true;$('dx-exhibit-footer').hidden=true;stage=-1;
      if(doc.fullscreenElement===doc.documentElement)doc.exitFullscreen?.().catch(()=>{});
      root.requestAnimationFrame(()=>{map.invalidateSize({pan:false});if(originalView)map.setView(originalView.center,originalView.zoom,{animate:false});launcher.focus({preventScroll:true})});
    }
    launcher.addEventListener('click',start);
    play.addEventListener('click',pause);
    $('dx-exhibit-exit').addEventListener('click',exit);
    $('dx-exhibit-full').addEventListener('click',()=>{if(doc.fullscreenElement)doc.exitFullscreen?.().catch(()=>{});else doc.documentElement.requestFullscreen?.().catch(()=>{})});
    $('dx-exhibit-restart').addEventListener('click',()=>{if(active){map.stop();t=0;last=0;stage=-1;render(0);progress.value=0}});
    doc.addEventListener('keydown',e=>{if(active&&e.key==='Escape')exit()});
    root.addEventListener('resize',resize);
    return {
      setTerritory(next){if(active)exit();snapshot=next;launcher.disabled=!valid();
        if(valid()&&new URLSearchParams(root.location.search).get('exhibit')==='1'&&next.id===new URLSearchParams(root.location.search).get('territory'))start();
      },
      stop:exit
    };
  };
})(typeof window==='object'?window:undefined);
