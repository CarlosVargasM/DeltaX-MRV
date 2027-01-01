"""Absorción diaria completa por territorio, con el mismo método que ya usa el tablero (DeltaX-AI validation/clima_co2.py, rama economia-cosecha-2027).
Entradas: data/history y engine/daily_gpp.py de DeltaX-MRV (solo lectura) y NASA POWER. Guarda todos los días, no solo los últimos 366. Antes de 2022-12, MRV no publica meses completos: se usan las medias de EVI y NDMI recuperadas con su mismo motor (fuentes/celdas_hist.json.gz).
El máximo de NDMI que normaliza el agua se toma solo de los meses publicados por MRV, para no cambiar los días que el tablero ya mostraba.
Usa el EVI con control de calidad (fuentes/evi_corregido.json). La serie con el EVI original se calcula igual y se guarda al lado, para comparar.
Uso: absorcion_diaria.py <clon de DeltaX-MRV, historial original>  ->  fuentes/absorcion_diaria.json y fuentes/absorcion_diaria_original.json"""
import sys,json,calendar,hashlib,gzip
from datetime import date,timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests
R=Path(__file__).resolve().parents[1]; M=Path(sys.argv[1]); src=(M/'engine/daily_gpp.py').read_text(); ns={}; exec(src[src.index('def gpp('):src.index('def climate(')],ns); gpp=ns['gpp']
PARAMS={'C3':(.42,-2.5,23.4,44.6),'C4':(.63,7.5,31.3,43.7)}; assert 'PARAMS={"C3":(.42,-2.5,23.4,44.6),"C4":(.63,7.5,31.3,43.7)}' in src; MAXGAP=100
X=json.loads((R/'fuentes/x.json').read_text())['gd']; COR=json.loads((R/'fuentes/evi_corregido.json').read_text())['t']
def power(c):
    la,lo=map(float,c.split(',')); r=requests.get('https://power.larc.nasa.gov/api/temporal/daily/point',params={'parameters':'T2M,ALLSKY_SFC_PAR_TOT,ALLSKY_SFC_SW_DWN','community':'AG','latitude':la,'longitude':lo,'start':'20190901','end':'20261231','format':'JSON','time-standard':'LST'},timeout=100); r.raise_for_status(); j=r.json()
    P={k:{date(int(d[:4]),int(d[4:6]),int(d[6:])):float(x) for d,x in v.items() if x>-90} for k,v in j['properties']['parameter'].items()}; u={k:v['units'].lower().replace(' ','') for k,v in j['parameters'].items()}
    q=u['ALLSKY_SFC_PAR_TOT']; fa=1 if 'mj' in q else 3.6 if 'kw' in q and 'hr' in q else .0864; par={d:x*fa for d,x in P['ALLSKY_SFC_PAR_TOT'].items()}; sw=P['ALLSKY_SFC_SW_DWN']; fs=1 if 'mj' in u['ALLSKY_SFC_SW_DWN'] else 3.6
    co=[d for d in par if d in sw]; ra=sum(par[d] for d in co)/sum(sw[d]*fs for d in co); up=max(par)
    for d,x in sw.items():
        if d>up: par[d]=x*fs*ra
    return c,par,P['T2M'],up.isoformat()
with ThreadPoolExecutor(4) as e: W={c:(p,t,u) for c,p,t,u in e.map(power,sorted({v['c'] for v in X.values()}))}
CH=json.loads(gzip.decompress((R/'fuentes/celdas_hist.json.gz').read_bytes())); MS=CH['medias_sin_publicar']; kE,kN=[CH['indices'].index(q) for q in('EVI','NDMI')]
def corre(corregido):
  T={}; comp=[]; men=[]
  for i,g in X.items():
      H=json.loads((M/f'data/history/{i}.json').read_text()); par,tem,_=W[g['c']]; o=[]
      for m in H['monthly']:
          e=m['totals'].get('EVI',{}).get('area_weighted_mean'); l=m['totals'].get('NDMI',{}).get('area_weighted_mean')
          if m['status']=='complete' and e is not None and l is not None: o.append((date(int(m['month'][:4]),int(m['month'][5:]),15),e,l))
      ls=max(q[2] for q in o); pub={q[0] for q in o}; o=sorted(o+[(date(int(m[:4]),int(m[5:]),15),v[kE],v[kN]) for m,v in MS[i].items() if m<'2022-12' and v[kE] is not None and v[kN] is not None and date(int(m[:4]),int(m[5:]),15) not in pub]); o=[(d,COR[i][d.isoformat()[:7]][1] if corregido and d.isoformat()[:7] in COR[i] and COR[i][d.isoformat()[:7]][0]!=COR[i][d.isoformat()[:7]][1] else e,l) for d,e,l in o]; o=[q for q in o if q[1] is not None]; dia={}; d=o[0][0]; j=0; ult=o[-1][0].replace(day=calendar.monthrange(o[-1][0].year,o[-1][0].month)[1])
      while d<=ult:
          while j+1<len(o) and o[j+1][0]<=d: j+=1
          a=o[j]; e,l=a[1:]
          if j+1<len(o):
              b=o[j+1]; gap=(b[0]-a[0]).days
              if gap>MAXGAP and d!=a[0]: d+=timedelta(1); continue
              t=(d-a[0]).days/gap; e=a[1]+t*(b[1]-a[1]); l=a[2]+t*(b[2]-a[2])
          if d in par and d in tem: dia[d]=round(gpp(e,l,ls,tem[d],par[d],PARAMS[g['t']])*.01*44/12*1000,1)
          d+=timedelta(1)
      d0=min(dia); T[i]={'d0':d0.isoformat(),'d':[dia.get(d0+timedelta(n)) for n in range((max(dia)-d0).days+1)]}
      g0=date.fromisoformat(g['d0']); comp+=[(abs(v-dia[g0+timedelta(n)]),i,(g0+timedelta(n)).isoformat()) for n,v in enumerate(g['d']) if v is not None and g0+timedelta(n) in dia]
      f=[n for n,v in enumerate(g['d']) if (v is None)!=(g0+timedelta(n) not in dia)]
      for k,v in g['m'].items():
          q=[x for d,x in dia.items() if d.isoformat()[:7]==k]
          if len(q)==calendar.monthrange(int(k[:4]),int(k[5:]))[1]: men.append(abs(sum(q)/1000-v))
      print(i,g['t'],d0,max(dia),len(dia),'faltas distintas',len(f))
  comp.sort(reverse=True); val={'dias_comparados':len(comp),'iguales':sum(c[0]<=.5 for c in comp),'dif_max_kg':round(comp[0][0],1),'meses_comparados':len(men),'dif_max_mes_t':round(max(men),4)}; print('corregido' if corregido else 'original',val,comp[:3])
  return {'metodo':'DeltaX-AI validation/clima_co2.py con DeltaX-MRV engine/daily_gpp.py','evi':'con control de calidad, engine/evi_quality.py' if corregido else 'original, sin control','unidad':'kg CO2/ha al día, absorción bruta','luz_observada_hasta':{c:w[2] for c,w in W.items()},'validacion':val,'sha256_motor':hashlib.sha256(src.encode()).hexdigest(),'t':T}
for n,c in(('absorcion_diaria_original',False),('absorcion_diaria',True)): (R/f'fuentes/{n}.json').write_text(json.dumps(corre(c),separators=(',',':')))
