"""Prueba de integración: los motores de DeltaX, tal como están en main, leen por HTTPS los datos de las ocho ramas. Nada se copia a los motores ni se cambia su código.
Uso: consumo.py <clones deltax-*> <carpeta temporal> <python con timesfm> [<carpeta con catalogo.json y leer.py>] [<motores separados por coma>] -> salida/integracion_motores.json"""
import csv,io,json,os,subprocess,sys,tarfile,threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parents[1]; B,T,IA=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]; T.mkdir(exist_ok=True,parents=True); sys.path.insert(0,sys.argv[4] if len(sys.argv)>4 else str(B/'deltax-mrv/panama-dashboard-2027/consumo')); import leer
U=lambda r,a:next(x['url'] for x in leer.CAT['archivos'] if x['repositorio']==r and x['ruta']==a); H=leer.CAT['commits']; res=[]
def main(r,*p):   # copia limpia de main
    d=T/f'main-{r}'; d.mkdir(exist_ok=True); b=subprocess.run(['git','-C',str(B/f'deltax-{r}'),'archive','origin/main',*p],capture_output=True,check=True).stdout; tarfile.open(fileobj=io.BytesIO(b)).extractall(d,filter='data'); return d
COM=subprocess.run(['git','-C',str(B/'deltax-mrv'),'rev-parse','origin/main'],capture_output=True,text=True).stdout.strip()
sh=lambda r:subprocess.run(['git','-C',str(B/f'deltax-{r}'),'rev-parse','origin/main'],capture_output=True,text=True).stdout.strip()[:10]
def corre(a,cwd,env=None,t=280):
    p=subprocess.run(a,cwd=cwd,capture_output=True,text=True,timeout=t,env={**os.environ,'HF_HUB_DISABLE_XET':'1',**(env or {})}); 
    if p.returncode: raise RuntimeError(p.stderr[-900:])
    return p.stdout
def p(nombre,motor,repo):
    def d(f):
        try: ok,det=f()
        except Exception as e: ok,det=False,f'{type(e).__name__}: {str(e)[-700:]}'
        res.append({'prueba':nombre,'motor':motor,'main':sh(repo),'ok':bool(ok),'detalle':det}); return f
    return d
def mrv():
    d=main('mrv','shared','engine/DeltaX-Master-Geometries.json'); (d/'t.mjs').write_text(f"""import {{loadHistory,monthSeries}} from './shared/history.mjs';import {{readFileSync}} from 'node:fs';
const base='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/{COM}/data/',m=JSON.parse(readFileSync('engine/DeltaX-Master-Geometries.json')),o=[];
const f=async u=>{{const k=String(u).split('/data/')[1];for(let i=0;;i++)try{{return await fetch(base+k)}}catch(e){{if(i>3)throw e}}}};
for(const [id,c] of [...Object.entries(m.cooperatives),...Object.entries(m.additional_sites)]){{const r=JSON.parse(readFileSync('ids.json'))[id];if(!r)continue;const h=await loadHistory(id,c.sha256??r,f);if(!h){{o.push([id,0]);continue}}const s=monthSeries(h,'NDVI');o.push([id,s.length,s[0].month,s.at(-1).month,s.filter(x=>x.mean!=null).length])}}
console.log(JSON.stringify(o))""")
    (d/'ids.json').write_text(json.dumps({i:json.loads(subprocess.run(['git','-C',str(B/'deltax-mrv'),'show',f'origin/main:data/history/{i}.json'],capture_output=True).stdout)['geometry_sha256'] for i in {r['territorio'] for r in csv.DictReader(io.StringIO(leer.archivo('DeltaX-MRV','consumo/indices_mensuales.csv').decode()))}}))
    o=json.loads(corre(['node','--use-env-proxy','t.mjs'],d)); return len(o)==28 and all(q[1]>=83 and q[2]=='2020-01' and q[3]>='2026-11' for q in o),{'territorios':len(o),'meses_por_territorio':sorted({q[1] for q in o}),'primer_mes':o[0][2],'con_dato':sum(q[4] for q in o)}
