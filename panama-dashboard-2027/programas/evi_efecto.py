"""Efecto de las imágenes con EVI no válido en la media mensual del territorio y en la absorción de CO₂. Es una comprobación: no reemplaza ninguna cifra publicada.
Repite la media de DeltaX-MRV (mejor imagen de cada día por parcela, media de días, peso por superficie) sin las observaciones de bruma, nube o píxel brillante. La absorción se recalcula con el motor público.
Uso: evi_efecto.py <carpeta s2> <caché de observaciones_s2.py> -> fuentes/evi_efecto.json"""
import csv,json,pickle,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
H=Path(sys.argv[1]); OB=Path(sys.argv[2]); R=Path(__file__).resolve().parents[1]; F=R/'fuentes'; Q='passes_coverage_screen'; RV='radiometry_review_required'
MAL=defaultdict(set)
for r in csv.DictReader(open(R.parent/'salida/evi_observaciones_fuera_de_rango.csv')):
    if r['causa'] in('bruma','nube','pixel_brillante'): MAL[r['territorio'],r['fecha_hora_utc'][:7]].add((r['imagen'],r['celda_h3']))
def media(S,P,HA,ex):
    D=defaultdict(dict)
    for (s,p),v in P.items():
        for k in(0,1,4):
            z=v[k]
            if not z or (s,p) in ex: continue
            d=S[s][:10]; c=(z[3]==Q,z[3]!=RV,z[1],z[1]/z[2] if z[2] else 0,s); a=D[p,k].get(d)
            if a is None or c>a[0]: D[p,k][d]=(c,z[0]/z[1] if z[3]==Q else None)
    o={}
    for k in(0,1,4):
        n=w=0.
        for p,h in HA.items():
            q=[x[1] for x in D.get((p,k),{}).values() if x[1] is not None]
            if q: n+=float(np.mean(q))*h; w+=h
        o[k]=(n/w if w else None,w)
    return o
o=[]
for (t,ym),M in sorted(MAL.items()):
    m=json.loads((H/'resu'/t/ym/'month.json').read_text()); HA={p['parcel_id']:p['area_ha'] for p in m['parcels']}; C=defaultdict(set)
    for h in m['hexagons']: C[h['h3_id']].add(h['parcel_id'])
    S,_,P,_=pickle.loads((OB/f'{t}-{ym}.pkl').read_bytes()); ex={(s,p) for s,c in M for p in C[c]}; a,b=media(S,P,HA,set()),media(S,P,HA,ex); T=sum(HA.values())
    o.append([t,ym,len(M),None if a[1][0] is None else round(a[1][0],4),None if b[1][0] is None else round(b[1][0],4),round(100*a[1][1]/T,1),round(100*b[1][1]/T,1),*[None if q[0][0] is None else round(q[0][0],4) for q in(a,b)]])
A=json.loads((F/'evi_efecto.json').read_text()) if (F/'evi_efecto.json').exists() else {}
(F/'evi_efecto.json').write_text(json.dumps({**A,'columnas':['territorio','mes','observaciones','evi_publicado','evi_sin_ellas','superficie_pct','superficie_sin_ellas_pct','ndvi_publicado','ndvi_sin_ellas'],'f':o}))
d=sorted([q for q in o if q[3] is not None and q[4] is not None],key=lambda q:-abs(q[3]-q[4])); print(len(o),'territorio-mes; cambio >0,01:',sum(abs(q[3]-q[4])>.01 for q in d),'sin dato al quitarlas',sum(q[4] is None for q in o)); [print(*q) for q in d[:28]]; n=sorted([q for q in o if q[7] is not None and q[8] is not None],key=lambda q:-abs(q[7]-q[8])); print('NDVI, cambio >0,01:',sum(abs(q[7]-q[8])>.01 for q in n)); [print(q[0],q[1],q[7],q[8]) for q in n[:14]]
