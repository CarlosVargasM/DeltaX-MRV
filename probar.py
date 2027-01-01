"""El programa periódico, desde cero, debe dar los valores ya publicados de noviembre de 2026."""
import json,sys; sys.path.insert(0,'panama-dashboard-2027/programas'); import actualizar_circulos as A
from pathlib import Path
K=sys.argv[2:]; _,I=A.leer(A.IMG); _,M=A.leer(A.MES); mx=0; n=0
for k in K:
    j=json.loads((Path(sys.argv[1])/f'{k}.json').read_text()); R={(r['producto'],r['resolucion_m']):r for r in I if r['territorio']==k and r['mes']=='2026-11'}; N={(r['producto'],r['resolucion_m']):r for r in (A.fila_imagen(k,'2026-11',x) for x in j['acquisitions'])}
    assert set(R)==set(N),(k,set(R)^set(N))
    for q in R:
        for c in R[q]:
            n+=1; a,b=R[q][c],N[q][c]
            if a!=b: d=abs(float(a)-float(b)); mx=max(mx,d); assert d<=1e-3,(k,q,c,a,b)
    ha=next(r['superficie_ha'] for r in M if r['territorio']==k); P={r['variable']:r for r in M if r['territorio']==k and r['mes']=='2026-11'}
    for f in A.mensual(k,'2026-11',list(N.values()),ha): assert abs(float(f['valor'] or 0)-float(P[f['variable']]['valor'] or 0))<=.021 and f['estado']==P[f['variable']]['estado'],(f,P[f['variable']])
    print(k,len(R)//2,'imágenes, iguales a las publicadas;',len(j['sin_datos']),'sin datos en el círculo')
print(n,'valores comparados; diferencia máxima',mx)
