"""Diferencias entre el EVI original y el controlado (DeltaX-MRV engine/evi_quality.py), mes por mes, celda por celda y territorio por territorio.
Uso: evi_diferencias.py <salida de evi_recalcula.py> <meses originales> <historial de main de DeltaX-MRV> <relectura por píxel>
 -> fuentes/evi_corregido.json  medias por territorio y mes y celdas que cambian
 -> salida/evi_cambios_mensuales.csv y salida/evi_control_por_ano.csv"""
import csv,json,pickle,sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
N,O,H,Q=map(Path,sys.argv[1:5]); R=Path(__file__).resolve().parents[1]; U=.0005
def me(l): w=sum(b for _,b in l); return sum(a*b for a,b in l)/w if w else None
def uno(d):
    z=json.loads((d/'month.json').read_text()); o=json.loads((O/d.parent.name/d.name/'month.json').read_text()); t,m=d.parent.name,d.name; A=sum(p['area_ha'] for p in z['parcels'])
    assert len(z['parcels'])==len(o['parcels']) and len(z['hexagons'])==len(o['hexagons'])
    for a,b in zip(z['parcels']+z['hexagons'],o['parcels']+o['hexagons']):   # el original queda entero dentro del corregido y los otros cinco índices no cambian
        assert a['indices']['EVI']['original']==b['indices']['EVI'] and all(a['indices'][k]==b['indices'][k] for k in b['indices'] if k!='EVI'),(t,m)
    V=lambda l,f:[(f(p),p['area_ha']) for p in l if f(p) is not None]; c=lambda p:p['indices']['EVI']['mean']; w=lambda p:p['indices']['EVI']['original']['mean']
    a,b=V(z['parcels'],w),V(z['parcels'],c); C=defaultdict(list); [C[h['h3_id']].append(h) for h in z['hexagons']]; ce={}
    for i,l in C.items():
        x,y=me(V(l,w)),me(V(l,c))
        if x is not None and (y is None or abs(x-y)>=U): ce[i]=[round(x,4),None if y is None else round(y,4)]
    q=pickle.loads((Q/f'{t}-{m}.pkl').read_bytes()); n=defaultdict(int)
    for r in q['R']:
        f=np.asarray(r[2])%64; k=np.asarray(r[3])
        for j,v in((0,1),(1,2),(2,4)): n[j]+=int(k[(f&v)>0].sum())
        n['n']+=int(k.sum()); n['inv']+=int(k[(f&3)>0].sum())
    return t,m,me(a),me(b),100*sum(x for _,x in a)/A,100*sum(x for _,x in b)/A,len(C),ce,[n['n'],n[0],n[1],n[2],n['inv']]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as e: L=list(e.map(uno,sorted(d.parent for d in N.glob('*/*/month.json')),chunksize=8))
    r=lambda v,n=5:None if v is None else round(v,n); o={}; dif=[]; no=0
    for t,m,a,b,sa,sb,nc,ce,px in L: o.setdefault(t,{})[m]=[r(a),r(b),r(sa,1),r(sb,1),nc,ce,px]
    for t in o:   # el original de aquí contra lo que DeltaX-MRV publica en main
        for q in json.loads((H/f'{t}.json').read_text())['monthly']:
            p=q['totals'].get('EVI',{}).get('area_weighted_mean')
            if q['status']=='complete' and q['month'] in o[t]: dif.append((abs(p-o[t][q['month']][0]) if p is not None and o[t][q['month']][0] is not None else (0 if p is None and o[t][q['month']][0] is None else 9),t,q['month']))
    dif.sort(reverse=True); val={'meses_comparados_con_main':len(dif),'iguales':sum(d[0]<=.0001 for d in dif),'diferencia_maxima':round(dif[0][0],5) if dif else None}; print(val,dif[:5])
    (R/'fuentes/evi_corregido.json').write_text(json.dumps({'columnas':['evi_original','evi_corregido','superficie_original_pct','superficie_corregida_pct','celdas','celdas_que_cambian {h3: [original, corregido]}','píxeles [total, bruma_o_brillo, divisor_inestable, fuera_de_referencia, no_validos]'],'motor':'DeltaX-MRV engine/evi_quality.py','validacion':val,'t':o},separators=(',',':')))
    D=R.parent/'salida'; d=lambda a,b:'' if a is None or b is None else round(b-a,5)
    with open(D/'evi_cambios_mensuales.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow('territorio,mes,variable,original,corregido,diferencia,superficie_original_pct,superficie_corregida_pct,celdas,celdas_que_cambian,pixeles,bruma_o_brillo,divisor_inestable,fuera_de_referencia,no_validos'.split(','))
        for t in sorted(o):
            for m,q in sorted(o[t].items()): w.writerow([t,m,'EVI',q[0],q[1],d(q[0],q[1]),q[2],q[3],q[4],len(q[5]),*q[6]])
    with open(D/'evi_control_por_ano.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow('territorio,ano,variable,media_original,media_corregida,diferencia,meses,meses_que_cambian,mayor_cambio_mensual,pixeles,no_validos,no_validos_pct'.split(','))
        for t in sorted(o):
            for y in range(2020,2027):
                q=[v for m,v in o[t].items() if m[:4]==str(y)]; p=[v for v in q if v[0] is not None and v[1] is not None]; a=sum(v[0] for v in p)/len(p) if p else None; b=sum(v[1] for v in p)/len(p) if p else None; z=sum(v[6][0] for v in q); i=sum(v[6][4] for v in q)
                w.writerow([t,y,'EVI',r(a),r(b),d(a,b),len(p),sum(v[0]!=v[1] and (v[1] is None or v[0] is None or abs(v[0]-v[1])>=U) for v in q),max((abs(v[0]-v[1]) for v in p),default=''),z,i,round(100*i/z,4) if z else ''])
    F=[v for t in o.values() for v in t.values()]; P=[sum(v[6][k] for v in F) for k in range(5)]; print(len(F),'meses; cambian',sum(v[0]!=v[1] for v in F),'| más de 0,01:',sum(v[0] is not None and v[1] is not None and abs(v[0]-v[1])>.01 for v in F),'| quedan sin dato:',sum(v[0] is not None and v[1] is None for v in F),'| píxeles',P,round(100*P[4]/P[0],3),'%')
