// Two satellite scopes of a cooperative, always apart: the parcels (agricultural indicator) and the whole declared area (circle).
// Canonical copy: DeltaX-MRV/shared/territorio-completo.mjs. The consumers keep an identical file
// (python shared/sync_adapter.py --check). Change it there first, then synchronise.
// The indices of each scope average different pixels: they are never added, subtracted or replaced. No CO2 is read or calculated here.
const MAIN='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/';
export const CIRCLES_URL=MAIN+'panama-dashboard-2027/datos/cientificos/indicadores_circulos.csv',PARCELS_URL=MAIN+'data/history/';
export const INDICES=['NDVI','EVI','SAVI','NDRE','NDMI','NBR'];
const COVER={'vegetación_pct':'vegetation_pct','suelo_sin_vegetación_pct':'bare_pct','agua_pct':'water_pct'},SCOPE='territorio completo';
const COLUMNS=['territorio','mes','ambito','variable','valor','unidad','superficie_ha','pixeles_usados','fechas','estado'];
const number=v=>v===''||v==null||!Number.isFinite(Number(v))?null:Number(v);
const tables=new Map();
async function circles(fetcher){
  const r=await fetcher(CIRCLES_URL);if(!r.ok)throw Error('HTTP '+r.status);
  const [head,...lines]=(await r.text()).trim().split('\n').map(l=>l.replace(/\r$/,'').split(','));
  if(head.join()!==COLUMNS.join())throw Error('Tabla territorial no reconocida');
  return lines.map(l=>Object.fromEntries(COLUMNS.map((c,i)=>[c,l[i]])));
}
// Months of the whole territory. A month without a clear image keeps null values and its reason.
export function circleMonths(rows,id){
  const months=new Map();let area=null;
  for(const r of rows){
    if(r.territorio!==id)continue;
    if(r.ambito!==SCOPE)throw Error('Ámbito mezclado');
    if(!months.has(r.mes))months.set(r.mes,{month:r.mes,indices:{},cover:{},dates:0,state:null});
    const m=months.get(r.mes);area=number(r.superficie_ha);
    if(COVER[r.variable]){m.cover[COVER[r.variable]]=number(r.valor);m.dates=number(r.fechas);m.state=r.estado}
    else if(INDICES.includes(r.variable))m.indices[r.variable]=number(r.valor);
  }
  return {area_ha:area,months:[...months.values()].sort((a,b)=>a.month.localeCompare(b.month))};
}
export function parcelMonths(archive,id){
  if(archive?.schema!=='deltax.monthly-history/1'||archive.territory!==id)throw Error('Serie de parcelas no reconocida');
  return {area_ha:number(archive.area_ha),months:archive.monthly.map(m=>({month:m.month,indices:Object.fromEntries(INDICES.map(k=>[k,number(m.totals?.[k]?.area_weighted_mean)])),state:m.status})).sort((a,b)=>a.month.localeCompare(b.month))};
}
export async function loadScopes(id,fetcher=fetch){
  const one=async f=>{try{return await f()}catch(e){return {error:e.message,months:[]}}};
  const whole=one(async()=>{if(!tables.has(fetcher))tables.set(fetcher,circles(fetcher));try{return circleMonths(await tables.get(fetcher),id)}catch(e){tables.delete(fetcher);throw e}});
  const plots=one(async()=>{const r=await fetcher(PARCELS_URL+encodeURIComponent(id)+'.json');if(r.status===404)return {area_ha:null,months:[]};if(!r.ok)throw Error('HTTP '+r.status);return parcelMonths(await r.json(),id)});
  const [territory,parcels]=await Promise.all([whole,plots]);
  return Object.freeze({id,
    parcels:{scope:'parcels',use:'agricultural indicator',pixels:'vegetation and bare soil',...parcels},
    territory:{scope:'whole territory',use:'declared area, every land use',pixels:'vegetation only in the indices',...territory}});
}
const filled=m=>Object.values(m.indices).some(v=>v!==null);
export const latest=scope=>scope.months.findLast(filled)??null;
// The parcels publish finished months only, so the last month with both scopes is the one to open with.
export function commonMonth(data){
  const t=new Set(data.territory.months.filter(filled).map(m=>m.month));
  return data.parcels.months.findLast(m=>filled(m)&&t.has(m.month))?.month??(latest(data.territory)??latest(data.parcels))?.month??null;
}
const fmt=(v,d)=>v===null||v===undefined?'—':v.toLocaleString('es-CL',{minimumFractionDigits:d,maximumFractionDigits:d});
export function render(box,name,data,month){
  const doc=box.ownerDocument,make=(t,s)=>{const e=doc.createElement(t);if(s!==undefined)e.textContent=s;return e};
  const months=[...new Set([...data.territory.months,...data.parcels.months.filter(p=>!data.territory.months.length||p.month>=data.territory.months[0].month)].map(m=>m.month))].sort().reverse();
  const chosen=months.includes(month)?month:commonMonth(data),finished=data.parcels.months.at(-1)?.month;
  const label=make('label','Mes / Month '),select=make('select');
  for(const m of months){const o=make('option',m);o.value=m;select.append(o)}
  select.value=chosen??'';select.onchange=()=>render(box,name,data,select.value);label.append(select);
  const part=(title,scope,note,cover)=>{
    const s=make('div'),m=scope.months.find(x=>x.month===chosen),t=make('table'),row=(a,b)=>{const r=t.insertRow();r.insertCell().textContent=a;r.insertCell().textContent=b};
    s.style.cssText='flex:1 1 240px;min-width:0';s.dataset.scope=scope.scope;s.append(make('strong',title));
    if(scope.error)s.append(make('p','No disponible / Unavailable: '+scope.error));
    else if(!scope.months.length)s.append(make('p','Sin serie publicada / No published series'));
    else if(!m)s.append(make('p','Sin este mes / Month not available'));
    else{
      if(cover)for(const [k,n] of [['vegetation_pct','Vegetación / Vegetation'],['bare_pct','Sin vegetación / Bare'],['water_pct','Agua / Water']])row(n,m.cover[k]===null?'—':fmt(m.cover[k],1)+' %');
      for(const k of INDICES)row(k,fmt(m.indices[k],2));
      s.append(t);if(m.state==='nubes')s.append(make('p','Mes sin imagen despejada / No clear image'));else if(cover&&finished&&m.month>finished)s.append(make('p','Mes aún incompleto / Month not finished yet'));
    }
    s.append(make('small',note));return s;
  };
  const both=make('div');both.style.cssText='display:flex;flex-wrap:wrap;gap:16px;margin-top:6px';
  both.append(part('Parcelas / Parcels',data.parcels,'Indicador agrícola: vegetación y suelo desnudo.',false),part('Territorio completo / Whole territory',data.territory,'Toda la superficie declarada. Índices: solo vegetación.',true));
  box.replaceChildren(make('div',name),label,both,make('small','Son dos ámbitos distintos: no se suman ni se restan. / Two separate scopes: never added or subtracted.'));
}
// Closed panel below an application control; nothing is downloaded until it is opened.
export function panel(anchor,fetcher=fetch,target=globalThis){
  const doc=anchor.ownerDocument,details=doc.createElement('details'),summary=doc.createElement('summary'),box=doc.createElement('div');let turn=0,active=null;
  details.id='dx-territorio';details.hidden=true;details.style.cssText='flex-basis:100%;font-size:12px;line-height:1.5';summary.style.cursor='pointer';
  summary.textContent='Parcelas y territorio completo / Parcels and whole territory';box.style.cssText='max-height:45vh;overflow:auto;padding-top:6px';
  details.append(summary,box);anchor.append(details);
  async function show(){
    const c=active,mine=++turn;if(!c||!details.open)return;
    box.textContent='Cargando / Loading…';const data=await loadScopes(c.id,fetcher);if(mine!==turn)return;
    render(box,c.label,data);target.dispatchEvent(new CustomEvent('deltax:scopes',{detail:data}));
  }
  details.addEventListener('toggle',show);
  return {set(context){active=context;turn++;box.replaceChildren();details.hidden=!context;return show()}};
}
export function mount(doc=document,fetcher=fetch,target=globalThis){
  const anchor=doc.querySelector('[data-dx-cooperative]');if(!anchor)return;
  anchor.style.flexDirection='row';  // some applications stack their sections in columns
  const scopes=panel(anchor,fetcher,target);target.addEventListener('deltax:cooperative',({detail})=>scopes.set(detail));
}
if(typeof document!=='undefined')mount();
