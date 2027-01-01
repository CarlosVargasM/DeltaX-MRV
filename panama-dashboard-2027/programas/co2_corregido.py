"""Lleva el EVI con control de calidad a las cifras mensuales de absorción, a su ajuste con Copernicus y a su proyección a 2027.
Regla de V5: factor = suma de Copernicus GDMP / suma de DeltaX en los meses comunes; por eso el factor nuevo es el anterior por (suma original / suma corregida).
Proyección: proyecta() de DeltaX-AI validation/clima_co2.py (rama economia-cosecha-2027), la misma función, con Chronos 3 tiny y TimesFM 2.5. Solo se repite donde cambia algún mes; antes se comprueba que con la serie original devuelve lo ya publicado.
Uso: co2_corregido.py <clon de DeltaX-AI con models/forecasting> <clima_co2.py>  ->  fuentes/co2_corregido.json y salida/co2_cambios_por_evi.csv"""
import calendar,csv,json,sys
from collections import defaultdict
from datetime import date,timedelta
from pathlib import Path
R=Path(__file__).resolve().parents[1]; F=R/'fuentes'; J=lambda p:json.loads(Path(p).read_text()); sys.path.insert(0,sys.argv[1])
A,O=J(F/'absorcion_diaria.json')['t'],J(F/'absorcion_diaria_original.json')['t']; K=J(F/'clima_co2.json')['territories']; C=J(F/'datos.json')['carb']; E=J(F/'evi_corregido.json')['t']; X=J(F/'x.json')['clms']
def meses(a):
    g=defaultdict(list); d=date.fromisoformat(a['d0'])
    for n,v in enumerate(a['d']):
        if v is not None: g[(d+timedelta(n)).isoformat()[:7]].append(v)
    return {m:sum(v)/1000 for m,v in g.items() if len(v)==calendar.monthrange(int(m[:4]),int(m[5:]))[1]}
out={}; filas=[]
for i,k in K.items():
    a,o=meses(A[i]),meses(O[i]); m=dict(k['monthly']); ch=[]
    for q in m:
        if q in a and q in o and abs(a[q]-o[q])>=.0005: m[q]=round(m[q]+a[q]-o[q],4); ch.append(q)
        elif q in o and q not in a: del m[q]; ch.append(q)
    b=i if i!='PA-BIOMUSEO-01' else 'PA-ANCON-01'; out[i]={'cambian':ch,'m':m}
    for y in range(2020,2027):
        u=[q for q in o if q[:4]==str(y) and q in a]
        if u: s,t=sum(o[q] for q in u),sum(a[q] for q in u); filas.append([i,y,'absorcion_bruta_co2','t CO2/ha',round(s,2),round(t,2),round(t-s,2),round(100*(t-s)/s,2),len(u),sum(abs(a[q]-o[q])>=.0005 for q in u)])
for i,z in out.items():   # el Biomuseo usa el factor de Cerro Ancón, como en V5
    b='PA-ANCON-01' if i=='PA-BIOMUSEO-01' else i; g={q for q,v in zip(X['m'],X['v']['GDMP'].get(b,[])) if v is not None}; w=[q for q in K[b]['monthly'] if q in g and q in out[b]['m']]; z['fac']=round(C[i]['fac']*sum(K[b]['monthly'][q] for q in w)/sum(out[b]['m'][q] for q in w),4); z['fac_original']=C[i]['fac']
with open(R.parent/'salida/co2_cambios_por_evi.csv','w',newline='') as f: w=csv.writer(f,lineterminator='\n'); w.writerow('territorio,ano,indicador,unidad,original,corregido,diferencia,diferencia_pct,meses,meses_que_cambian'.split(',')); w.writerows(filas)
cam=[i for i,z in out.items() if z['cambian']]; print(len(cam),'territorios con meses cambiados',{i:len(out[i]['cambian']) for i in cam}); print('año con más cambio',sorted(filas,key=lambda q:-abs(q[6]))[:8])
if len(sys.argv)>2:
    src=Path(sys.argv[2]).read_text(); a=src.index("et=lambda"); b=src.index("def power("); c=src.index("def cola("); d=src.index("def main("); ns={'defaultdict':defaultdict,'calendar':calendar}
    from models.forecasting.external import chronos3_forecast,timesfm_forecast
    ns['M']={'Chronos 3 tiny':chronos3_forecast,'TimesFM 2.5':timesfm_forecast}; exec(src[a:b],ns); exec(src[c:d],ns); ctl=[]
    for i in cam:
        if 'forecast' not in K[i]: continue
        k,_=ns['cola'](K[i]['monthly'])
        if not any(q>=k[0] for q in out[i]['cambian']): continue   # los meses cambiados no entran en la serie que lee el modelo
        p=ns['proyecta'](K[i]['monthly'],False); dm=max(abs(p['models'][n][q]-v) for n,w in K[i]['forecast']['models'].items() for q,v in w.items()); ctl.append([i,round(dm,4)])
        z=ns['proyecta'](out[i]['m'],len(k)>=48); out[i]['forecast']=z; print(i,'control',round(dm,4),'2027',[round(sum(v for q,v in w.items() if q[:4]=='2027'),2) for w in(*K[i]['forecast']['models'].values(),*z['models'].values())],flush=True)
    print('mayor diferencia al repetir lo ya publicado:',max(ctl,key=lambda q:q[1],default=None))
(F/'co2_corregido.json').write_text(json.dumps({'metodo':'engine/evi_quality.py y engine/daily_gpp.py de DeltaX-MRV; ajuste con Copernicus GDMP; proyección de DeltaX-AI','t':out},ensure_ascii=False,separators=(',',':')))
