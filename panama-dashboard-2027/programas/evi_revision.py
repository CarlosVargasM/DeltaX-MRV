"""Revisión de cada EVI mensual por celda mayor que 1, hasta las bandas originales. No cambia ningún dato ni el motor: solo lee.
Rango de referencia: el producto EVI de la NASA (MOD13) declara válido de −0,2 a 1,0. El motor de DeltaX-MRV no recorta el EVI y solo exige un denominador mayor que 0,000001.
Para cada registro: observaciones del mes, imagen que lo causa, valores digitales, escala, reflectancia, clase de la escena y denominador de cada píxel; el EVI se vuelve a calcular y se compara con el guardado.
Uso: evi_revision.py <carpeta s2> <caché de observaciones_s2.py> -> fuentes/evi_revision.json, salida/evi_revision.{md,csv} y salida/evi_revision_pixeles.csv"""
import csv,gzip,json,sys,pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
H=Path(sys.argv[1]); OB=Path(sys.argv[2]); R=Path(__file__).resolve().parents[1]; F=R/'fuentes'; O=R.parent/'salida'; sys.path.insert(0,str(H/'engine'))
import h3,rasterio
from rasterio.features import geometry_mask,geometry_window
from rasterio.warp import transform_geom
from pyproj import Transformer
from sentinel_ndvi import physical
from sentinel_indices import SCL_ALLOWED
Q='passes_coverage_screen'; BN=('blue','red','nir'); CL={4:'vegetación',5:'suelo sin vegetación',6:'agua',7:'sin clasificar'}
def item(s,ym):
    f=H/'cat'/f'v0-{s}.json'
    if f.exists():
        i=json.loads(f.read_text()); b=float(i['properties']['s2:processing_baseline']); d=0. if i['properties'].get('earthsearch:boa_offset_applied') or b<4 else -.1
        for a in i['assets'].values():
            for q in a.get('raster:bands',[]):
                if q.get('offset') is not None: q['offset']=d
        return i
    z=s.split('_')[1][1:4]; return next(i for i in json.loads((H/f'cat/{z}-{ym}.json').read_text()) if i['id']==s)