def ai():
    d=main('ai','integrations','models'); (d/'t.py').write_text(f"""import json
from integrations.series_sources import retrieve
from models.forecasting.run import run
rows,src=retrieve([{{'uri':{U('DeltaX-MRV','consumo/indices_mensuales.csv')!r},'format':'csv'}}],required_columns=('territorio','mes','variable','valor'))
r=run(rows,territory='SV-01',source=src['source'],variable='NDVI',unit='1',start='2027-01',end='2027-06',models=['persistence','seasonal_naive','TimesFM 2.5','Chronos 3 tiny'],date_column='mes',value_column='valor',filters={{'territorio':'SV-01','variable':'NDVI'}})
w,ws=retrieve([{{'uri':{U('DeltaX-EarthEngine','datos/viento_san_carlos_dos.csv')!r},'format':'csv'}}],required_columns=('candidate_id','viento_simulado_m_s','tipo_de_dato'))
print('@@'+json.dumps([len(rows),src['sha256'],r['history'],r['results'],len(w),sorted({{x['tipo_de_dato'] for x in w}}),[x['candidate_id'] for x in w]]))""")
    n,sha,h,q,w,tp,ids=json.loads(corre([IA,'t.py'],d).split('@@')[1]); F=json.loads(__import__('gzip').decompress(__import__('base64').b64decode(json.loads(subprocess.run(['git','-C',str(B/'deltax-mrv'),'show','origin/main:engine/DeltaX-Master-Geometries.json'],capture_output=True).stdout)['cooperatives']['SV-05']['geometry_gzip'])))['features']; m={f['properties']['candidate_id'] for f in F}
    return all(v['status']=='executed' for v in q.values()) and h==['2020-01','2026-12'] and set(ids)==m and tp==['simulacion'],{'filas':n,'historia':h,'modelos':{k:(v['status'],v.get('error'),{a:round(b,3) for a,b in (v.get('monthly') or {}).items()}) for k,v in q.items()},'viento_filas':w,'parcelas_unidas_al_maestro':len(set(ids)&m)}
def met():
    d=main('meteorology','timesfm_forecast.py'); v=leer.serie('SV-07','T2M'); (d/'s.json').write_text(json.dumps(v)); o=json.loads(corre([IA,'timesfm_forecast.py','s.json','--horizon','7'],d).strip().split('\n')[-1]); return len(o['forecast'])==7,{'dias':len(v),'error_modelo':round(o['timesfm']['mae'],3),'error_repetir_ultimo_dia':round(o['persistence']['mae'],3),'pronostico_c':[round(x,1) for x in o['forecast']]}
def nr():
    d=main('naturalresources','streamflow_qc.py','trihydra_adapter.py'); r=leer.rio('SV-05','2026-06-01','2026-08-29'); (d/'r.json').write_text(json.dumps(r)); o=json.loads(corre([sys.executable,'streamflow_qc.py','r.json'],d))['results']; k=json.loads(corre([sys.executable,'-c',"import json;from trihydra_adapter import prepare_daily as p;q=p(json.load(open('r.json')));print(json.dumps([len(q),sum(v is not None for v in q.values())]))"],d)); return len(o)==90==k[0] and k[1]==90 and all(x['rain_mm'] is not None for x in o),{'dias':len(o),'dias_con_lluvia':sum(x['rain_mm'] is not None for x in o),'por_revisar':sum(x['assessment']=='review' for x in o),'trihydra_acepta':k[0]}
