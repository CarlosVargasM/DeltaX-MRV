"""Lleva los 84 meses de cada territorio al formato propio de DeltaX-MRV (deltax.monthly-history/1) y a una tabla plana que lee DeltaX-AI.
Los archivos salen de engine/consolidate_monthly.py de DeltaX-MRV, sin cambiarlo; aquí solo se agrega de qué colección viene cada mes y qué meses tienen EVI por revisar.
Uso: historial_nativo.py <salida de consolidate_monthly.py --publish> <carpeta>"""
import csv,json,sys
from pathlib import Path
E,O=map(Path,sys.argv[1:3]); F=Path(__file__).resolve().parents[1]/'fuentes'; (O/'history').mkdir(parents=True,exist_ok=True); K=('NDVI','EVI','SAVI','NDRE','NDMI','NBR')
M={(q[0],q[1]):q for q in json.loads((F/'evi_efecto.json').read_text())['f'] if q[3] is not None and q[4] is not None and abs(q[3]-q[4])>=.0005}; n=0
with open(O/'indices_mensuales.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n'); w.writerow('territorio,mes,variable,valor,superficie_cubierta,imagenes,coleccion,por_revisar'.split(','))
    for p in sorted(E.glob('*/*.json')):
        i=p.stem
        if i=='index': continue
        d=json.loads(p.read_text()); assert d['schema']=='deltax.monthly-history/1' and d['territory']==i and len(d['monthly'])==84
        d['deltax_note']={'colecciones':{'2020-01 a 2021-12 y 2022-12 a 2026-12':'sentinel-2-c1-l2a','2022-01 a 2022-11':'sentinel-2-l2a; su NDVI es 0,0065 menor en promedio'},'evi_por_revisar':{m:{'original':q[3],'sin_las_celdas_no_validas':q[4]} for (t,m),q in M.items() if t==i}}
        (O/f'history/{i}.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')))
        for m in d['monthly']:
            for k in K:
                t=m['totals'][k]; v=t['area_weighted_mean']
                if v is not None: w.writerow([i,m['month'],k,v,t['area_coverage_fraction'],t['unique_scenes'],'sentinel-2-l2a' if '2022-01'<=m['month']<='2022-11' else 'sentinel-2-c1-l2a','si' if k=='EVI' and (i,m['month']) in M else '']); n+=1
print(n,'filas')
