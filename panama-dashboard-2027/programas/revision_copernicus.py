"""Revisión de los 22 indicadores de Copernicus cada diez días: fechas, unidades, escala, límites físicos, coherencia, cobertura y resultado por territorio.
Uso: python -I revision_copernicus.py <clms.sqlite> <G.pkl con los contornos del maestro> -> salida/revision_copernicus.json y fuentes/hojas_ponderadas.json
Además vuelve a calcular cada valor pesando cada cuadro por la superficie de parcela que contiene, y lo compara con la media simple que mostraba el tablero."""
import sys,json,zlib,sqlite3,hashlib,pickle,collections,math; from datetime import date,timedelta; from pathlib import Path
import numpy as np; from shapely import box,area,intersection,prepare; from shapely.ops import transform
R=Path(__file__).resolve().parent.parent; d=sqlite3.connect(f'file:{sys.argv[1]}?mode=ro',uri=True); G=pickle.load(open(sys.argv[2],'rb')); J=json.loads((R/'fuentes/hojas_decenal.json').read_text()); T=sorted(G); assert len(T)==28
gid,tr,w,h,n,ib,cb,pb=d.execute('select id,transform_json,width,height,pixel_count,index_blob,centre_blob,parcels_blob from pixel_supports').fetchone(); tr=json.loads(tr); ix=zlib.decompress(ib)
a=np.cumsum(np.frombuffer(ix,'<i8')); assert len(a)==n and a.min()>=0 and a.max()<w*h   # el índice se guarda como diferencias
par=json.loads(zlib.decompress(pb)); PX={t:np.unique(np.concatenate([np.array(v,int) for v in p.values()])) for t,p in par.items()}
W={}; cob={}
for t in T:
    la=G[t].centroid.y; kx,ky=111320*math.cos(math.radians(la)),110574; g=G[t]; prepare(g); p=PX[t]; r,c=a[p]//w,a[p]%w; X=tr[2]+c*tr[0]; Y=tr[5]+r*tr[4]; cu=box(X,Y+tr[4],X+tr[0],Y); s=area(intersection(cu,g))*kx*ky/1e4; W[t]=s; pc=abs(tr[0]*tr[4])*kx*ky/1e4; ga=g.area*kx*ky/1e4
    cob[t]=dict(cuadros=len(p),ha_cuadros=round(pc*len(p),1),ha_parcelas=round(ga,1),dentro_pct=round(float(s.sum()/ga*100),1),parcela_en_cuadros_pct=round(float(s.sum()/(pc*len(p))*100),1),cuadros_sin_parcela=int((s<=0).sum()))
# calendario: días 1, 11 y 21 de cada mes
F=J['f']; esp=[]; q=date(2020,1,1)
while q.isoformat()<=F[-1]: esp+= [q.isoformat()] if q.day in(1,11,21) else []; q+=timedelta(1)
LIM={'LAI':(0,7),'FAPAR':(0,.94),'FCover':(0,1),'DMP':(0,327.67),'GDMP':(0,655.34)}   # límites del manual de producto
E={r[0]:(r[1],r[2],json.loads(r[3]),r[4],r[5]) for r in d.execute('select id,scale_factor,add_offset,fill_value_json,unit,long_name from product_variables')} if 'long_name' in [r[1] for r in d.execute('pragma table_info(product_variables)')] else {r[0]:(r[1],r[2],json.loads(r[3]),r[4],r[0]) for r in d.execute('select id,scale_factor,add_offset,fill_value_json,unit from product_variables')}
V=collections.defaultdict(lambda:dict(min=9e9,max=-9e9,val=0,tot=0,fuera=0,u=set(),e=set(),c=collections.Counter())); P=collections.defaultdict(lambda:{t:[None]*len(F) for t in T}); D={}; coh=dict(DMP_mayor_GDMP=0,razon=[]); fi={x:i for i,x in enumerate(F)}
for ind,ob,vid,dt,pay,enc in d.execute('select indicator,observed_at,variable_id,native_dtype,payload_blob,encoding_json from satellite_observations order by observed_at,indicator'):
    b=zlib.decompress(pay); e=json.loads(enc); k=np.dtype(dt).itemsize
    if e.get('byte_groups',1)>1: b=np.frombuffer(b,'u1').reshape(k,-1).T.tobytes()
    assert hashlib.sha256(b).hexdigest()==e['raw_sha256']; x=np.frombuffer(b,dt); s,o,nul,un,_=E[vid]; ok=x!=nul; y=x*s+o; v=V[ind]; v['u'].add(un); v['e'].add((s,o,nul)); v['tot']+=len(x); v['val']+=int(ok.sum())
    if ok.any(): v['min'],v['max']=min(v['min'],float(y[ok].min())),max(v['max'],float(y[ok].max()))
    if ind in LIM: v['fuera']+=int(((y<LIM[ind][0]-1e-9)|(y>LIM[ind][1]+1e-9))[ok].sum())
    if ind.endswith('QFLAG'): v['c'].update(x[ok].tolist())
    if ind in('DMP','GDMP'): D.setdefault(ob,{})[ind]=(y,ok)
    if ob in D and len(D[ob])==2:
        (u,m),(z,l)=D[ob]['DMP'],D[ob]['GDMP']; m=m&l; coh['DMP_mayor_GDMP']+=int((u>z+1e-9)[m].sum()); m=m&(z>0); coh['razon'].append(float((u[m]/z[m]).mean())); del D[ob]
    if ind in LIM:
        for t in T:
            p=PX[t]; g=W[t]*ok[p]
            if g.sum()>0: P[ind][t][fi[ob[:10]]]=float((y[p]*g).sum()/g.sum())