def si():
    m,f=leer.conectividad('movil'),leer.conectividad('fija'); d=main('socialimpact','connectivity/territory-evidence.json'); e=json.loads((d/'connectivity/territory-evidence.json').read_text()); return m['schema']==f['schema']==e['schema'] and set(m['territories'])==set(e['territories']) and len(m['territories'])==28,{'territorios':len(m['territories']),'mismos_que_main':True,'celdas_antes':sum(v['opencellid'].get('observed_cells',0) for v in e['territories'].values()),'celdas_ahora':sum(v['opencellid']['observed_cells'] for v in m['territories'].values()),'con_pruebas_movil':sum(v['ookla']['tiles']>0 for v in m['territories'].values()),'con_pruebas_fija':sum(v['ookla']['tiles']>0 for v in f['territories'].values())}
def js(r,mod,url,cols):
    d=main(r,mod); (d/'t.mjs').write_text(f"import {{parseCsv}} from './{mod}';const r=await fetch({url!r});const q=parseCsv(await r.text(),{json.dumps(cols)});console.log(JSON.stringify([q.length,q[0]]))"); n,x=json.loads(corre(['node','--use-env-proxy','t.mjs'],d)); return n>0 and all(c in x for c in cols),{'filas':n,'primera':x}
def cafe():
    # CoffeeProbability lee el historial de main sin cambiar nada
    d=main('coffeeprobability','central_archive.py'); n={}
    for i in('SV-05','SV-07','PA-PNM-01'): q=json.loads(corre([sys.executable,'-c',f"import json;from central_archive import published as p;r=[x for x in p('mrv','{i}') if x['indicator']=='EVI'];print(json.dumps([len(r),r[0]['month'],r[-1]['month'],max(x['value'] for x in r if x['value'] is not None)]))"],d)); n[i]=q
    return all(q[0]>=83 and q[1]=='2020-01' and q[3]<=1 for q in n.values()),n
E=[('Historial desde 2020 en el modelo de café','DeltaX-CoffeeProbability central_archive.py','coffeeprobability',cafe),('Historia satelital desde 2020 en el lector de MRV','DeltaX-MRV shared/history.mjs','mrv',mrv),('Índices y viento en el lector y los modelos de IA','DeltaX-AI integrations/series_sources.py y models/forecasting/run.py','ai',ai),('Clima diario en el pronóstico','DeltaX-Meteorology timesfm_forecast.py','meteorology',met),('Caudal y lluvia en el control de ríos','DeltaX-NaturalResources streamflow_qc.py y trihydra_adapter.py','naturalresources',nr),('Celdas móviles e internet en el formato de conectividad','DeltaX-SocialImpact connectivity/engine.py','socialimpact',si),('Camarón y tilapia en el lector de la terminal','DeltaX-FinancialIntelligence docs/terminal/csv.mjs','financialintelligence',lambda:js('financialintelligence','docs/terminal/csv.mjs',U('DeltaX-FinancialIntelligence','consumo/precio_pesca.csv'),['pais','partida','flujo','ano','valor_usd','peso_kg','usd_por_kg'])),('Especies en el lector de biodiversidad','DeltaX-NatureIntelligence modules/biodiversity/csv.mjs','natureintelligence',lambda:js('natureintelligence','modules/biodiversity/csv.mjs',U('DeltaX-NatureIntelligence','consumo/especies.csv'),['territorio','especie','registros']))]
SOLO=sys.argv[5].split(',') if len(sys.argv)>5 else None; E=[e for e in E if not SOLO or e[2] in SOLO]
with ThreadPoolExecutor(4) as x: list(x.map(lambda e:p(e[0],e[1],e[2])(e[3]),E))
res.sort(key=lambda r:[e[0] for e in E].index(r['prueba'])); (SOLO or (R.parent/'salida/integracion_motores.json').write_text(json.dumps({'commits_de_datos':H,'pruebas':res},ensure_ascii=False,indent=1))); [print('ok   ' if r['ok'] else 'FALLA',r['prueba'],'|',r['main'],'|',json.dumps(r['detalle'],ensure_ascii=False)[:620]) for r in res]; print(sum(r['ok'] for r in res),'de',len(res)); sys.exit(not all(r['ok'] for r in res))
