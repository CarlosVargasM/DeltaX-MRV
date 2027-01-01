"""Recuento independiente de la historia Sentinel-2: 28 territorios por 84 meses. Lee los archivos originales línea por línea; no usa el motor ni los resúmenes salvo para contrastarlos.
Uso: certifica_historia.py <carpeta s2> [partes] -> salida/integridad_historica.{json,csv} y salida/integridad_historica_archivos.csv (SHA-256 de cada archivo)"""
import csv,gzip,hashlib,json,re,sys
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H=Path(sys.argv[1]); R=Path(__file__).resolve().parents[1]; O=R.parent/'salida'; Q0='passes_coverage_screen'; IND={'NDVI','EVI','SAVI','NDRE','NDMI','NBR'}
MES=[f'{y}-{m:02d}' for y in range(2020,2027) for m in range(1,13)]
def uno(a):
    t,ym,NP,PID=a; d=H/'resu'/t/ym; raw=(d/'observations.jsonl.gz').read_bytes(); mj=(d/'month.json').read_bytes(); m=json.loads(mj); e=Counter(); V=set(); SC=Counter(); PAR=set(); DI=set(); dup=0; q=Counter(); raro=0
    tx=gzip.decompress(raw)
    for l in tx.splitlines():
        r=json.loads(l); k=(r['parcel_id'],r['indicator'],r['scene']); dup+=k in V; V.add(k); SC[r['scene']]+=1; PAR.add(r['parcel_id']); DI.add(r['datetime'][:10])
        if r['datetime'][:7]!=ym: e['fuera_de_mes']+=1
        if r['indicator'] not in IND: e['indice_desconocido']+=1
        if r['parcel_id'] not in PID: e['parcela_ajena']+=1
        W=r['parcel']; x=W.get('mean'); q[W['quality']]+=1
        if x is not None and not -1<=x<=1: raro+=1
        for h in(W,*r['hexagons'].values()):
            v,c=h['valid_pixels'],h['aoi_pixels']
            if not 0<=v<=c or (v and abs(h['sum']/v-h['mean'])>1e-9) or (h['quality']==Q0 and (v<5 or v/c<.7-1e-9)): e['conteo_incoherente']+=1
    for s in SC:   # la imagen debe existir en el catálogo público y ser de ese mes
        i=s.find(ym.replace('-',''))
        if i<0: e['fecha_de_imagen']+=1
    n=len(V)+dup
    return t,ym,n,dup,len(PAR),len(SC),len(DI),sorted(SC),dict(q),dict(e),raro,hashlib.sha256(raw).hexdigest(),hashlib.sha256(mj).hexdigest(),len(raw),len(mj),hashlib.sha256(tx).hexdigest(),m.get('status')
if __name__=='__main__':
    P={f.stem:{str(x['id']) for x in json.loads(f.read_text())['features']} for f in sorted((H/'par').glob('*.geojson'))}; T=sorted(P); assert len(T)==28
    J=[(t,m,len(P[t]),P[t]) for t in T for m in MES]; faltan=[(t,m) for t,m,*_ in J if not (H/'resu'/t/m/'observations.jsonl.gz').exists()]
    with ProcessPoolExecutor() as e: Z=list(e.map(uno,[j for j in J if (j[0],j[1]) not in faltan],chunksize=12))
    CAT=defaultdict(set)
    for f in (H/'cat').glob('*.json'):
        j=json.loads(f.read_text())
        for i in(j if isinstance(j,list) else [j]): CAT[i['id']].add(i['properties']['datetime'][:10])
    ES={s for z in Z for s in z[7]}; sin=sorted(ES-set(CAT)); E=Counter(); Q=Counter(); [E.update(z[9]) or Q.update(z[8]) for z in Z]; HS=Counter(z[15] for z in Z if z[2])
    r={'territorios':len(T),'meses':len(MES),'archivos_esperados':len(J),'archivos_presentes':len(Z),'faltan':faltan,'observaciones':sum(z[2] for z in Z),'repetidas':sum(z[3] for z in Z),'contenidos_identicos_entre_archivos':sum(v-1 for v in HS.values()),'meses_sin_observaciones':[(z[0],z[1]) for z in Z if not z[2]],'imagenes_distintas':len(ES),'imagenes_fuera_del_catalogo':sin,'errores':dict(E),'calidad':dict(Q),'medias_de_parcela_fuera_de_menos1_a_1':sum(z[10] for z in Z),'parcelas':sum(len(v) for v in P.values()),
     'estado_mensual':dict(Counter(z[16] for z in Z)),'por_ano':{str(y):sum(z[2] for z in Z if z[1].startswith(str(y))) for y in range(2020,2027)},'por_territorio':{t:{'parcelas':len(P[t]),'parcelas_vistas_min':min(z[4] for z in Z if z[0]==t),'observaciones':sum(z[2] for z in Z if z[0]==t),'imagenes':len({s for z in Z if z[0]==t for s in z[7]}),'meses':sum(z[0]==t for z in Z)} for t in T}}
    (O/'integridad_imagenes.json').write_text(json.dumps(sorted(ES)))
    (O/'integridad_historica.json').write_text(json.dumps(r,ensure_ascii=False,indent=1))
    with open(O/'integridad_historica_archivos.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow('territorio,mes,observaciones,repetidas,parcelas_vistas,parcelas,imagenes,dias,sha256_observaciones,bytes_observaciones,sha256_resumen,bytes_resumen'.split(',')); w.writerows([z[0],z[1],z[2],z[3],z[4],len(P[z[0]]),z[5],z[6],z[11],z[13],z[12],z[14]] for z in Z)
    print({k:v for k,v in r.items() if k!='por_territorio'})
