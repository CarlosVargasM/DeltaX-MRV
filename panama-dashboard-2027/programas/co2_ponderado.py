"""Qué pasa con la absorción bruta de CO2 si el ajuste con Copernicus deja de usar la media simple de los cuadros de 300 m. No cambia ninguna cifra oficial.
Uso: co2_ponderado.py <clms.sqlite> <G.pkl> <carpeta de co2_soporte_s2.py> <carpeta VNP17A3GF>  ->  fuentes/co2_ponderado.json y salida/co2_ponderado.csv
A  media simple de los cuadros (la oficial)
B  cada cuadro pesa según la superficie de parcela que contiene
C  solo cuadros con la mitad o más de parcela
D  mismo soporte: la productividad del cuadro se reparte dentro de él con el verdor de Sentinel-2 (fAPAR = 1,25 x (EVI - 0,1), la misma fórmula del motor de DeltaX), y se toma la parte de la parcela
E  como D, pero la relación entre verdor y productividad se mide en los propios cuadros: cada territorio tiene su recta, y las inestables se acercan a la media de su país (encogimiento de DerSimonian y Laird)
La prueba que decide: adivinar la productividad de cada cuadro sin mirarlo, con los otros cuadros del territorio, suponiendo que todos son iguales (A, B) o que sigue al verdor (D)."""
import sys,json,zlib,sqlite3,pickle,math,calendar,csv,collections; from pathlib import Path; import numpy as np,h5py; from shapely import box,area,intersection,prepare
R=Path(__file__).resolve().parent.parent; d=sqlite3.connect(f'file:{sys.argv[1]}?mode=ro',uri=True); G=pickle.load(open(sys.argv[2],'rb')); S2=Path(sys.argv[3]); NP=Path(sys.argv[4]); J=lambda p:json.loads((R/'fuentes'/p).read_text()); T=sorted(G); rg=np.random.default_rng(20270101)
CO,CB=J('co2_corregido.json')['t'],J('datos.json')['carb']
tr,w,ib,pb=d.execute('select transform_json,width,index_blob,parcels_blob from pixel_supports').fetchone(); tr=json.loads(tr); A0=np.cumsum(np.frombuffer(zlib.decompress(ib),'<i8')); par=json.loads(zlib.decompress(pb)); PX={t:np.unique(np.concatenate([np.array(v,int) for v in p.values()])) for t,p in par.items()}
def corte(t,X,Y,dx,dy):
    g=G[t]; prepare(g); la=g.centroid.y; k=111320*math.cos(math.radians(la))*110574/1e4; return area(intersection(box(X,Y-dy,X+dx,Y),g))*k,dx*dy*k
