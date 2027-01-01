"""Alcance del problema: toda observación aceptada por el motor con EVI fuera de −0,2 a 1,0, una por una, con sus bandas originales. Solo lee.
Uso: evi_alcance.py <carpeta s2> <caché de observaciones_s2.py> -> fuentes/evi_alcance.json y salida/evi_observaciones_fuera_de_rango.csv"""
import csv,json,pickle,sys
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor
from pathlib import Path
import numpy as np
from evi_revision import H,OB,R,F,O,item,pixeles
def lee(f):
    S,C,P,_=pickle.loads(f.read_bytes()); t,ym=f.stem[:-8],f.stem[-7:]; o=[]; n=0
    for (s,h),v in C.items():
        z=v[1]
        if z[1]>=5 and z[1]/z[2]>=.7 and not z[3]:
            n+=1; e=z[0]/z[1]
            if not -.2<=e<=1: o.append((t,ym,s,S[s][:19],h,e,v[0][0]/v[0][1] if v[0][1] else None,z[1]))
    return n,o
G={}
def geo(t):
    if t not in G: G[t]=json.loads((H/'par'/f'{t}.geojson').read_text())['features']
    return G[t]
def una(k):
    t,ym,s,h=k
    from shapely.geometry import shape,mapping
    from shapely.ops import unary_union
    import h3; from shapely.geometry import Polygon
    c=Polygon([(b,a) for a,b in h3.cell_to_boundary(h)]).buffer(.0003); g=unary_union([shape(f['geometry']) for f in geo(t) if shape(f['geometry']).intersects(c)]).intersection(c)
    px=[p for p in pixeles(item(s,ym),mapping(g),h) if p[-1] is not None]; d=np.array([p[9] for p in px]); az=float(np.median([p[5] for p in px])); return k,az,float(d.min()),int((d<.5).sum()),len(px),float(np.mean([p[-1] for p in px]))
if __name__=='__main__':
    with ProcessPoolExecutor(4) as e: L=list(e.map(lee,sorted(OB.glob('*.pkl')),chunksize=40))
    N=sum(q[0] for q in L); A=[x for q in L for x in q[1]]; U={}
    for x in A: U.setdefault((x[2],x[4]),(x[0],x[1],x[2],x[4]))
    with ThreadPoolExecutor(24) as e: Z={(k[2],k[3]):q for k,*q in e.map(una,U.values())}
    r=[]
    for t,ym,s,f,h,ev,nd,n in A:
        az,dm,nb,np_,re=Z[s,h]; ca='nube' if ev<0 and az>.15 else 'negativo_valido' if ev<0 else 'bruma' if az>.15 or nb/np_>.1 else 'pixel_brillante' if nb else 'bruma_leve' if az>.06 else 'vegetacion_densa'; r.append([t,f,s,h,round(ev,4),None if nd is None else round(nd,4),n,round(az,4),round(dm,6),ca])
    with open(O/'evi_observaciones_fuera_de_rango.csv','w',newline='') as q: w=csv.writer(q,lineterminator='\n'); w.writerow('territorio,fecha_hora_utc,imagen,celda_h3,evi,ndvi,pixeles,azul_mediana,denominador_minimo,causa'.split(',')); w.writerows(sorted(r))
    im=defaultdict(Counter)
    for x in r: im[x[0],x[1][:10]][x[-1]]+=1
    (F/'evi_alcance.json').write_text(json.dumps({'aceptadas':N,'fuera':len(r),'unicas':len(U),'causas':Counter(x[-1] for x in r),'imagenes':{f'{a}|{b}':c for (a,b),c in sorted(im.items())}},ensure_ascii=False,separators=(',',':'))); print(N,len(r),len(U),Counter(x[-1] for x in r),len(im),'fechas-territorio')
