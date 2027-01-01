"""Brechas que avanzan con cálculo, sin trabajo de campo: 34 y 33 (cinco reservas de carbono y raíz), 37 (profundidad del agua), 38 (caudal corregido), 43 (umbrales de alerta), 51 (especies que faltan por registrar).
Cada resultado es una ESTIMACIÓN con su error medido en datos que el cálculo no vio. Uso: brechas_calculo.py -> fuentes/brechas_calculo.json"""
import json,math,pickle,sys; from pathlib import Path; import numpy as np
from sklearn.ensemble import RandomForestRegressor
R=Path(__file__).resolve().parent.parent; J=lambda f:json.loads((R/'fuentes'/f).read_text()); x=J('x.json'); G=pickle.load(open(sys.argv[1],'rb')); o={}; rg=np.random.default_rng(1); T=sorted(G)
# 34 y 33. Cinco reservas. Madera viva: ESA CCI 2024. Raíz: IPCC 2019, tabla 4.4, con el factor de la zona climática, el origen de la vegetación y el rango de biomasa de cada territorio (raices.py). Madera muerta y hojarasca: valores por defecto de la herramienta AR-TOOL12 del MDL para trópico bajo 2.000 m y más de 1.600 mm de lluvia (6 % y 1 % de la madera viva), solo en bosque; en cultivo, cero, como el nivel 1 del IPCC. Suelo: SoilGrids 0-30 cm.
BOS={'PA-ANCON-01','PA-PNM-01','PA-BIOMUSEO-01'}; cinco={}; RZ=json.loads((R/'fuentes/raices.json').read_text())['t']   # factor de raíz propio de cada territorio: raices.py
for t in T:
    y=x['esa'][t]['y'][-1]; s=x['ocs'].get(t,{}); ab,sd=y[1],y[2]; r,rl,rh=(RZ[t][k] for k in('factor','bajo','alto')); c=.47; bo=t in BOS; v=ab*c; ra=v*r; mu=v*.06 if bo else 0; ho=v*.01 if bo else 0; su=s.get('tc')
    if su is None: cinco[t]=dict(falta='suelo'); continue
    ss=s['pt']/2/3.29 if s.get('pt') else None
    cinco[t]=dict(viva=round(v,1),raiz=round(ra,1),raiz_factor=r,zona=' y '.join(RZ[t]['zonas']),rango_biomasa=RZ[t]['rango_biomasa'],raiz_rango=[round(v*rl,1),round(v*rh,1)],muerta=round(mu,1),hojarasca=round(ho,1),suelo=su,total_tC_ha=round(v+ra+mu+ho+su,1),total_tCO2_ha=round((v+ra+mu+ho+su)*44/12),margen_tC_ha=round(math.hypot(sd*c*(1+r)*.5,su*.25)),bosque=bo)
