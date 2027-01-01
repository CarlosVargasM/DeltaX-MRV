"""Exploratory GEDI/S2 calibration. Area-weighted footprint overlap; no deployment."""
import json,math,csv
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
import numpy as np,rasterio
from rasterio.features import geometry_window
from rasterio.warp import transform_geom,Resampling
from rasterio.vrt import WarpedVRT
from shapely.geometry import shape,mapping,Point,box
from shapely.ops import unary_union
from pyproj import Transformer
from sentinel_ndvi import discover,physical
from sentinel_indices import calculate,SPECS
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
CRS="EPSG:32616"
def read(item,key,crs,tr,w,h):
    a=item["assets"][key]
    with rasterio.open(a["href"]) as src:
        mode=Resampling.average if key=="nir" and abs(tr.a)>src.res[0]+1e-6 else Resampling.nearest
        with WarpedVRT(src,crs=crs,transform=tr,width=w,height=h,dtype="float32",nodata=float("nan"),resampling=mode) as v:
            raw=v.read(1,masked=True).astype("float64").filled(np.nan)
        return raw if key=="scl" else physical(raw,a)
def footprints(rows):
    tf=Transformer.from_crs("EPSG:4326",CRS,always_xy=True)
    return {r["shot_number"]:Point(*tf.transform(r["lon"],r["lat"])).buffer(12.5,quad_segs=24) for r in rows}
def scene_values(item,rows,geoms):
    out={r["shot_number"]:{} for r in rows}
    union=unary_union([geoms[r["shot_number"]] for r in rows])
    for refkey,names in (("red",NAMES[:3]),("rededge1",NAMES[3:])):
        with rasterio.open(item["assets"][refkey]["href"]) as ref:
            g=transform_geom(CRS,ref.crs,mapping(union))
            win=geometry_window(ref,[g],boundless=True);w,h=int(win.width),int(win.height)
            if w*h>500000:raise ValueError("footprint group too large")
            t=ref.window_transform(win);crs=ref.crs
        keys=set(k for n in names for k in SPECS[n][2])
        b={k:read(item,k,crs,t,w,h) for k in keys};scl=read(item,"scl",crs,t,w,h)
        arr={}
        for n in names:
            _,arr[n]=calculate(n,b,scl,np.ones((h,w),bool),return_pixels=True)
        for row in rows:
            sid=row["shot_number"];g=shape(transform_geom(CRS,crs,mapping(geoms[sid])))
            minx,miny,maxx,maxy=g.bounds
            c0,r0=(~t)*(minx,maxy);c1,r1=(~t)*(maxx,miny)
            weights=[]
            for iy in range(max(0,math.floor(r0)),min(h,math.ceil(r1))):
                for ix in range(max(0,math.floor(c0)),min(w,math.ceil(c1))):
                    x0,y0=t*(ix,iy);x1,y1=t*(ix+1,iy+1)
                    area=g.intersection(box(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1))).area
                    if area>0:weights.append((iy,ix,area))
            for n in names:
                good=[(float(arr[n][iy,ix]),a) for iy,ix,a in weights if np.isfinite(arr[n][iy,ix])]
                cov=sum(a for _,a in good)/g.area
                out[sid][n]={"value":sum(v*a for v,a in good)/sum(a for _,a in good) if good else None,"coverage":min(1.,cov),"native_pixels":len(good)}
    return out
def ridge_fit(X,y):
    mu=X.mean(axis=0);sd=X.std(axis=0);sd=np.where(sd>1e-8,sd,1)
    z=(X-mu)/sd;z=np.column_stack([np.ones(len(z)),z]);reg=np.eye(z.shape[1])*1.;reg[0,0]=0
    beta=np.linalg.solve(z.T@z+reg,z.T@y)
    return mu,sd,beta
def predict(model,X):
    mu,sd,b=model;return np.maximum(0,b[0]+((X-mu)/sd)@b[1:])
def metrics(y,p,base):
    e=p-y;ss=((y-y.mean())**2).sum()
    return {"n":len(y),"rmse":float(np.sqrt(np.mean(e*e))),"mae":float(np.mean(abs(e))),"bias":float(e.mean()),"r2":float(1-(e*e).sum()/ss) if ss else None,"baseline_rmse":float(np.sqrt(np.mean((base-y)**2)))}
