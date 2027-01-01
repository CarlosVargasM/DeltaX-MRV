"""Aptitud y rendimiento alcanzable FAO GAEZ v5 en las parcelas de los territorios. Lee los ráster con las funciones de DeltaX-Meteorology/gaez.py (nombres y escala publicados).
Uso: python3 modelos/gaez_sv.py <carpeta de parcelas> <salida.json>"""
import json,sys,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
R=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(R/'repos/_contenido/DeltaX-Meteorology')); import gaez,rasterio,numpy as np
from shapely.geometry import shape
C={'café':'COF','maíz':'MZE','caña':'SUC','plátano':'BAN','yuca':'CSV','frijol':'PHB','cacao':'COC'}; E=json.loads((R/'v6/fuentes/datos.json').read_text())['econ']; cu={i:list(dict.fromkeys([e['c'] for e in v if e['c'] in C]+(['cacao'] if i=='SV-05' else []))) for i,v in E.items()}
P={}
for i in cu:
    g=[shape(f['geometry']) for f in json.loads((Path(sys.argv[1])/f'{i}.geojson').read_text())['features']]; P[i]=([(q.centroid.x,q.centroid.y) for q in g],np.array([q.area for q in g]))
CAP=[('apt','RES05-SXX30AS','HP0120','AGERA5','HIST'),('rend','RES05-YCX30AS','HP0120','AGERA5','HIST'),('hoy5','RES05-SXX','HP0120','AGERA5','HIST'),('fut5','RES05-SXX','FP4160','ENSEMBLE','SSP370')]; o={'cultivos':C,'capas':{k:list(v) for k,*v in CAP},'t':{}}; T=[(k,v,p,m,s,c,a) for k,v,p,m,s in CAP for c in C for a in('HRLM','LRLM') if any(c in q for q in cu.values())]; meta={}
def lee(z):
    k,v,p,m,s,c,a=z; u=gaez.url(v,p,m,s,C[c],a); r=[]
    try:
        with rasterio.Env(GDAL_HTTP_MAX_RETRY='4',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'),rasterio.open(u) as d:
            meta[k]={'unidad':d.units[0],'escala':d.scales[0],'desc':d.descriptions[0],'nodata':d.nodata,'etiquetas':{q:str(w)[:200] for q,w in {**d.tags(),**d.tags(1)}.items()}}
            for i,(xy,w) in P.items():
                if c not in cu[i]: continue
                x=np.array([float(q[0])*d.scales[0]+d.offsets[0] if not np.ma.is_masked(q[0]) else np.nan for q in d.sample(xy,masked=True)]); f=np.isfinite(x); r.append((i,c,k,a,round(float((x[f]*w[f]).sum()/w[f].sum()),1) if f.any() else None,round(100*float(w[f].sum()/w.sum()),1)))
    except Exception as e: print('sin capa',u.split('/')[-1],str(e)[:90])
    return r
with ThreadPoolExecutor(12) as X:
    for r in X.map(lee,T):
        for i,c,k,a,v,cob in r: o['t'].setdefault(i,{}).setdefault(c,{}).setdefault(k,{})[a]=[v,cob]
o['meta']=meta; Path(sys.argv[2]).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'))); print(json.dumps(meta)[:1200]); [print(i,v) for i,v in o['t'].items()]
