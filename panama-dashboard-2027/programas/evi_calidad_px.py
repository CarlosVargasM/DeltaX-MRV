"""Relectura de todas las imágenes Sentinel-2 ya usadas: calidad del EVI píxel a píxel. Solo lee; no cambia observaciones.
Por imagen, parcela y celda H3 guarda el número de píxeles y las sumas de EVI, NDVI y azul para cada combinación de alertas, y contrasta el total con la observación original del motor de DeltaX-MRV.
Alertas: 1 bruma (HOT, Fmask) · 2 divisor < 0,5 · 4 fuera de −0,2 a 1 (MOD13) · 8 probabilidad de nube ≥ 20 % · 16 ≥ 40 % · 32 imagen sin capa de probabilidad de nube.
Uso: evi_calidad_px.py <carpeta s2> <caché de observaciones_s2.py> <salida> [territorio...]"""
import json,pickle,sys,os,time,math
from concurrent.futures import ProcessPoolExecutor,ThreadPoolExecutor,wait
from pathlib import Path
import numpy as np
H,OB,OUT=map(Path,sys.argv[1:4]); sys.path.insert(0,str(H/'engine')); os.environ['AWS_NO_SIGN_REQUEST']='YES'
import h3,rasterio
from rasterio.features import geometry_mask,geometry_window
from rasterio.warp import transform_geom,Resampling
from rasterio.vrt import WarpedVRT
from pyproj import Transformer
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
from sentinel_ndvi import physical
from sentinel_indices import SCL_ALLOWED
from parcel_indices import clusters
ENV=dict(GDAL_HTTP_TIMEOUT='45',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR')
CAT={}
def item(s,ym):
    f=H/'cat'/f'v0-{s}.json'
    if f.exists():
        i=json.loads(f.read_text()); b=float(i['properties']['s2:processing_baseline']); d=0. if i['properties'].get('earthsearch:boa_offset_applied') or b<4 else -.1
        for a in i['assets'].values():
            for q in a.get('raster:bands',[]):
                if q.get('offset') is not None: q['offset']=d
        return i
    z=s.split('_')[1][1:4]
    if (z,ym) not in CAT:
        CAT.clear() if len(CAT)>6 else None; CAT[z,ym]={i['id']:i for i in json.loads((H/f'cat/{z}-{ym}.json').read_text())}
    return CAT[z,ym][s]
RED=None
def lee(i,k,crs,tr,w,h):
    for n in range(4):
        try:
            with rasterio.Env(**ENV),rasterio.open(i['assets'][k]['href']) as s,WarpedVRT(s,crs=crs,transform=tr,width=w,height=h,dtype='float32',nodata=float('nan'),resampling=Resampling.nearest) as v: a=v.read(1,masked=True).astype('float64').filled(np.nan)
            return a if k in('scl','cloud') else physical(a,i['assets'][k])
        except Exception as e:
            if n==3: raise
            time.sleep(2*(n+1))
def unidades(grupo,crs,tr,w,h):
    """Píxeles de cada parcela y su celda H3, con la misma regla del motor: el centro del píxel cae dentro."""
    px=[]; un=[]; U=[]
    for f in grupo:
        m=geometry_mask([transform_geom('EPSG:4326',crs,f['geometry'])],out_shape=(h,w),transform=tr,invert=True); iy,ix=np.nonzero(m)
        if not len(iy): continue
        x,y=rasterio.transform.xy(tr,iy,ix,offset='center'); lo,la=Transformer.from_crs(crs,'EPSG:4326',always_xy=True).transform(x,y); c=np.array([h3.latlng_to_cell(float(a),float(b),10) for a,b in zip(la,lo)])
        for q in np.unique(c): z=c==q; px.append(iy[z]*w+ix[z]); un.append(np.full(z.sum(),len(U))); U.append((str(f['id']),str(q),int(z.sum())))
    return (np.concatenate(px),np.concatenate(un),U) if px else (None,None,[])
def territorio(t):
    fs=json.loads((H/'par'/f'{t}.geojson').read_text())['features']; G=[(k,g,unary_union([shape(f['geometry']) for f in g])) for k,g in clusters(fs)]; MEM={}; res=[]; T0=time.time(); io=ThreadPoolExecutor(40); es=ThreadPoolExecutor(8)
    for p in sorted(OB.glob(f'{t}-*.pkl')):
        o=OUT/p.name; ym=p.stem[-7:]
        if o.exists(): continue
        S,_,P,_=pickle.loads(p.read_bytes()); R=[]; IT={s:item(s,ym) for s in S}; FO={s:shape(i['geometry']) for s,i in IT.items()}
        def una(a):
            s,(key,g,u)=a; i=IT[s]
            if not FO[s].intersects(u): return []
            with rasterio.Env(**ENV),rasterio.open(i['assets']['red']['href']) as r: crs=r.crs; w=geometry_window(r,[transform_geom('EPSG:4326',crs,mapping(u))],boundless=True); tr=r.window_transform(w)
            w,h=int(w.width),int(w.height); K=(key,str(crs),tuple(tr),w,h)
            if K not in MEM: MEM[K]=unidades(g,crs,tr,w,h)
            px,un,U=MEM[K]
            if not U: return []
            nub='cloud' in i['assets']; ks=['red','nir','blue','scl']+(['cloud'] if nub else []); J={k:io.submit(lee,i,k,crs,tr,w,h) for k in ks}; B={k:j.result().ravel()[px] for k,j in J.items()}
            r,n,b=B['red'],B['nir'],B['blue']; d=n+6*r-7.5*b+1
            with np.errstate(all='ignore'):
                ok=np.isin(B['scl'],SCL_ALLOWED)&np.isfinite(r)&np.isfinite(n)&np.isfinite(b)&(r>=0)&(n>=0)&(b>=0)&np.isfinite(d)&(d>1e-6); e=np.where(ok,2.5*(n-r)/np.where(ok,d,1),np.nan).astype(np.float32); nd=(n-r)/(n+r)
            c=np.nan_to_num(B['cloud']) if nub else np.zeros(len(r)); m=(1*(b-.5*r-.08>0)+2*(d<.5)+4*((e< -.2)|(e>1))+8*(c>=20)+16*(c>=40)+32*(not nub)).astype(int)
            k=un[ok]*64+m[ok]; N=np.bincount(k,minlength=len(U)*64); q=np.flatnonzero(N); E,V,A=[np.bincount(k,weights=np.asarray(x[ok],float),minlength=len(U)*64)[q] for x in(e,nd,b)]
            return [(s,U,q,N[q],E,V,A)]
        for z in es.map(una,[(s,g) for s in S for g in G]): R+=z
        # contraste con la observación original: píxeles válidos y suma por parcela
        tot={}
        for s,U,q,N,E,*_ in R:
            for a,n_,e_ in zip(q//64,N,E): z=tot.setdefault((s,U[a][0]),[0,0.]); z[0]+=int(n_); z[1]+=e_
        ig=mal=0; peor=0.
        for (s,pid),v in P.items():
            z=v[1]
            if not z: continue
            a=tot.get((s,pid),[0,0.]); dif=abs(a[1]-(z[0] or 0)); ok=a[0]==z[1] and dif<=1e-6*max(1,abs(z[0] or 0))+1e-3; ig+=ok; mal+=not ok; peor=max(peor,dif if not ok else 0)
        x=o.with_suffix('.tmp'); x.write_bytes(pickle.dumps({'S':S,'R':R,'iguales':ig,'distintas':mal,'peor':peor},protocol=5)); os.replace(x,o); res.append((ig,mal))
    return t,len(res),sum(r[0] for r in res),sum(r[1] for r in res),round(time.time()-T0)
if __name__=='__main__':
    OUT.mkdir(exist_ok=True); T=sys.argv[4:] or [f.stem for f in sorted((H/'par').glob('*.geojson'),key=lambda f:f.stat().st_size)]
    with ProcessPoolExecutor(int(os.environ.get("N","4"))) as e:
        for r in e.map(territorio,T[::-1]): print(*r,flush=True)
