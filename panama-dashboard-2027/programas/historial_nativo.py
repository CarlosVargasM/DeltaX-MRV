"""Tabla plana de los seis índices por territorio y mes, en el formato que lee DeltaX-AI. Sale de engine/consolidate_monthly.py de DeltaX-MRV, sin cambiarlo.
El EVI trae el valor con control de calidad y el original al lado. En los otros cinco índices son el mismo valor. Un mes que queda sin dato válido no aparece; su original está en datos/evi_cambios_mensuales.csv.
Uso: historial_nativo.py <salida de consolidate_monthly.py --publish, 84 meses> <carpeta>"""
import csv,json,sys
from pathlib import Path
E,O=map(Path,sys.argv[1:3]); O.mkdir(parents=True,exist_ok=True); K=('NDVI','EVI','SAVI','NDRE','NDMI','NBR'); n=0
with open(O/'indices_mensuales.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n'); w.writerow('territorio,mes,variable,valor,valor_original,superficie_cubierta,imagenes,coleccion,estado'.split(','))
    for p in sorted(E.glob('*.json')):
        i=p.stem
        if i=='index': continue
        d=json.loads(p.read_text()); assert d['schema']=='deltax.monthly-history/1' and d['territory']==i and len(d['monthly'])==84
        for m in d['monthly']:
            for k in K:
                t=m['totals'][k]; v=t['area_weighted_mean']; o=t.get('original',t)['area_weighted_mean']
                if v is not None: w.writerow([i,m['month'],k,v,o,t['area_coverage_fraction'],t['unique_scenes'],'sentinel-2-l2a' if '2022-01'<=m['month']<='2022-11' else 'sentinel-2-c1-l2a','provisional' if m['month']=='2026-12' else 'completo']); n+=1
print(n,'filas')