def pixeles(it,geom,cell):
    with rasterio.Env(GDAL_HTTP_TIMEOUT='45',GDAL_HTTP_MAX_RETRY='3',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
        with rasterio.open(it['assets']['red']['href']) as ref:
            g=transform_geom('EPSG:4326',ref.crs,geom); w=geometry_window(ref,[g],boundless=True); tr=ref.window_transform(w); n=(int(w.height),int(w.width)); crs=ref.crs
        iy,ix=np.nonzero(geometry_mask([g],out_shape=n,transform=tr,invert=True)); x,y=map(np.atleast_1d,rasterio.transform.xy(tr,iy,ix)); D={}
        for k in(*BN,'scl'):
            with rasterio.open(it['assets'][k]['href']) as s: D[k]=np.array([v[0] for v in s.sample(list(zip(x,y)))],float)
    lo,la=Transformer.from_crs(crs,'EPSG:4326',always_xy=True).transform(x,y); P={k:physical(D[k],it['assets'][k]) for k in BN}; o=[]
    for i,(a,b) in enumerate(zip(la,lo)):
        if h3.latlng_to_cell(float(a),float(b),10)!=cell: continue
        z,r,n_=(float(P[k][i]) for k in BN); den=n_+6*r-7.5*z+1; c=int(D['scl'][i]); u=c in SCL_ALLOWED and min(z,r,n_)>=0 and den>1e-6
        o.append([round(float(a),6),round(float(b),6),*[int(D[k][i]) for k in BN],round(z,4),round(r,4),round(n_,4),c,round(den,6),round(2.5*(n_-r)/den,4) if u else None])
    return o
def uno(a):
    t,ym,cell,val=a; G={str(f['id']):f['geometry'] for f in json.loads((H/'par'/f'{t}.geojson').read_text())['features']}; d=H/'resu'/t/ym; L=[]; ND={}
    for l in gzip.open(d/'observations.jsonl.gz','rt'):
        if cell not in l or ('"EVI"' not in l and '"NDVI"' not in l): continue
        r=json.loads(l); c=r['hexagons'].get(cell)
        if c and c['quality']==Q:
            if r['indicator']=='NDVI': ND[r['scene'],r['parcel_id']]=c['mean']
            else: L.append((c['mean'],r['scene'],r['datetime'],r['parcel_id'],c['valid_pixels'],r['radiometry_status']))
    m=max(L) if val>0 else min(L); it=item(m[1],ym); px=pixeles(it,G[m[3]],cell); u=[p for p in px if p[-1] is not None]; e=np.array([p[-1] for p in u]); az=float(np.median([p[5] for p in u])); de=np.array([p[9] for p in u])
    dias={}   # mejor imagen de cada día para la misma parcela: así promedia el motor
    for v,s,f,p,n,_ in L:
        if p==m[3]: dias.setdefault(f[:10],[]).append((n,s,v))
    dv={k:max(v)[2] for k,v in dias.items()}; otros=[v for k,v in dv.items() if k!=m[2][:10]]; nd=ND.get((m[1],m[3])); ndo=[ND[q[1],q[3]] for q in L if q[3]==m[3] and q[2][:10]!=m[2][:10] and (q[1],q[3]) in ND]
    causa='nube' if val<0 else 'bruma' if az>.15 or (de<.5).mean()>.1 else 'pixel_brillante' if (de<.5).any() else 'bruma_leve' if az>.06 else 'vegetacion_densa'
    b=it['assets']['blue']['raster:bands'][0]
    return dict(territorio=t,mes=ym,celda=cell,evi_mensual=val,imagen=m[1],fecha_hora_utc=m[2][:19],coleccion='sentinel-2-l2a' if (H/'cat'/f'v0-{m[1]}.json').exists() else 'sentinel-2-c1-l2a',parcela=m[3],evi_imagen=round(m[0],4),evi_recalculado=round(float(e.mean()),4),pixeles=len(u),escala=b['scale'],desfase=b['offset'],azul_mediana=round(az,4),denominador_minimo=round(float(de.min()),6),pixeles_denominador_menor_0_5=int((de<.5).sum()),evi_pixel_maximo=round(float(e.max()),3),clase_escena=', '.join(CL.get(c,str(c)) for c in sorted({p[8] for p in u})),nubes_de_la_escena_pct=round(it['properties'].get('eo:cloud_cover') or 0,1),otros_dias=[round(v,3) for v in otros],evi_sin_esa_imagen=round(float(np.mean(otros)),3) if otros else None,ndvi_imagen=None if nd is None else round(nd,3),ndvi_otros_dias=round(float(np.mean(ndo)),3) if ndo else None,radiometria=m[5],causa=causa,bandas={k:it['assets'][k]['href'] for k in(*BN,'scl')}),px
if __name__=='__main__':
    C=json.loads(gzip.decompress((F/'celdas_hist.json.gz').read_bytes())); k=C['indices'].index('EVI'); M=json.loads((F/'celdas_meses.json').read_text()); q=M['indices'].index('EVI')
    A=[(t,m,C['celdas'][t][i],x/1000) for t,Z in C['t'].items() for m,v in Z.items() for i,x in enumerate(v[k]) if x is not None and not -200<=x<=1000]+[(t,m,C['celdas'][t][i],c[q]) for t,Z in M['t'].items() for m,v in Z.items() for i,c in enumerate(v) if c[q] is not None and not -.2<=c[q]<=1]
    with ThreadPoolExecutor(12) as e: Z=list(e.map(uno,A))
    Z.sort(key=lambda z:-z[0]['evi_mensual']); r=[z[0] for z in Z]; assert all(abs(x['evi_imagen']-x['evi_recalculado'])<=.002+.0002*x['evi_imagen'] for x in r),[(x['celda'],x['evi_imagen'],x['evi_recalculado']) for x in r if abs(x['evi_imagen']-x['evi_recalculado'])>.002]
    (F/'evi_revision.json').write_text(json.dumps({'referencia':'MOD13, rango válido de EVI: -0,2 a 1,0','registros':r},ensure_ascii=False,separators=(',',':')))
    K=[c for c in r[0] if c not in('bandas','otros_dias')]
    with open(O/'evi_revision.csv','w',newline='') as f: w=csv.writer(f,lineterminator='\n'); w.writerow(['n',*K,'evi_otros_dias','banda_azul','banda_roja','banda_infrarroja','clases']); w.writerows([i+1,*[x[c] for c in K],' '.join(map(str,x['otros_dias'])),*x['bandas'].values()] for i,x in enumerate(r))
    vis=set()
    with open(O/'evi_revision_pixeles.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n'); w.writerow(['imagen','celda_h3','latitud','longitud','nd_azul','nd_rojo','nd_infrarrojo','azul','rojo','infrarrojo','clase_scl','denominador','evi'])
        for x,px in Z:
            if (x['imagen'],x['celda'],x['parcela']) not in vis: vis.add((x['imagen'],x['celda'],x['parcela'])); w.writerows([x['imagen'],x['celda'],*p] for p in px)
    from collections import Counter
    print(len(r),Counter((x['causa'],x['evi_mensual']>1.54) for x in r),len({(x['mes'],x['celda']) for x in r}),'celdas-mes distintas',len({x['imagen'] for x in r}),'imágenes'); [print(x['territorio'],x['mes'],x['celda'],x['evi_mensual'],x['imagen'],x['evi_imagen'],x['azul_mediana'],x['denominador_minimo'],x['causa'],x['evi_sin_esa_imagen'],x['ndvi_imagen'],x['ndvi_otros_dias']) for x in r]