o['cinco_reservas']=dict(t=cinco,nota='Estimación. El margen supone error del suelo de 25 % y la mitad de la dispersión del mapa de madera.')
# 37. Profundidad del agua subterránea: ¿se puede estimar entre pozos? Se esconde cada pozo y se adivina con los demás
p=[q for q in J('pozos_medidos.json')['pozos'] if q['n'] and q['alt']>0]; X=np.array([[q['lon']*107.9,q['lat']*110.6,q['alt']] for q in p]); d=np.array([np.median([v for _,v in q['n'] if v is not None]) for q in p]); ok=(d>=0)&(d<200); X,d=X[ok],d[ok]; D=np.hypot(X[:,None,0]-X[None,:,0],X[:,None,1]-X[None,:,1]); n=len(d); np.fill_diagonal(D,np.inf); ld=np.log1p(d)
def idw(D_,l,k=8,po=2): i=np.argsort(D_)[:k]; w=1/np.maximum(D_[i],.3)**po; return np.expm1((w*l[i]).sum()/w.sum())
pi=np.array([idw(D[i],ld) for i in range(n)]); ve=d[D.argmin(1)]; F=np.c_[X,np.array([np.sort(D[i])[:3].mean() for i in range(n)])*0]; F=X; pr=np.zeros(n)
bl=(X[:,0]//20).astype(int)*1000+(X[:,1]//20).astype(int)
for b in np.unique(bl): q=bl==b; pr[q]=np.expm1(RandomForestRegressor(300,min_samples_leaf=4,random_state=0,n_jobs=2).fit(F[~q],ld[~q]).predict(F[q]))
mae=lambda e:round(float(np.median(np.abs(e))),1); base=np.array([np.median(np.delete(d,i)) for i in range(n)]); ce=D.min(1)<5
o['pozos']=dict(pozos=int(n),mediana_m=round(float(np.median(d)),1),error_mediano=dict(valor_unico=mae(base-d),pozo_mas_cercano=mae(ve-d),ocho_cercanos=mae(pi-d),bosque_aleatorio_bloques_20km=mae(pr-d)),r=dict(ocho_cercanos=round(float(np.corrcoef(np.log1p(pi),ld)[0,1]),2),bosque=round(float(np.corrcoef(np.log1p(pr),ld)[0,1]),2)),con_pozo_a_menos_de_5km=dict(n=int(ce.sum()),valor_unico=mae((base-d)[ce]),ocho_cercanos=mae((pi-d)[ce])),factor_error_80=round(float(np.exp(np.percentile(np.abs(np.log1p(pi)-ld),80))),2))
ter={}
for t in T:
    if t[:2]!='SV': continue
    c=G[t].centroid; q=np.hypot(X[:,0]-c.x*107.9,X[:,1]-c.y*110.6); ter[t]=dict(profundidad_m=round(float(idw(q,ld)),1),km_al_pozo=round(float(q.min()),1),pozos_a_15km=int((q<15).sum()))
o['pozos']['t']=ter
# 38. Caudal: corregir la simulación con las 23 estaciones; se esconde una cada vez
E=[e for e in J('rio_medido.json')['estaciones'] if not e['dudoso'] and e['sim'] and min(e['med']+e['sim'])>0]; rio={}
for i,k in enumerate(('anual','seca','lluviosa')):
    m,s=np.log([e['med'][i] for e in E]),np.log([e['sim'][i] for e in E]); a=np.log([e['km2'] for e in E]); N=len(m); e0=s-m; c1=[]; c2=[]
    for j in range(N):
        q=np.arange(N)!=j; c1.append(s[j]+np.median((m-s)[q])-m[j]); w=np.linalg.lstsq(np.c_[np.ones(N-1),s[q]],m[q],rcond=None)[0]; c2.append(w[0]+w[1]*s[j]-m[j])
    f=lambda e:round(float(np.exp(np.median(np.abs(e)))),2); g=lambda e:round(float(np.exp(np.sqrt(np.mean(np.array(e)**2)))),2); w=np.linalg.lstsq(np.c_[np.ones(N),s],m,rcond=None)[0]
    rio[k]=dict(estaciones=N,factor_error_tipico=dict(sin_corregir=f(e0),factor_unico=f(c1),recta=f(c2)),factor_error_cuadratico=dict(sin_corregir=g(e0),factor_unico=g(c1),recta=g(c2)),factor=round(float(np.exp(np.median(m-s))),3),recta=[round(float(v),3) for v in w],km2=[round(min(e['km2'] for e in E)),round(max(e['km2'] for e in E))])
o['caudal']=rio
# 43. Umbrales que saltarían una vez al año y una vez cada dos, con los siete años de clima
C=J('clima_diario.json'); V=C['variables']; um={}
for t,k in C['t'].items():
    c=C['c'][k]; f=lambda n:np.array([np.nan if v is None else v for v in c[n]],float); ll,tx,wi=f('PRECTOTCORR'),f('T2M_MAX'),f('WS2M'); N=len(ll)/365.25
    def nivel(v,porano):   # picos separados al menos cinco días, para no contar dos veces el mismo temporal
        v=np.where(np.isfinite(v),v,-9); i=np.argsort(-v); u=np.zeros(len(v),bool); z=[]
        for j in i:
            if not u[max(0,j-5):j+6].any(): z.append(v[j])
            u[j]=True
            if len(z)>=int(N*3)+2: break
        return round(float(z[max(0,int(round(N*porano))-1)]),1)
    l3=np.convolve(np.nan_to_num(ll),np.ones(3),'full')[:len(ll)]; sec=0; rac=[]
    for v in ll:
        if v<1: sec+=1
        else:
            if sec: rac.append(sec)
            sec=0
    rac=sorted(rac,reverse=True); um[t]=dict(lluvia_dia_mm=[nivel(ll,1),nivel(ll,.5)],lluvia_3dias_mm=[nivel(l3,1),nivel(l3,.5)],calor_C=[nivel(tx,1),nivel(tx,.5)],racha_seca_dias=[rac[int(round(N))-1] if len(rac)>=N else None,rac[max(0,int(round(N/2))-1)] if rac else None])
_g=J('lluvia_gpm.json')   # el mismo registro con que el tablero cuenta los días: satélite IMERG, celda de 10 km
for t,c in _g['t'].items():
    w=np.array([np.nan if q is None else q for q in _g['c'][str(c)]],float); N=len(w)/365.25; w3=np.convolve(np.nan_to_num(w),np.ones(3),'full')[:len(w)]; um[t]['modelo_dia_mm'],um[t]['modelo_3dias_mm']=um[t]['lluvia_dia_mm'],um[t]['lluvia_3dias_mm']; um[t]['lluvia_dia_mm'],um[t]['lluvia_3dias_mm']=[nivel(w,1),nivel(w,.5)],[nivel(w3,1),nivel(w3,.5)]
o['umbrales']=dict(t=um,nota='Primer valor: se supera cerca de una vez al año. Segundo: una vez cada dos años. Lluvia: satélite IMERG, celda de 10 km. modelo_*: NASA POWER, celda de 50 km, que en El Salvador suele dar más. Ninguno es un pluviómetro: un aguacero local puede ser mayor.')
# 51. Cuántas especies faltan por registrar (Chao1, con la corrección de sesgo)
ch={}
for t,v in J('especies_gbif.json')['territorios'].items():
    r_={}
    for gr in('Aves','Plantae','Mammalia','Insecta'):
        a=np.array([e[3] for e in v['especies'].values() if gr in(e[1],e[2])]); 
        if len(a)<15: continue
        f1,f2,S,N=int((a==1).sum()),int((a==2).sum()),len(a),int(a.sum()); q=(N-1)/N; f0=q*f1*(f1-1)/(2*(f2+1)); va=q*f1*(f1-1)/(2*(f2+1))+q*q*f1*(2*f1-1)**2/(4*(f2+1)**2)+q*q*f1*f1*f2*(f1-1)**2/(4*(f2+1)**4); K=math.exp(1.96*math.sqrt(math.log(1+va/f0**2))) if f0>0 else 1; r_[gr]=dict(registros=N,vistas=S,estimadas_minimo=round(S+f0),rango=[round(S+f0/K),round(S+f0*K)],completo_pct=round(100*S/(S+f0)))
    ch[t]=r_
o['especies']=dict(t=ch,nota='Chao1 da un mínimo: registros de observadores, no un censo.')
(R/'fuentes/brechas_calculo.json').write_text(json.dumps(o,ensure_ascii=False,separators=(',',':')))
print(json.dumps({k:cinco[k] for k in('PA-PNM-01','PA-ANCON-01','SV-05')},ensure_ascii=False)); print(json.dumps({k:v for k,v in o['pozos'].items() if k!='t'},ensure_ascii=False)); print(json.dumps(rio,ensure_ascii=False)); print(um['SV-05'],um['PA-PNM-01']); print(ch['PA-PNM-01'],ch['SV-05']); print({t:v['km_al_pozo'] for t,v in ter.items()})