dif={}
for k in LIM:
    for t in T:
        z=[(a,b) for a,b in zip(J['v'][k][t],P[k][t]) if a is not None and b is not None]; A=np.array(z); dif.setdefault(k,{})[t]=dict(n=len(z),simple=round(float(A[:,0].mean()),3),ponderada=round(float(A[:,1].mean()),3),dif_pct=round(float((A[:,0].mean()/A[:,1].mean()-1)*100),1),dif_max=round(float(abs(A[:,0]-A[:,1]).max()),3),r=round(float(np.corrcoef(A.T)[0,1]),3))
# una media de diez días no debería saltar: cambios entre fechas seguidas mayores que la mitad del rango físico
sal={k:{t:sum(abs(x-y)>LIM[k][1]*.35 for x,y in zip(P[k][t],P[k][t][1:]) if x is not None and y is not None) for t in T} for k in('LAI','FAPAR','FCover')}
niv=collections.Counter(J['niv']); out=dict(consulta='2027-01-01',fechas=len(F),esperadas=len(esp),faltan=[x for x in esp if x not in F],primera=F[0],ultima=F[-1],niveles=dict(niv),provisionales=[[f,v] for f,v in zip(F,J['niv']) if v!='RT6'],variables={k:dict(unidad=sorted(v['u']),escala=sorted(v['e'],key=str),min=round(v['min'],3),max=round(v['max'],3),validos=v['val'],posibles=v['tot'],validos_pct=round(v['val']/v['tot']*100,2),fuera_de_limites=v['fuera'],codigos=dict(v['c'].most_common(8))) for k,v in sorted(V.items())},coherencia=dict(DMP_mayor_GDMP=coh['DMP_mayor_GDMP'],razon_DMP_GDMP=[round(min(coh['razon']),4),round(max(coh['razon']),4)]),cobertura=cob,diferencia=dif,saltos={k:sum(v.values()) for k,v in sal.items()})
# mes a mes: la cifra publicada en DeltaX-MRV es la media simple de sus tres fechas; aquí se rehace con el peso de las parcelas, se compara con Sentinel-2 y con el ajuste de CO2
X=json.loads((R/'fuentes/x.json').read_text()); C,S2=X['clms'],X['s2']; mes=lambda v:[(lambda z:sum(z)/len(z) if z else None)([a for f,a in zip(F,v) if f[:7]==m and a is not None]) for m in C['m']]
M={k:{t:mes(P[k][t]) for t in T} for k in LIM}; r=lambda a,b:(lambda A:round(float(np.corrcoef(A.T)[0,1]),2) if len(A)>11 else None)(np.array([(x,y) for x,y in zip(a,b) if x is not None and y is not None]))
igual=max(abs(a-b)/LIM[k][1] for k in LIM for t in T for a,b in zip(mes(J['v'][k][t]),C['v'][k][t]) if a is not None and b is not None); out['mensual_publicado_igual_a_media_simple']=round(igual,5)
i2={m:i for i,m in enumerate(S2['m'])}; nd=lambda t:[S2['v']['NDVI'][t][i2[m]] if m in i2 else None for m in C['m']]
out['territorios']={t:dict(r_LAI_NDVI_simple=r(C['v']['LAI'][t],nd(t)),r_LAI_NDVI_ponderada=r(M['LAI'][t],nd(t)),fechas_con_valor=sum(z is not None for z in P['LAI'][t]),sin_observacion_propia=sum(z is not None and z<1 for z in J['v']['LAI_NOBS'][t]),observaciones_por_fecha=round(float(np.mean([z for z in J['v']['LAI_NOBS'][t] if z is not None])),1),error_LAI=round(float(np.mean([z for z in J['v']['LAI_RMSE'][t] if z is not None])),2),cambio_ajuste_CO2_pct=round((sum(b for a,b in zip(C['v']['GDMP'][t],M['GDMP'][t]) if a and b)/sum(a for a,b in zip(C['v']['GDMP'][t],M['GDMP'][t]) if a and b)-1)*100,1)) for t in T}
print('mensual publicado frente a media simple',igual); [print(t,v) for t,v in out['territorios'].items()]
(R.parent/'salida/revision_copernicus.json').write_text(json.dumps(out,ensure_ascii=False,indent=1))
(R/'fuentes/hojas_ponderadas.json').write_text(json.dumps({'f':F,'m':C['m'],'mes':{k:{t:[None if z is None else round(z,1 if 'DMP' in k else 3) for z in M[k][t]] for t in T} for k in LIM},'ha':{t:cob[t]['ha_parcelas'] for t in T},'v':{k:{t:[None if z is None else round(z,1 if 'DMP' in k else 3) for z in P[k][t]] for t in T} for k in LIM}},separators=(',',':')))
print({k:out[k] for k in('fechas','esperadas','faltan','niveles','coherencia','saltos')}); 
