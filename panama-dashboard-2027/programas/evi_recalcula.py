"""Recalcula los meses ya procesados con el control de calidad del EVI de DeltaX-MRV (engine/evi_quality.py), sin volver a bajar imágenes.
Usa las funciones del motor (obs_rank, monthly_values) sobre la relectura por píxel de evi_calidad_px.py. Cada mes sale con el EVI controlado y el original al lado; los otros cinco índices no cambian.
Uso: evi_recalcula.py <motor corregido> <meses originales> <caché de observaciones> <relectura> <salida>"""
import json,pickle,sys,os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
M,RES,OB,EQ,OUT=map(Path,sys.argv[1:6]); sys.path.insert(0,str(M/'engine'))
import numpy as np, evi_quality
from monthly_h3 import obs_rank,monthly_values
from hexagon_indices import summarize
B=evi_quality.FLAGS; INV=evi_quality.INVALID; assert (B['haze_or_bright'],B['unstable_divisor'],B['outside_reference'],INV)==(1,2,4,3)   # mismos bits que evi_calidad_px.py
def uno(f):
    t,ym=f.stem[:-8],f.stem[-7:]; o=OUT/t/ym/'month.json'
    if o.exists(): return 0
    d=pickle.loads(f.read_bytes()); assert d['distintas']==0,f
    S,_,P,_=pickle.loads((OB/f.name).read_bytes()); z=json.loads((RES/t/ym/'month.json').read_text()); H=defaultdict(dict)
    for s,U,q,N,E,*_ in d['R']:
        X=np.zeros((len(U),3)); u=np.asarray(q)//64; m=np.asarray(q)%64; bien=(m&INV)==0
        np.add.at(X[:,0],u,N); np.add.at(X[:,1],u[bien],np.asarray(N)[bien]); np.add.at(X[:,2],u[bien],np.asarray(E)[bien])
        for (p,c,n),(nv,nc,sc) in zip(U,X): H[s,p][c]=(n,int(nv),int(nc),float(sc))
    best={}
    for (s,p),v in P.items():
        v=v[1]
        if v is None: continue
        sus=v[3]=='radiometry_review_required'; h=H.get((s,p),{}); n,nc,sc=(sum(x[i] for x in h.values()) for i in(0,2,3)); n=n or v[2]; assert n==v[2],(f,s,p,n,v)
        r={'indicator':'EVI','scene':s,'datetime':S[s],'parcel':{'evi_quality':summarize(n,nc,sc,suspect=sus)},'hexagons':{c:{'evi_quality':summarize(x[0],x[2],x[3],suspect=sus)} for c,x in h.items()}}
        k=(p,S[s][:10])
        if k not in best or obs_rank(r,True)>obs_rank(best[k],True): best[k]=r
    G=defaultdict(list)
    for (p,_),r in sorted(best.items()): G[p].append(r)
    for l,u in((z['parcels'],lambda r:None),(z['hexagons'],lambda r:r['h3_id'])):
        for r in l: a=r['indices']['EVI']; r['indices']['EVI']={**monthly_values(G[r['parcel_id']],u(r),True),'original':a}
    o.parent.mkdir(parents=True,exist_ok=True); x=o.with_suffix('.tmp'); x.write_text(json.dumps(z,allow_nan=False)); os.replace(x,o); return 1
if __name__=='__main__':
    with ProcessPoolExecutor(int(os.environ.get('N','3'))) as e: print(sum(e.map(uno,sorted(EQ.glob('*.pkl')),chunksize=4)),'meses')