def cv(rows,which,group_key):
    y=np.array([r["agbd"] for r in rows]);X=np.array([[r["indices"][n]["value"] for n in which] for r in rows]);groups=np.array([r[group_key] for r in rows]);u=np.unique(groups)
    if len(rows)<20 or len(u)<4:return {"status":"insufficient_samples","n":len(rows),"groups":len(u)}
    p=np.full(len(y),np.nan);base=p.copy()
    for g in u:
        test=groups==g;train=~test
        if train.sum()<max(10,2*len(which)):continue
        p[test]=predict(ridge_fit(X[train],y[train]),X[test]);base[test]=y[train].mean()
    good=np.isfinite(p)
    if good.sum()!=len(y):return {"status":"incomplete_holdout","n":int(good.sum()),"groups":len(u)}
    return {"status":"exploratory", "groups":len(u),**metrics(y,p,base)}
def main():
    out=Path("matched-pilot");out.mkdir(exist_ok=True)
    src=Path("input/shots.json");allrows=json.loads(src.read_text());rows=[r for r in allrows if r["parcel_ids"]]
    geoms=footprints(rows);groups=defaultdict(list)
    for r in rows:groups[(r["date"],math.floor(r["lon"]/.035),math.floor(r["lat"]/.035))].append(r)
    matched=[];errors=[]
    report={"source":"GFZ gediDB V003 and Sentinel-2 C1 L2A","input_shots":len(rows),"groups":len(groups),"matching_max_days":15,"min_footprint_coverage":.8,"note":"Exploratory choices, not standard thresholds. Area-weighted overlaps with approximate 25m circles; B08 averaged to native 20m support for 20m indices. SCL only, cloud residual not validated. GEDI model labels are not ground truth. No production use."}
    with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_HTTP_MAX_RETRY="1",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for k,rs in groups.items():
            day=date.fromisoformat(k[0]);geo=transform_geom(CRS,"EPSG:4326",mapping(unary_union([geoms[r["shot_number"]] for r in rs])))
            try:
                candidates=discover(geo,str(day-timedelta(days=15)),str(day+timedelta(days=15)),limit=100)
                candidates.sort(key=lambda i:(abs((date.fromisoformat(i["properties"]["datetime"][:10])-day).days),i["properties"].get("eo:cloud_cover",101)))
                best={}
                for item in candidates[:3]:
                    try:vv=scene_values(item,rs,geoms)
                    except Exception as e:errors.append({"group":k,"scene":item["id"],"error":str(e)[:400]});continue
                    for r in rs:
                        sid=r["shot_number"];v=vv[sid]
                        if set(v)!=set(NAMES) or any(v[n]["value"] is None or v[n]["coverage"]<.8 for n in NAMES):continue
                        offset=abs((date.fromisoformat(item["properties"]["datetime"][:10])-day).days)
                        if sid not in best:
                            center=geoms[sid].centroid
                            best[sid]={**r,"scene":item["id"],"scene_date":item["properties"]["datetime"],"date_difference_days":offset,"indices":v,"spatial_group":f"{int(center.x//1000)}:{int(center.y//1000)}"}
                    if len(best)==len(rs):break
                matched.extend(best.values())
                print(json.dumps({"group":k,"shots":len(rs),"matched":len(best),"candidates":len(candidates)}),flush=True)
            except Exception as e:errors.append({"group":k,"error":str(e)[:400]})
    (out/"matched.json").write_text(json.dumps(matched,allow_nan=False))
    report.update(matched=len(matched),unmatched=len(rows)-len(matched),errors=errors,models={})
    if matched:
        report["date_difference_days"]={"min":min(r["date_difference_days"] for r in matched),"max":max(r["date_difference_days"] for r in matched)}
        for label,which in (("NDVI",("NDVI",)),("six_indices",NAMES)):
            report["models"][label]={k:cv(matched,which,k) for k in ("spatial_group","date")}
    report["status"]="exploratory_only_no_production_model"
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main()
