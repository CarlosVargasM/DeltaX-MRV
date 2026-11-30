"""Audit actual NDMI/NBR source pixels on the existing March pilot parcel.
Direct native reads independent of WarpedVRT; compare 10 m nearest vs area mean.
No inference of field condition from spectral sign alone.
"""
import csv,json,math
from pathlib import Path
import requests,numpy as np,rasterio
from rasterio.features import geometry_mask,geometry_window
from rasterio.warp import transform_geom
from rasterio.windows import Window
from sentinel_ndvi import STAC,COLLECTION
from parcel_indices import analyse_scene
def main():
    out=Path("audit");out.mkdir(exist_ok=True)
    f=json.loads(Path("data/demo/parcel-indicators.geojson").read_text())["features"][0]
    scene=f["properties"]["NDMI_scene"]
    r=requests.get(STAC.rsplit("/",1)[0]+f"/collections/{COLLECTION}/items/{scene}",timeout=60);r.raise_for_status();item=r.json()
    if item["id"]!=scene or item["collection"]!=COLLECTION:raise ValueError("Wrong scene")
    assets=item["assets"]; data={}; metadata={}; rows=[]; engine={}
    def capture(feature,name,report,pixels,inside,tr,crs,item):
        if name in ("NDMI","NBR"):
            for y,x in zip(*np.where(inside)):
                engine[(name,*tr*(x+.5,y+.5))]=float(pixels[y,x])
    _,errors=analyse_scene(item,[f],on_pixels=capture)
    if errors:raise ValueError(str(errors))
    with rasterio.Env(GDAL_HTTP_TIMEOUT="45",GDAL_HTTP_MAX_RETRY="2",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(assets["rededge1"]["href"]) as ref:
            geom=transform_geom("EPSG:4326",ref.crs,f["geometry"]);win=geometry_window(ref,[geom],boundless=True)
            tr=ref.window_transform(win);h,w=int(win.height),int(win.width);crs=ref.crs
        inside=geometry_mask([geom],out_shape=(h,w),transform=tr,invert=True)
        for key in ("nir","red","rededge1","swir16","swir22","scl"):
            with rasterio.open(assets[key]["href"]) as src:
                factor=round(20/src.res[0])
                if src.crs!=crs or factor not in (1,2) or not math.isclose(src.res[0],20/factor) or not math.isclose(src.res[1],20/factor):raise ValueError("Grid mismatch "+key)
                col,row=(~src.transform)*(tr.c,tr.f)
                if abs(col-round(col))>1e-6 or abs(row-round(row))>1e-6:raise ValueError("Grid alignment mismatch "+key)
                raw=src.read(1,window=Window(round(col),round(row),w*factor,h*factor),boundless=True,masked=True).astype("float64").filled(np.nan)
                b=assets[key].get("raster:bands",[{}])[0]
                if key=="scl": scale,offset=1,0
                else: scale,offset=float(b["scale"]),float(b["offset"])
                metadata[key]={"href":assets[key]["href"],"native_resolution":src.res[0],"scale":scale,"offset":offset,"header_scale":src.scales[0],"header_offset":src.offsets[0],"nodata":src.nodata}
                data[key]=(raw,raw*scale+offset,factor)
        def cells(key,y,x):
            raw,p,factor=data[key];return raw[y*factor:(y+1)*factor,x*factor:(x+1)*factor].ravel(),p[y*factor:(y+1)*factor,x*factor:(x+1)*factor].ravel()
        def ratio(a,b):
            return float((a-b)/(a+b)) if np.isfinite(a) and np.isfinite(b) and a>=0 and b>=0 and a+b>1e-6 else None
        for y,x in zip(*np.where(inside)):
            px,py=tr*(x+.5,y+.5);scl=int(cells("scl",y,x)[0][0]);nr,n=cells("nir",y,x)
            if len(n)!=4:raise ValueError("Expected four B08 pixels")
            rr,red=cells("red",y,x);er,re=cells("rededge1",y,x);s1r,s1=cells("swir16",y,x);s2r,s2=cells("swir22",y,x)
            # Rasterio/GDAL nearest on aligned 2x2 selects lower-right (center tie).
            rec={"scene":scene,"parcel_id":f["id"],"crs":str(crs),"x20":px,"y20":py,"scl":scl}
            for i in range(4):
                rec[f"B08_DN_{i+1}"]=float(nr[i]);rec[f"B08_reflectance_{i+1}"]=float(n[i])
                rec[f"B04_reflectance_{i+1}"]=float(red[i])
            rec.update(B08_nearest=float(n[3]),B08_mean=float(n.mean()),B05=float(re[0]),B11_DN=float(s1r[0]),B11=float(s1[0]),B12_DN=float(s2r[0]),B12=float(s2[0]))
            for name,sw in (("NDMI",s1[0]),("NBR",s2[0])):
                rec[name+"_engine"]=engine.get((name,px,py))
                rec[name+"_nearest"]=ratio(n[3],sw) if scl in (4,5) else None
                rec[name+"_mean"]=ratio(n.mean(),sw) if scl in (4,5) else None
                rec[name+"_all_four_negative"]=bool(np.all(n<sw))
                rec[name+"_max_abs_nearest_error"]=abs(rec[name+"_engine"]-rec[name+"_nearest"]) if rec[name+"_nearest"] is not None and rec[name+"_engine"] is not None else None
            rows.append(rec)
    with (out/"pixel-audit.csv").open("w",newline="") as fh:
        writer=csv.DictWriter(fh,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary={"scene":scene,"parcel_id":f["id"],"pixels":len(rows),"scl_counts":{str(k):sum(r["scl"]==k for r in rows) for k in sorted({r["scl"] for r in rows})},"metadata":metadata,"results":{}}
    for name in ("NDMI","NBR"):
        r=[x for x in rows if x[name+"_nearest"] is not None and x[name+"_engine"] is not None and math.isfinite(x[name+"_engine"])]
        summary["results"][name]={"n":len(r),"negative_engine":sum(x[name+"_engine"]<0 for x in r),"negative_nearest":sum(x[name+"_nearest"]<0 for x in r),"negative_area_mean":sum(x[name+"_mean"]<0 for x in r),"all_four_negative":sum(x[name+"_all_four_negative"] for x in r),"max_abs_engine_difference":max(x[name+"_max_abs_nearest_error"] for x in r),"mean_nearest":float(np.mean([x[name+"_nearest"] for x in r])),"mean_area":float(np.mean([x[name+"_mean"] for x in r]))}
    for k in ("B08_nearest","B08_mean","B11","B12"):
        summary[k]={"min":min(x[k] for x in rows),"max":max(x[k] for x in rows),"mean":float(np.mean([x[k] for x in rows]))}
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))
    print(json.dumps(summary,allow_nan=False),flush=True)
    if len(rows)!=18:raise ValueError("Unexpected pilot pixel count")
    if any(v["max_abs_engine_difference"]>1e-6 for v in summary["results"].values()):raise ValueError("Nearest pixel reproduction differs")
if __name__=="__main__":main()
