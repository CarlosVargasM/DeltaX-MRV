"""Agrega los meses nuevos del territorio completo (círculos de las 25 cooperativas) a las dos tablas publicadas. Lo llama monthly-history.yml, después de las parcelas.
Usa el motor existente de la Tarea 7 sin modificarlo y pide solo las imágenes que la tabla no tiene, solo dentro del círculo. Los meses cerrados no se tocan.
  actualizar_circulos.py pendientes [AAAA-MM-DD]                        meses terminados sin cerrar
  actualizar_circulos.py extraer <carpeta engine> <mes> <salida> [cooperativas]   baja y guarda; deja un .npz y un .json por cooperativa
  actualizar_circulos.py unir <salida> <mes>                            suma las imágenes y calcula ese mes
  actualizar_circulos.py catalogar <commit con las tablas>              actualiza huellas, direcciones y período"""
import csv,gzip,hashlib,io,json,sys,time,contextlib,collections,sqlite3
from datetime import date,timedelta
from pathlib import Path
P=Path(__file__).resolve().parent.parent; D=P/'datos/cientificos'; MES=D/'indicadores_circulos.csv'; IMG=D/'circulos_por_imagen.csv.gz'; META=D/'metadatos.json'
IDX=['NDVI','EVI','SAVI','NDRE','NDMI','NBR']; PARTES=[('vegetación_pct','vegetacion_ha'),('suelo_sin_vegetación_pct','suelo_sin_vegetacion_ha'),('agua_pct','agua_ha')]; VISTO=70; ESPERA=3
CORTE=('HTTP 401','HTTP 402','HTTP 403','HTTP 429'); VACIA=('No actual pixels','provenance mismatch'); sha=lambda b:hashlib.sha256(b).hexdigest()
def leer(f): b=f.read_bytes(); R=csv.DictReader(io.StringIO((gzip.decompress(b) if f.suffix=='.gz' else b).decode())); return R.fieldnames,list(R)
def escribir(f,c,R):
    s=io.StringIO(); w=csv.DictWriter(s,c,lineterminator='\n'); w.writeheader(); w.writerows(R); b=s.getvalue().encode(); f.write_bytes(gzip.compress(b,9,mtime=0) if f.suffix=='.gz' else b)
n=lambda x,d:'' if x is None else str(round(x,d))
def cerrado(): return json.loads(META.read_text())['tablas'][MES.name].get('cerrado_hasta','2026-11')   # diciembre de 2026 se leyó el día 10: está incompleto
def sigue(m): y,k=map(int,m.split('-')); return f'{y+k//12}-{k%12+1:02d}'
def pendientes(hoy=None):
    h=(date.fromisoformat(hoy) if hoy else date.today())-timedelta(ESPERA); fin=f'{h.year}-{h.month:02d}'; m=sigue(cerrado()); o=[]   # tres días de espera: Copernicus tarda en publicar las últimas imágenes
    while m<fin: o.append(m); m=sigue(m)
    return o
def compacta(db,inf,sal):
    """Copia exacta de los píxeles: reflectancia ×10.000 (int16; -32768 sin dato), clase del suelo y una rejilla por recuadro."""
    import numpy as np
    q={}
    with contextlib.closing(sqlite3.connect(db)) as c:
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        for x in inf:
            p,res=x['catalog_product'],x['resolution_m']; F=c.execute('SELECT lat,lon,scl,data_mask,area_ha,bands_json FROM task7_pixels WHERE product_id=? AND resolution_m=? ORDER BY lat DESC,lon',(p,res)).fetchall(); assert len(F)==x['pixel_count'],p
            k=['B02','B04','B08'] if res==10 else ['B05','B08','B11','B12']; b=json.loads('['+','.join(f[5] for f in F)+']'); v=np.array([[np.nan if y[a] is None else y[a] for a in k] for y in b],float); d=np.rint(v*1e4); assert not (abs(v-d/1e4)>1e-6).any()
            g=np.array([[f[0],f[1],f[4]] for f in F]); G=f"rejilla|{p.split('_')[5]}|{res}"; assert G not in q or np.array_equal(q[G],g); q[G]=g
            q[f'{p}|{res}|'+','.join(k)]=np.where(np.isnan(d),-32768,d).astype('int16'); q[f'{p}|{res}|SCL']=np.array([[f[2],f[3]] for f in F],'uint8')
    np.savez_compressed(sal,**q)
