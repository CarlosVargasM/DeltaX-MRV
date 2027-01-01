"""Serie mensual de los seis índices tal como la publica DeltaX-MRV en main (data/history). El EVI ya trae control de calidad.
Uso: historial_main.py <carpeta con un <territorio>.json por territorio> -> fuentes/historial_mrv.json"""
import json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1]; E=Path(sys.argv[1]); X=json.loads((R/'fuentes/x.json').read_text())['hist']; K=('NDVI','EVI','SAVI','NDRE','NDMI','NBR'); n=lambda v,d:None if v is None else round(v,d); o={}; dif=0
for i in X:
    M=json.loads((E/f'{i}.json').read_text())['monthly']; L=[]
    for m in M:
        t=m['totals']; z=t['NDVI']; L.append([m['month'],int(m['status']=='complete'),*(n(t[k]['area_weighted_mean'],4) for k in K),round(100*z['area_coverage_fraction'],1),z['unique_scenes'],round(z['accepted_area_ha'],1)])
    o[i]=L; a={r[0]:r for r in L}
    for r in X[i]['m']:   # lo ya publicado completo no puede moverse, salvo el EVI y marzo de 2022 en los parques
        if r[1] and not(i[:2]=='PA' and r[0]=='2022-03'): q=a[r[0]]; assert [v for k,v in enumerate(r) if k!=3]==[v for k,v in enumerate(q) if k!=3],(i,r,q)
(R/'fuentes/historial_mrv.json').write_text(json.dumps({'fuente':'DeltaX-MRV data/history','t':o},separators=(',',':'))); print(len(o),'territorios',{len(v) for v in o.values()},'meses; con dato',sum(r[2] is not None for v in o.values() for r in v))
