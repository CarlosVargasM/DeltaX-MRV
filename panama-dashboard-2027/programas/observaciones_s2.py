"""Resolución temporal nativa: cada imagen Sentinel-2 procesada con el motor de DeltaX-MRV, sin agregar por mes.
Lee observations.jsonl.gz y guarda, por territorio y mes, las sumas por celda H3 y escena. Estados, sin mezclarlos:
 valido (≥70 % y ≥5 píxeles, regla de MRV) · parcial (hay píxeles, no alcanza la regla) · sin_vista (0 píxeles claros: nube, sombra o borde) · no_valido (radiometría fuera de rango según MRV).
Uso: observaciones_s2.py <carpeta res> <carpeta caché>"""
import gzip,json,pickle,sys,os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
E=Path(sys.argv[1]); O=Path(sys.argv[2]); K={k:i for i,k in enumerate(['NDVI','EVI','SAVI','NDRE','NDMI','NBR'])}
def uno(a):
    t,ym=a; f=E/t/ym/'observations.jsonl.gz'; o=O/f'{t}-{ym}.pkl'
    if o.exists(): return 0
    C={}; P={}; S={}; q=defaultdict(int)
    with gzip.open(f,'rt') as h:
        for l in h:
            r=json.loads(l); s=r['scene']; k=K[r['indicator']]; S[s]=r['datetime']; p=r['parcel']; q[p['quality'],r['radiometry_status']]+=1
            z=P.setdefault((s,r['parcel_id']),[None]*6); z[k]=(p['sum'],p['valid_pixels'],p['aoi_pixels'],p['quality'])
            for c,v in r['hexagons'].items():
                z=C.setdefault((s,c),[[0.,0,0,0] for _ in range(6)])[k]; z[0]+=v['sum'] or 0; z[1]+=v['valid_pixels']; z[2]+=v['aoi_pixels']; z[3]|=v['quality']=='radiometry_review_required'
    t_=o.with_suffix('.tmp'); t_.write_bytes(pickle.dumps((S,C,P,dict(q)),protocol=5)); os.replace(t_,o); return 1
if __name__=='__main__':
    O.mkdir(exist_ok=True); L=[(f.parts[-3],f.parts[-2]) for f in sorted(E.glob('*/*/month.json')) if f.stat().st_size and f.with_name('observations.jsonl.gz').exists()]
    with ProcessPoolExecutor(int(os.environ.get('N','2'))) as e: print(sum(e.map(uno,L,chunksize=4)),'nuevos de',len(L))