def extraer(engine,mes,salida,coops=None):
    sys.path.insert(0,str(engine)); import task7_cdse_extract as X
    O=Path(salida); O.mkdir(parents=True,exist_ok=True); _,T=leer(MES); ha={r['territorio']:float(r['superficie_ha']) for r in T}; _,I=leer(IMG); ya={(r['territorio'],r['producto']) for r in I}
    # El motor pide permiso y catálogo en cada llamada: se guarda la respuesta. El mes autorizado pasa a ser el que se pide; su política guardada no cambia.
    pol,tok,cat=X.policy,X.token,X.catalog; T0=[None,0]; lista={}; uno=[None]; coop=[None]
    def token(p):
        if time.time()-T0[1]>400: T0[:]=[tok(p),time.time()]
        return T0[0]
    def catalogo(acc,geo,a,b,p):
        if coop[0] not in lista: lista[coop[0]]=cat(acc,geo,a,b,p)
        return [i for i in lista[coop[0]] if i['id']==uno[0]] if uno[0] else []
    X.policy=lambda *a,**k:{**pol(*a,**k),'end_month':max(mes,pol(*a,**k)['end_month'])}; X.token=token; X.catalog=catalogo
    def llama(db,k,quiero):
        uno[0]=quiero; coop[0]=k; d=O/'_motor'
        for i in range(3):
            sys.argv=['x','--db',str(db),'--cooperative',k,'--month',mes,'--out',str(d)]
            with contextlib.redirect_stdout(io.StringIO()): X.main()
            r=json.loads((d/'extraction.json').read_text()); e=r.get('error','')
            if not e or any(c in e for c in CORTE+VACIA): return r,e
            time.sleep(20*(i+1))
        return r,e
    for k in coops or sorted(ha):
        if (O/f'{k}.json').exists(): continue
        db=O/f'{k}.sqlite'; db.unlink(missing_ok=True); r,e=llama(db,k,None)
        if e: raise SystemExit(f'{k} {mes}: {e[:300]}')
        with contextlib.closing(sqlite3.connect(db)) as c: a=c.execute('SELECT area_ha FROM task7_areas WHERE cooperative_id=?',(k,)).fetchone()[0]
        if abs(a-ha[k])>1e-9: raise SystemExit(f'{k}: el maestro declara {a} ha y la serie usa {ha[k]}. No se mezclan: requiere revisión')
        A=[]; vac=[]
        for p in sorted(lista[k],key=lambda i:(i['properties']['datetime'],i['id'])):
            if (k,p['id']) in ya: continue
            r,e=llama(db,k,p['id'])
            if any(c in e for c in VACIA) or 'No catalog product overlaps' in e: vac.append(p['id']); continue   # imagen del borde, sin datos en el círculo
            if e: raise SystemExit(f"{k} {p['id']}: {e[:300]}")
            A+=r['acquisitions']
        if A: compacta(db,A,O/f'{k}.npz')
        db.unlink(); (O/f'{k}.json').write_text(json.dumps(dict(territorio=k,mes=mes,catalogo=[i['id'] for i in lista[k]],sin_datos=vac,acquisitions=A),ensure_ascii=False)); print(k,mes,len(lista[k]),'en catálogo;',len(A)//2,'nuevas;',len(vac),'sin datos en el círculo',flush=True)
def fila_imagen(k,m,x):
    s={a:float(b) for a,b in x['scl_area_ha'].items()}; r=dict(territorio=k,mes=m,fecha=x['observed_at'],producto=x['catalog_product'],resolucion_m=str(x['resolution_m']),despejado_pct=n(100*(s['4']+s['5']+s['6'])/sum(s.values()),2),vegetacion_ha=n(s['4'],3),suelo_sin_vegetacion_ha=n(s['5'],3),agua_ha=n(s['6'],3))
    for i in IDX: q=x['indicators'].get(i); r[i]=n(q['mean'],5) if q else ''; r[i+'_pixeles']=str(q['valid_pixels']) if q else ''
    return r
def mensual(k,m,L,ha):
    """Mismas reglas publicadas: imágenes con 70 % despejado, índices ponderados por píxeles de vegetación, partes de la superficie a 20 m."""
    ok=[x for x in L if float(x['despejado_pct'])>=VISTO]; o=[]; base=dict(territorio=k,mes=m,ambito='territorio completo',superficie_ha=ha)
    for i in IDX:
        a=[(float(x[i]),int(x[i+'_pixeles']),x['fecha'][:10]) for x in ok if x[i]!='' and int(x[i+'_pixeles'])]; w=sum(b for _,b,_ in a)
        o.append({**base,'variable':i,'valor':n(sum(v*b for v,b,_ in a)/w,5) if a else '','unidad':'índice','pixeles_usados':'solo vegetación','fechas':str(len({d for *_,d in a})),'estado':'calculado' if a else 'falta recuperar' if not L else 'sin vegetación despejada' if ok else 'nubes'})
    c=[x for x in ok if x['resolucion_m']=='20']; t={h:sum(float(x[h]) for x in c) for _,h in PARTES}; w=sum(t.values())
    for v,h in PARTES: o.append({**base,'variable':v,'valor':n(100*t[h]/w,2) if w else '','unidad':'% de lo observado','pixeles_usados':'todo lo despejado','fechas':str(len({x['fecha'][:10] for x in c})),'estado':'calculado' if w else 'falta recuperar' if not L else 'nubes'})
    return o
def unir(salida,mes):
    assert mes==sigue(cerrado()),f'{mes} no es el mes que sigue'
    ci,I=leer(IMG); cm,M=leer(MES); ha={r['territorio']:r['superficie_ha'] for r in M}; antes=[r for r in M if r['mes']!=mes]; ya={(r['territorio'],r['producto'],r['resolucion_m']) for r in I}; nuevas=0
    J={k:json.loads((Path(salida)/f'{k}.json').read_text()) for k in ha}   # las 25 o ninguna
    for k,j in J.items():
        assert j['mes']==mes
        for x in j['acquisitions']:
            r=fila_imagen(k,mes,x); assert (k,r['producto'],r['resolucion_m']) not in ya; I.append(r); nuevas+=1
    I.sort(key=lambda r:(r['territorio'],r['mes'],r['fecha'],int(r['resolucion_m']))); N=[f for k in ha for f in mensual(k,mes,[r for r in I if r['territorio']==k and r['mes']==mes],ha[k])]
    T=sorted(antes+N,key=lambda r:(r['territorio'],r['mes'])); assert [r for r in T if r['mes']!=mes]==antes and len(T)==len(antes)+9*len(ha); escribir(IMG,ci,I); escribir(MES,cm,T)
    md=json.loads(META.read_text())
    for f,q in((MES.name,len(T)),(IMG.name,len(I))): md['tablas'][f].update(filas=q,periodo=f'2024-12 a {mes}',cerrado_hasta=mes)
    META.write_text(json.dumps(md,ensure_ascii=False,indent=1)); print(json.dumps(dict(mes=mes,filas_por_imagen_nuevas=nuevas,estados=collections.Counter(r['estado'] for r in N)),ensure_ascii=False))
def catalogar(commit):
    C=P/'consumo/catalogo.json'; c=json.loads(C.read_text()); md=json.loads(META.read_text())['tablas']; F=P/'manifiesto_cientifico.json'; man=json.loads(F.read_text())
    for f in(MES,IMG):
        b=f.read_bytes(); a,=[a for a in c['archivos'] if a['ruta']=='datos/cientificos/'+f.name]; a.update(bytes=len(b),sha256=sha(b),filas=md[f.name]['filas'],periodo=md[f.name]['periodo'],url=f'https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/{commit}/panama-dashboard-2027/datos/cientificos/{f.name}')
    C.write_text(json.dumps(c,ensure_ascii=False,indent=1))
    for x in man: b=(P/x['archivo']).read_bytes(); x.update(bytes=len(b),sha256=sha(b))
    F.write_text(json.dumps(man,ensure_ascii=False,indent=1))
if __name__=='__main__':
    o,*a=sys.argv[1:]
    if o=='pendientes': print(' '.join(pendientes(*a)))
    elif o=='extraer': extraer(a[0],a[1],a[2],a[3:])
    elif o=='unir': unir(*a)
    elif o=='catalogar': catalogar(*a)
    else: raise SystemExit(__doc__)
