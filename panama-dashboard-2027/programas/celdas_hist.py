"""Brecha 1: seis índices por celda H3 de cada mes desde enero de 2020 hasta octubre de 2025, más diciembre de 2026 (los 13 meses intermedios ya están en fuentes/celdas_meses.json).
Entrada: month.json de modelos/celdas_s2.py y, de enero a noviembre de 2022, de modelos/celdas_s2_2022.py (motor de DeltaX-MRV sin cambios). Comprueba contra data/history los meses que MRV publica completos, desde 2022-12.
Un mes sin ninguna vista aceptada queda en nulo; no se rellena. Uso: celdas_hist.py <carpeta res> <carpeta res 2022> -> fuentes/celdas_hist.json.gz"""
import gzip,json,sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parents[1]; H=R.parent/'repos/_contenido/DeltaX-MRV/data/history'; E=Path(sys.argv[1]); E0=Path(sys.argv[2]); V0={f'2022-{m:02d}' for m in range(1,12)}; K=['NDVI','EVI','SAVI','NDRE','NDMI','NBR']; A,B='2020-01','2025-10'
def uno(t):
    h=json.loads((H/f'{t}.json').read_text()); P={m['month']:m['totals'] for m in h['monthly'] if m['status']=='complete'}; ME={}; o={}; v=[0,0,0,0.,0]
    for d in sorted([q for q in (E/t).iterdir() if q.name not in V0]+[q for q in (E0/t).iterdir() if q.name in V0],key=lambda q:q.name):
        ym=d.name; f=d/'month.json'
        if not (A<=ym<=B or ym=='2026-12') or not f.exists() or not f.stat().st_size: continue
        m=json.loads(f.read_text()); assert not m['summary']['errors'],(t,ym); G=defaultdict(list)
        for q in m['hexagons']: G[q['h3_id']].append(q)
        if ym not in P: ME[ym]=[(lambda q:round(sum(x*w for x,w in q)/sum(w for _,w in q),5) if q else None)([(p['indices'][k]['mean'],p['area_ha']) for p in m['parcels'] if p['indices'][k]['mean'] is not None]) for k in K]
        for k in K:
            if ym not in P: break
            q=[(p['indices'][k]['mean'],p['area_ha']) for p in m['parcels'] if p['indices'][k]['mean'] is not None]; a=P[ym][k]['area_weighted_mean']; b=sum(x*w for x,w in q)/sum(w for _,w in q) if q else None
            if a is None and b is None: v[4]+=1; continue
            v[0]+=1
            if a is None or b is None: v[2]+=1
            else: e=abs(a-b); v[1]+=e<=.001; v[3]=max(v[3],e)
        L=[]
        for c in h['cells']:
            r=[]
            for k in K:
                q=[(z['indices'][k]['mean'],z['area_ha']) for z in G.get(c,[]) if z['indices'][k]['mean'] is not None]; r.append(round(1000*sum(x*w for x,w in q)/sum(w for _,w in q)) if q else None)
            L.append(r)
        o[ym]=[[c[k] for c in L] for k in range(6)]
    return t,list(h['cells']),o,v,ME
if __name__=='__main__':
    with ProcessPoolExecutor(3) as e: Q=list(e.map(uno,sorted(d.name for d in E.iterdir())))
    V=[sum(q[3][0] for q in Q),sum(q[3][1] for q in Q),sum(q[3][2] for q in Q),round(max(q[3][3] for q in Q),4),sum(q[3][4] for q in Q)]; M=sorted({m for q in Q for m in q[2]}); val=dict(zip(('medias_comparadas','iguales_a_0,001','nulo_distinto','diferencia_maxima','sin_dato_en_ambas'),V))
    o={'indices':K,'unidad':'milésimas','meses':M,'celdas':{q[0]:q[1] for q in Q},'t':{q[0]:q[2] for q in Q},'medias_sin_publicar':{q[0]:q[4] for q in Q},'validacion':val}; (R/'fuentes/celdas_hist.json.gz').write_bytes(gzip.compress(json.dumps(o,separators=(',',':')).encode(),9,mtime=0)); print(M,{m:sum(m in q[2] for q in Q) for m in M},val)