W={t:corte(t,tr[2]+A0[PX[t]]%w*tr[0],tr[5]+A0[PX[t]]//w*tr[4],tr[0],-tr[4]) for t in T}
s,o,nul=d.execute("select scale_factor,add_offset,fill_value_json from product_variables v where id in (select variable_id from satellite_observations where indicator='GDMP' limit 1)").fetchone(); nul=json.loads(nul); M=collections.defaultdict(list)
for ob,dt,pay,enc in d.execute("select observed_at,native_dtype,payload_blob,encoding_json from satellite_observations where indicator='GDMP' and observed_at>='2023'"):
    b=zlib.decompress(pay); k=np.dtype(dt).itemsize
    if json.loads(enc).get('byte_groups',1)>1: b=np.frombuffer(b,'u1').reshape(k,-1).T.tobytes()
    x=np.frombuffer(b,dt); M[ob[:7]].append(np.where(x!=nul,x*s+o,np.nan))
kg=lambda m:calendar.monthrange(int(m[:4]),int(m[5:]))[1]*.45*44/12/1000   # kg de materia seca por ha y día a t de CO2 por ha y mes
with np.errstate(all='ignore'): M={m:np.nanmean(v,0)*kg(m) for m,v in M.items()}
seca=lambda m:m[5:] in('12','01','02','03','04')
# NASA VIIRS, 500 m: otra medida independiente de la misma productividad
N={}
for f in sorted(NP.glob('*.h5')):
    h=h5py.File(f); D=[v for v in [h['HDFEOS/GRIDS'][g]['Data Fields'] for g in h['HDFEOS/GRIDS']]][0]; v=D['Gpp_500m'][:].astype(float); at=D['Gpp_500m'].attrs; sc=float(np.ravel(at['scale_factor'])[0]); sc=sc if sc<1 else 1/sc; v[v>65500]=np.nan; v[v*sc>10]=np.nan; n=f.name.split('.'); N.setdefault(n[2],[]).append(v*sc*10*44/12)   # kgC/m2 al año a t CO2/ha
N={k:np.nanmean(v,0) for k,v in N.items()}; RS=6371007.181; L=1111950.519667
def viirs(t):
    """Media de VIIRS sobre los mismos cuadros enteros de Copernicus de cada territorio, punto a punto, y pesada por parcela."""
    X=tr[2]+A0[PX[t]]%w*tr[0]; Y=tr[5]+A0[PX[t]]//w*tr[4]; z=[]
    for i in range(3):
        for j in range(3):
            lo=np.radians(X+tr[0]*(i+.5)/3); la=np.radians(Y+tr[4]*(j+.5)/3); x=RS*lo*np.cos(la); y=RS*la; h=((x+18*L)//L).astype(int); v=((9*L-y)//L).astype(int); c=(((x+18*L)%L)/L*2400).astype(int); r=(((9*L-y)%L)/L*2400).astype(int); z.append([N[f'h{a:02d}v{b:02d}'][q,p] if f'h{a:02d}v{b:02d}' in N else np.nan for a,b,q,p in zip(h,v,r,c)])
    z=np.nanmean(np.array(z),0); return z
def torre(la,lo):
    x=RS*math.radians(lo)*math.cos(math.radians(la)); y=RS*math.radians(la); h,v=int((x+18*L)//L),int((9*L-y)//L); c,r=int(((x+18*L)%L)/L*2400),int(((9*L-y)%L)/L*2400); return float(np.nanmean(N[f'h{h:02d}v{v:02d}'][r-1:r+2,c-1:c+2]))
est=lambda x:dict(media=round(float(x[0]),4),bajo=round(float(np.nanpercentile(x[1:],2.5)),4),alto=round(float(np.nanpercentile(x[1:],97.5)),4))
out={}; loo=[]; niv=[]; KE={}
with np.errstate(all='ignore'):
  for t in T:
    b='PA-ANCON-01' if t=='PA-BIOMUSEO-01' else t; a,pc=W[t]; p=PX[t]; ms=[m for m in CO[t]['m'] if m in M and np.isfinite(M[m][p]).any()]; dx=np.array([CO[t]['m'][m] for m in ms]); g=np.array([M[m][p] for m in ms]); E=np.array([seca(m) for m in ms]); q=json.loads((S2/f'{t}.json').read_text())
    # verdor por cuadro y época: una media por fecha
    fc=np.full((2,len(p)),np.nan); fp=fc.copy(); FE=[{},{}]
    for i,k in enumerate(p):
        for e,nom in enumerate(('seca','lluvia')):
            L_=[(x[0]+x[2],x[3],x[4]) for x in q.get(str(k),[]) if x[1]==nom]; z={}
            for u,c_,pa in L_: z.setdefault(u,[]).append((c_,pa))
            FE[e][i]={u:(np.mean([v[0] for v in y]),np.mean([v[1] for v in y if v[1] is not None]) if any(v[1] is not None for v in y) else np.nan) for u,y in z.items()}
            if z: fc[e,i]=np.mean([v[0] for v in FE[e][i].values()]); fp[e,i]=np.nanmean([v[1] for v in FE[e][i].values()])
    for e in(0,1):   # si falta una época se usa la otra
        k=~np.isfinite(fc[e]); fc[e,k]=fc[1-e,k]; k=~np.isfinite(fp[e]); fp[e,k]=fp[1-e,k]
    ga=np.array([np.nanmean(g[E],0) if E.any() else np.nanmean(g,0),np.nanmean(g[~E],0) if (~E).any() else np.nanmean(g,0)]); ns=np.array([E.sum(),(~E).sum()],float)
    def D(ix,mez=0.,fc=fc,fp=fp,rel=False):
        tot=0
        for e in(0,1):
            f=(1-mez)*fc[e,ix]+mez*np.nanmean(fc[e]); ok=np.isfinite(ga[e,ix])&np.isfinite(f)&(a[ix]>0); j=ix[ok]; f=f[ok]; pj=ok&np.isfinite(fp[e,ix]); jp=ix[pj]
            if not len(j) or not len(jp) or (a[j]*f).sum()<=0: return np.nan
            tot+=ns[e]*(a[j]*ga[e,j]).sum()/(a[j]*f).sum()*(a[jp]*fp[e,jp]).sum()/a[jp].sum()
        return tot
    al=np.arange(len(p)); sm=dx.sum()
    def B(ix): k=a[ix]; u=np.isfinite(ga[:,ix]); return sum(ns[e]*(k*np.where(u[e],ga[e,ix],0)).sum()/(k*u[e]).sum() for e in(0,1))
    Af=lambda ix:sum(ns[e]*np.nanmean(ga[e,ix]) for e in(0,1)); may=al[a/pc>=.5]; m_={'A':Af(al)/sm,'B':B(al)/sm,'C':(lambda v:v if np.isfinite(v) else None)(B(may)/sm) if len(may) else None,'D':D(al)/sm}
    BB,DD,AA=[m_['B']],[m_['D']],[m_['A']]
    for _ in range(400):
        ix=rg.integers(0,len(p),len(p)) if len(p)>=4 else al; f1,f2=fc.copy(),fp.copy(); i=int(rg.integers(0,7))
        # una fecha al azar por época y mezcla de hasta 30 % con los cuadros vecinos (el sensor no ve bordes nítidos)
        for e in(0,1):
            us=sorted({u for z in FE[e].values() for u in z}); 
            if us:
                pick=rg.choice(len(us),len(us)); 
                for k in range(len(p)):
                    v=[FE[e][k][us[r]] for r in pick if us[r] in FE[e].get(k,{})]
                    if v: f1[e,k]=np.mean([x[0] for x in v]); f2[e,k]=np.nanmean([x[1] for x in v]) if any(np.isfinite(x[1]) for x in v) else f2[e,k]
        AA.append(Af(ix)/sm); DD.append(D(ix,rg.uniform(0,.3),f1,f2)/sm)
        if a[ix].sum()>0: BB.append(B(ix)/sm)
    # adivinar cada cuadro sin verlo
    an=(ns[:,None]*ga).sum(0)/ns.sum()*12; fa=(ns[:,None]*fc).sum(0)/ns.sum(); ok=np.isfinite(an)&np.isfinite(fa); n=ok.sum(); r_=None
    if n>=8:
        x,y=fa[ok],an[ok]; e1=(y.sum()-y)/(n-1)-y; e2=(y.sum()-y)/(x.sum()-x)*x-y; nl=[]
        for i in range(n):
            k=np.arange(n)!=i; c=np.polyfit(x[k],y[k],1); nl.append(c[0]*x[i]+c[1]-y[i])
        r_=dict(n=int(n),r=round(float(np.corrcoef(x,y)[0,1]),2),error_todos_iguales=round(float(np.sqrt((e1**2).mean())),1),error_segun_verdor=round(float(np.sqrt((e2**2).mean())),1),error_recta=round(float(np.sqrt((np.array(nl)**2).mean())),1)); loo.append((t,e1,e2,np.array(nl)))
    fpa=(ns[:,None]*fp).sum(0)/ns.sum(); KE[t]=dict(x=fa,y=an,a=a,px=fpa,rc=(A0[p]//w//3,A0[p]%w//3),sm=sm,nm=ns.sum(),FE=FE,ns=ns)
    v=viirs(t); cu=np.isfinite(an)&np.isfinite(v); niv.append((t,float(an[cu].mean()) if cu.any() else np.nan,float(v[cu].mean()) if cu.any() else np.nan,int(cu.sum())))
    F0=CO[b]['fac']; C=CB[t]; of=CO[t]['fac']; 
    out[t]=dict(cuadros=len(p),cuadros_con_parcela=int((a>0).sum()),ha=round(float(a.sum()),2),parcela_en_cuadros_pct=round(float(a.sum()/pc/len(p)*100),1),cuadros_mitad=len(may),meses=len(ms),oficial=dict(factor=of,factor_publicado_en_la_cifra=C['fac'],absorcion_total=C['bruta'],absorcion_ha=C['brutaha'],neta=C['neta']),sin_ajuste_ha=round(C['brutaha']/C['fac'],1),
      verdor=dict(cuadro=round(float(np.nansum(a*fa)/a.sum()),3),parcela=round(float(np.nansum(a*(ns[:,None]*fp).sum(0)/ns.sum())/a[np.isfinite(fp).all(0)].sum()),3)),A=est(AA),B=est(BB),C=None if m_['C'] is None else round(float(m_['C']),4),D=est(DD),prueba=r_,viirs_cuadros=round(niv[-1][2],1) if np.isfinite(niv[-1][2]) else None,copernicus_cuadros=round(niv[-1][1],1) if np.isfinite(niv[-1][1]) else None)
    z=out[t]; z['reproduce_oficial_pct']=round((z['A']['media']/of-1)*100,2) if t!='PA-BIOMUSEO-01' else None
    ref=z['A']['media'] if t!='PA-BIOMUSEO-01' else F0; base=C['brutaha']/ref   # la cifra oficial corresponde al factor oficial: solo cambia la proporción
    for k in 'BD': z[k].update(absorcion_ha=round(base*z[k]['media'],1),absorcion_ha_bajo=round(base*z[k]['bajo'],1),absorcion_ha_alto=round(base*z[k]['alto'],1),absorcion_total=round(C['bruta']/ref*z[k]['media'],1),cambio_pct=round((z[k]['media']/z['A']['media']-1)*100,1) if t!='PA-BIOMUSEO-01' else round((z[k]['media']/F0-1)*100,1))
    z['C_cambio_pct']=None if z['C'] is None else round((z['C']/(z['A']['media'] if t!='PA-BIOMUSEO-01' else F0)-1)*100,1)
pais=lambda t:t[:2]
def recta(x,y):
    """Pendiente y su error; None si no hay cuadros suficientes."""
    if len(x)<8 or x.std()<.01: return None
    b,c=np.polyfit(x,y,1); r=y-b*x-c; return b,math.sqrt((r**2).sum()/(len(x)-2)/((x-x.mean())**2).sum())
def encoge(P):
    """P: {territorio:(pendiente,error) o None}. Devuelve la pendiente que usa cada uno y su error."""
    o={}
    for c in('SV','PA'):
        K=[k for k in P if pais(k)==c and P[k]]; b=np.array([P[k][0] for k in K]); v=np.array([P[k][1]**2 for k in K]); w_=1/v; m=(w_*b).sum()/w_.sum(); Q=(w_*(b-m)**2).sum(); t2=max(0,(Q-len(b)+1)/(w_.sum()-(w_**2).sum()/w_.sum())) if len(b)>1 else 0; w2=1/(v+t2); m=(w2*b).sum()/w2.sum(); vm=1/w2.sum()
        for k in P:
            if pais(k)!=c: continue
            if P[k]: h=t2/(t2+P[k][1]**2) if t2 else 0; o[k]=(m+h*(P[k][0]-m),math.sqrt(h*P[k][1]**2+(1-h)**2*vm))
            else: o[k]=(m,math.sqrt(t2+vm))
    return o
lim={t:np.isfinite(k['x'])&np.isfinite(k['y']) for t,k in KE.items()}; PD=encoge({t:recta(k['x'][lim[t]],k['y'][lim[t]]) for t,k in KE.items()})
for t,k in KE.items():
    u=lim[t]&(k['a']>0); q=u&np.isfinite(k['px']); b,sb=PD[t]; a=k['a']; val=lambda iu,iq,b:(a[iu]*k['y'][iu]).sum()/a[iu].sum()+b*((a[iq]*k['px'][iq]).sum()/a[iq].sum()-(a[iu]*k['x'][iu]).sum()/a[iu].sum()); U,Qx=np.flatnonzero(u),np.flatnonzero(q); f=k['nm']/12/k['sm']; v=[val(U,Qx,b)*f]; ix=np.arange(len(a))
    for _ in range(600):
        j=rg.choice(ix,len(ix)) if len(ix)>=4 else ix; iu,iq=j[u[j]],j[q[j]]
        if len(iu) and len(iq): v.append((val(iu,iq,rg.normal(b,sb))+rg.normal(0,.02)*b)*f)   # 0,02: lo que varía el verdor de una fecha a otra
    z=out[t]; z['E']=est(v); r0=CB['PA-ANCON-01']['fac'] if t=='PA-BIOMUSEO-01' else z['A']['media']; base=z['oficial']['absorcion_ha']/r0; z['E'].update(pendiente=round(float(b),1),pendiente_error=round(float(sb),1),absorcion_ha=round(base*z['E']['media'],1),absorcion_ha_bajo=round(base*z['E']['bajo'],1),absorcion_ha_alto=round(base*z['E']['alto'],1),absorcion_total=round(z['oficial']['absorcion_total']/r0*z['E']['media'],1),cambio_pct=round((z['E']['media']/r0-1)*100,1)); z['distinguible']=bool(z['cuadros']>=8 and (z['E']['bajo']-r0)*(z['E']['alto']-r0)>0)
# prueba por bloques de un kilómetro: se esconde el bloque entero, no solo el cuadro
eb=[[],[],[]]; gan=collections.Counter(); nt=0
for t,k in KE.items():
    u=np.flatnonzero(lim[t]); 
    if len(u)<8: continue
    nt+=1; x,y=k['x'][u],k['y'][u]; bl=k['rc'][0][u]*100000+k['rc'][1][u]; z=[[],[],[]]
    for h in np.unique(bl):
        q=bl==h; r=~q
        if r.sum()<3: continue
        P={j:(recta(KE[j]['x'][lim[j]],KE[j]['y'][lim[j]]) if j!=t else recta(x[r],y[r])) for j in KE}; b=encoge(P)[t][0]; z[0]+=list(y[r].mean()-y[q]); z[1]+=list(y[r].mean()/x[r].mean()*x[q]-y[q]); z[2]+=list(y[r].mean()+b*(x[q]-x[r].mean())-y[q])
    R_=[float(np.sqrt((np.array(v)**2).mean())) for v in z]; out[t]['prueba']=dict(out[t]['prueba'] or {},bloques=dict(todos_iguales=round(R_[0],1),proporcional=round(R_[1],1),recta_encogida=round(R_[2],1))); gan['E']+=R_[2]<R_[0]; gan['D']+=R_[1]<R_[0]
    for i in range(3): eb[i]+=z[i]
rms=lambda x:round(float(np.sqrt((np.array(x)**2).mean())),2)
q=np.array([(x[1],x[2]) for x in niv if np.isfinite(x[1]) and np.isfinite(x[2]) and x[3]>=5])
pr=dict(cuadros=len(eb[0]),territorios=nt,error_todos_iguales=rms(eb[0]),error_proporcional=rms(eb[1]),error_recta_encogida=rms(eb[2]),mejora_proporcional_en=gan['D'],mejora_recta_en=gan['E'])
nv=dict(territorios=len(q),copernicus=round(float(q[:,0].mean()),1),viirs=round(float(q[:,1].mean()),1),razon_mediana=round(float(np.median(q[:,1]/q[:,0])),3),razon_p10=round(float(np.percentile(q[:,1]/q[:,0],10)),3),razon_p90=round(float(np.percentile(q[:,1]/q[:,0],90)),3),r=round(float(np.corrcoef(q.T)[0,1]),2),sardinilla_torre_pasto=86.0,sardinilla_torre_arboles=76.3,sardinilla_viirs=round(torre(9.3181,-79.6346),1),bci_viirs=round(torre(9.1563,-79.8480),1))
(R/'fuentes/co2_ponderado.json').write_text(json.dumps(dict(consulta='2027-01-01',nota='Estudio. Las cifras oficiales no cambian.',t=out,prueba=pr,nivel=nv),ensure_ascii=False,separators=(',',':')))
with open(R.parent/'salida/co2_ponderado.csv','w',newline='') as f:
    k=csv.writer(f,lineterminator='\n'); k.writerow('territorio,hectareas,cuadros,parcela_en_cuadros_pct,oficial_factor,oficial_t_ha_ano,oficial_t_ano,ponderada_factor,ponderada_t_ha_ano,ponderada_t_ano,ponderada_cambio_pct,proporcional_t_ha_ano,proporcional_cambio_pct,parcela_factor,parcela_t_ha_ano,parcela_bajo,parcela_alto,parcela_t_ano,parcela_cambio_pct,captura_neta_t_ano_sin_cambio'.split(','))
    for t,z in out.items(): O=z['oficial']; k.writerow([t,z['ha'],z['cuadros'],z['parcela_en_cuadros_pct'],O['factor'],O['absorcion_ha'],O['absorcion_total'],z['B']['media'],z['B']['absorcion_ha'],z['B']['absorcion_total'],z['B']['cambio_pct'],z['D']['absorcion_ha'],z['D']['cambio_pct'],z['E']['media'],z['E']['absorcion_ha'],z['E']['absorcion_ha_bajo'],z['E']['absorcion_ha_alto'],z['E']['absorcion_total'],z['E']['cambio_pct'],O['neta']])
for t,z in out.items(): print(t,z['cuadros'],'of',z['oficial']['absorcion_ha'],'B',z['B']['cambio_pct'],'D',z['D']['cambio_pct'],'E',z['E']['absorcion_ha'],[z['E']['absorcion_ha_bajo'],z['E']['absorcion_ha_alto']],z['E']['cambio_pct'],z['distinguible'],'pend',z['E']['pendiente'],z['E']['pendiente_error'],(z['prueba'] or {}).get('bloques'))
print(pr,nv)
for c in('SV','PA'): print(c,[round(sum(z[k]['absorcion_total'] for t,z in out.items() if t[:2]==c)) for k in('oficial','B','D','E')])
