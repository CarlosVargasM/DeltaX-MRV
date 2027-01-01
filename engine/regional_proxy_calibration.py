"""Expanded WorldCover proxy calibration, no production thresholds or independent truth."""
import json,math,os
from datetime import date
from pathlib import Path
import numpy as np,rasterio
from rasterio.features import geometry_window
from rasterio.warp import transform_geom
from affine import Affine
from shapely.geometry import shape,mapping,box
from shapely.ops import unary_union
import requests
from sentinel_ndvi import STAC,COLLECTION
from master_aoi import parcel_collection
from reference_parcel import clear_scene
from coverage_calibration_pilot import worldcover,read,bands,ratio
def calibrate(a,labels,code,good,gx,gy):
    # Pure proxy class samples; split by 1km spatial blocks, not random adjacent pixels.
    split=(gx+3*gy)%5==0
    good=good&np.isfinite(a)&np.isfinite(labels)&(labels>0)
    y=labels==code
    masks={"train":good&~split,"holdout":good&split}
    counts={s:{"positive":int((m&y).sum()),"negative":int((m&~y).sum()),"positive_blocks":len(np.unique((gx*100000+gy)[m&y]))} for s,m in masks.items()}
    if any(c["positive"]<30 or c["negative"]<30 or c["positive_blocks"]<2 for c in counts.values()):return {"status":"insufficient_proxy_labels","counts":counts}
    # Deterministic balanced score from sorted classes; no fitting on holdout.
    def arrays(m):return np.sort(a[m&y]),np.sort(a[m&~y])
    pos,neg=arrays(masks["train"])
    ts=np.unique(np.r_[np.quantile(pos,np.linspace(0,1,201)),np.quantile(neg,np.linspace(0,1,201))])
    def scores(p,n,v):return ((1-np.searchsorted(p,v,side="right")/len(p))+np.searchsorted(n,v,side="right")/len(n))/2
    ss=scores(pos,neg,ts);threshold=float(ts[int(np.argmax(ss))]);p,n=arrays(masks["holdout"])
    sensitivity=float(1-np.searchsorted(p,threshold,side="right")/len(p));specificity=float(np.searchsorted(n,threshold,side="right")/len(n))
    return {"status":"exploratory_proxy_only","threshold":threshold,"train_balanced_accuracy":float(ss.max()),"holdout_balanced_accuracy":float((sensitivity+specificity)/2),"holdout_sensitivity":sensitivity,"holdout_specificity":specificity,"counts":counts}
def main():
    out=Path("regional-proxy");out.mkdir(exist_ok=True)
    fs=parcel_collection(os.environ.get("TERRITORY") or None)["features"];u=unary_union([shape(f["geometry"]) for f in fs])
    WC=worldcover(u.representative_point())
    # The reference map is of 2021, so the scene must be of that year.
    sid=os.environ.get("SCENE") or clear_scene(u.representative_point(),date(2021,1,1),date(2021,12,31))[0]
    r=requests.get(STAC.rsplit("/",1)[0]+f"/collections/{COLLECTION}/items/{sid}",timeout=60);r.raise_for_status();item=r.json()
    report={"scene":sid,"reference":"ESA WorldCover 2021 annual 10 m","status":"not_completed","notes":["Annual proxy labels share Sentinel inputs; no field truth; no thresholds activated. SCL-only initial screen; residual cloud unvalidated.","Thresholds trained on one 2021 scene; spatial block holdout, not temporal validation.","Snow not expected in region; insufficient classes explicitly reported."]}
    with rasterio.Env(GDAL_HTTP_TIMEOUT="45",GDAL_HTTP_MAX_RETRY="2",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(item["assets"]["rededge1"]["href"]) as ref:
            g=shape(transform_geom("EPSG:4326",ref.crs,mapping(u)))
            local=g.envelope.buffer(3000).envelope.intersection(box(*ref.bounds));win=geometry_window(ref,[mapping(local)])
            W,H=int(win.width),int(win.height);crs=ref.crs
            from rasterio.windows import Window
            # Nine non-overlapping sampled windows of at most 8km by 8km.
            ww=min(400,W//3);hh=min(400,H//3)
            windows=[Window(int(win.col_off)+int(x),int(win.row_off)+int(y),ww,hh) for y in np.linspace(0,H-hh,3) for x in np.linspace(0,W-ww,3)]
            transforms=[ref.window_transform(z) for z in windows]
        pools={k:[] for k in ("MNDWI_water","BSI_bare","NDBI_built","NDSI_snow","NDWI_water")}
        from collections import Counter
        counts=Counter();processed=[]
        def add(k,x,labels,code,good,t):
            iy,ix=np.indices(x.shape)
            gx=np.floor((t.c+(ix+.5)*t.a)/1000).astype(np.int32);gy=np.floor((t.f+(iy+.5)*t.e)/1000).astype(np.int32)
            ok=good&np.isfinite(x)&np.isfinite(labels)&(labels>0)
            pools[k].append((x[ok],labels[ok],code,np.ones(int(ok.sum()),bool),gx[ok],gy[ok]))
        for t in transforms:
            w,h=ww,hh;t10=t*Affine.scale(.5,.5)
            try:
                wc=read(WC,crs,t10,2*w,2*h)
                children=wc.reshape(h,2,w,2).transpose(0,2,1,3).reshape(h,w,4)
                pure=np.where(np.isfinite(children).all(axis=-1)&(children.min(axis=-1)==children.max(axis=-1)),children[:,:,0],np.nan)
                b=bands(item,("nir","red","blue","green","swir16","scl"),crs,t,w,h)
                a=bands(item,("nir","green","scl"),crs,t10,2*w,2*h)
                n,r,g,bl,s=(b[k] for k in ("nir","red","green","blue","swir16"));good=np.isin(b["scl"],[4,5,6,11]);good10=np.isin(a["scl"],[4,5,6,11])
                v={"MNDWI_water":(ratio(g-s,g+s),80),"BSI_bare":(ratio(s+r-n-bl,s+r+n+bl),60),"NDBI_built":(ratio(s-n,s+n),50),"NDSI_snow":(ratio(g-s,g+s),70)}
                for k,(x,code) in v.items():add(k,x,pure,code,good,t)
                add("NDWI_water",ratio(a["green"]-a["nir"],a["green"]+a["nir"]),wc,80,good10,t10)
                counts.update({str(int(k)):int((pure==k).sum()) for k in np.unique(pure[np.isfinite(pure)])})
                processed.append({"origin":[t.c,t.f],"status":"success"});print(json.dumps(processed[-1]),flush=True)
            except Exception as ex:
                processed.append({"origin":[t.c,t.f],"status":"failed","error":str(ex)[:500]});print(json.dumps(processed[-1]),flush=True)
        result={}
        for k,parts in pools.items():
            if parts:
                z=list(zip(*parts));result[k]=calibrate(np.concatenate(z[0]),np.concatenate(z[1]),z[2][0],np.concatenate(z[3]),np.concatenate(z[4]),np.concatenate(z[5]))
            else:result[k]={"status":"no_samples"}
        report.update(status="proxy_calibration_completed" if any(x["status"]=="success" for x in processed) else "failed",windows=processed,window_grid20=[hh,ww],pure20_class_counts=dict(counts),results=result)
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main()
