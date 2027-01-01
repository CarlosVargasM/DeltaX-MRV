"""Trazabilidad de la historia Sentinel-2 hasta la fuente: cada imagen usada existe hoy en el archivo público y una muestra al azar se recalcula desde las bandas originales.
Uso: certifica_fuente.py <carpeta s2> <caché> -> salida/integridad_fuente.json"""
import csv,json,random,sys,gzip
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from evi_revision import H,O,item,pixeles
N=120; random.seed(20270101); s=requests.Session(); s.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=48,max_retries=3))
I={}
for r in csv.DictReader(open(O/'integridad_historica_archivos.csv')): I[r['territorio'],r['mes']]=int(r['observaciones'])
IT={}
for f in (H/'cat').glob('*.json'):
    j=json.loads(f.read_text())
    for i in(j if isinstance(j,list) else [j]): IT[i['id']]=i
US=json.loads((O/'integridad_imagenes.json').read_text())
def existe(x):
    a=IT[x]['assets']; r=s.head(a['red']['href'],timeout=40); return x,r.status_code,r.headers.get('Last-Modified'),int(r.headers.get('Content-Length') or 0)
with ThreadPoolExecutor(40) as e: Z=list(e.map(existe,US))
mal=[z[:2] for z in Z if z[1]!=200]
G={f.stem:{str(x['id']):x['geometry'] for x in json.loads(f.read_text())['features']} for f in (H/'par').glob('*.geojson')}
def muestra(k):
    t,ym=k; L=[json.loads(l) for l in gzip.open(H/'resu'/t/ym/'observations.jsonl.gz','rt') if '"EVI"' in l]; R=[(r,c,h) for r in L for c,h in r['hexagons'].items() if h['quality']=='passes_coverage_screen']
    if not R: return None
    r,c,h=random.Random(t+ym).choice(R); p=[q for q in pixeles(item(r['scene'],ym),G[t][r['parcel_id']],c) if q[-1] is not None]; return t,ym,r['scene'],c,len(p),h['valid_pixels'],round(sum(q[-1] for q in p)/len(p),4) if p else None,round(h['mean'],4)
with ThreadPoolExecutor(16) as e: M=[m for m in e.map(muestra,random.sample(sorted(I),N)) if m]
ig=[m for m in M if m[4]==m[5] and abs(m[6]-m[7])<=2e-4*max(1,abs(m[7]))+1e-4]
r={'imagenes_usadas':len(US),'disponibles_hoy':len(US)-len(mal),'no_disponibles':mal,'muestra':len(M),'muestra_igual':len(ig),'muestra_distinta':[m for m in M if m not in ig],'detalle':M}
(O/'integridad_fuente.json').write_text(json.dumps(r,ensure_ascii=False,indent=1)); print({k:v for k,v in r.items() if k!='detalle'})
