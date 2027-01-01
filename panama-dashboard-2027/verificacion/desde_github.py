"""Construye el tablero con los datos que están en main de los ocho repositorios de GitHub, en vez de los locales, y compara el HTML resultante byte a byte.
Uso: desde_github.py <catalogo.json> <carpeta temporal>"""
import csv,gzip,hashlib,io,json,shutil,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
R=Path(__file__).resolve().parents[1]; C=json.loads(Path(sys.argv[1]).read_text()); T=Path(sys.argv[2]); W=T/'v6'
if W.exists(): shutil.rmtree(W)
shutil.copytree(R,W,ignore=shutil.ignore_patterns('DeltaX_Panama*.html','index.html','__pycache__','matriz')); (T/'repos').unlink(missing_ok=True); (T/'repos').symlink_to(R.parent/'repos'); (T/'entrada').unlink(missing_ok=True); (T/'entrada').symlink_to(R.parent/'entrada'); (T/'salida').mkdir(exist_ok=True)
def baja(a):
    with urlopen(a['url'],timeout=120) as r: b=r.read()
    assert hashlib.sha256(b).hexdigest()==a['sha256'],a['url']; return a,b
Q=[a for a in C['archivos'] if a['ruta'].startswith(('datos/','data/history/')) and 'por_imagen' not in a['ruta']]; n=0; usados=[]; cel=None
L=W/'fuentes'
with ThreadPoolExecutor(8) as e:
    (T/'pix').mkdir(exist_ok=True); (T/'hist').mkdir(exist_ok=True)
    for a,b in e.map(baja,Q):
        d=L/Path(a['ruta']).name
        if a['ruta'].startswith('data/history/'): (T/'hist'/d.name).write_bytes(b); usados.append(f"{a['repositorio']}/{a['ruta']}")
        elif a['ruta'].endswith('celdas_historicas.csv.gz'): cel=b
        elif '/pixeles_10m/' in a['ruta']: (T/'pix'/d.name).write_bytes(b); usados.append(f"{a['repositorio']}/{a['ruta']}")
        elif d.name=='imagenes_por_fecha.csv': (T/d.name).write_bytes(b); usados.append(f"{a['repositorio']}/{a['ruta']}")
        elif d.suffix=='.webp': d=W/'recursos'/d.name; d.unlink(); d.write_bytes(b); usados.append(f"{a['repositorio']}/{a['ruta']}")
        elif d.exists(): d.unlink(); d.write_bytes(b); usados.append(f"{a['repositorio']}/{a['ruta']}")
# Las celdas mensuales se rehacen desde el CSV de la rama; el archivo interno se borra antes
O=json.loads(gzip.decompress((L/'celdas_hist.json.gz').read_bytes())); (L/'celdas_hist.json.gz').unlink(); K=O['indices']; I={t:{c:i for i,c in enumerate(v)} for t,v in O['celdas'].items()}; M=set(O['meses']); N={t:{} for t in O['t']}
for r in csv.DictReader(io.TextIOWrapper(io.BytesIO(gzip.decompress(cel)))):
    if r['mes'] in M:
        q=N[r['territorio']].setdefault(r['mes'],[[None]*len(I[r['territorio']]) for _ in K])
        for k,c in enumerate(K):
            if r[c]!='': q[k][I[r['territorio']][r['celda_h3']]]=round(float(r[c])*1000)
dif=sum(N[t][m]!=O['t'][t][m] for t in O['t'] for m in O['t'][t]); O['t']={t:{m:N[t][m] for m in O['t'][t]} for t in O['t']}; (L/'celdas_hist.json.gz').write_bytes(gzip.compress(json.dumps(O,separators=(',',':')).encode(),9,mtime=0)); usados.append('DeltaX-MRV/datos/celdas_historicas.csv.gz')
(L/'historial_mrv.json').unlink()
for f,*x in(('modelos/historial_main.py',str(T/'hist')),('preparar.py',),('modelos/historico.py',str(T/'pix')),('modelos/diario.py',str(T/'imagenes_por_fecha.csv')),('src/construir.py',)):
    p=subprocess.run([sys.executable,str(W/f),*x],cwd=W,capture_output=True,text=True)
    if p.returncode: sys.exit(f+'\n'+p.stderr[-1500:])
s=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(); o={n:[s(R/n),s(W/n)] for n in('DeltaX_Panama_Dashboard_v6.html','DeltaX_Panama_Dashboard_v6_publico.html')}
r={'archivos_de_github':usados,'meses_de_celdas_distintos':dif,'html':o,'identicos':all(a==b for a,b in o.values())}; (R.parent/'salida/integracion_tablero.json').write_text(json.dumps(r,ensure_ascii=False,indent=1)); print(json.dumps(r,ensure_ascii=False,indent=0)); sys.exit(not r['identicos'])
