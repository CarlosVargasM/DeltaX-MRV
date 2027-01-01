"""Compare two Sentinel-2 C1 L2A scenes on one native metric grid.
Area estimates use pixel centres, not cadastral area. Existing MRV untouched.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import math
import numpy as np
import requests
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import Window
from rasterio.warp import transform_geom, Resampling
from rasterio.vrt import WarpedVRT
from shapely.geometry import shape
from sentinel_ndvi import STAC, COLLECTION, geometry, physical

def ndvi(red, nir, scl, inside):
    valid = inside & np.isin(scl, [4, 5]) & np.isfinite(red) & np.isfinite(nir)
    valid &= (red >= 0) & (nir >= 0) & (red + nir > 0)
    out = np.full(red.shape, np.nan, dtype=float)
    np.divide(nir-red, nir+red, out=out, where=valid)
    return out

def classify(before, after, inside, pixel_ha, tolerance):
    if not math.isfinite(tolerance) or not 0 <= tolerance <= 2:
        raise ValueError("Explicit NDVI tolerance must be in [0,2]")
    if not math.isfinite(pixel_ha) or pixel_ha <= 0:
        raise ValueError("Invalid pixel area")
    if before.shape != after.shape or before.shape != inside.shape:
        raise ValueError("Mismatched grids")
    good = inside & np.isfinite(before) & np.isfinite(after)
    delta = after - before
    codes = np.full(inside.shape, 255, dtype=np.uint8)
    codes[inside] = 0
    codes[good & (delta < -tolerance)] = 1
    codes[good & (np.abs(delta) <= tolerance)] = 2
    codes[good & (delta > tolerance)] = 3
    names = {0:"not_comparable",1:"decrease",2:"stable_within_tolerance",3:"increase"}
    counts = {name:int((codes == k).sum()) for k,name in names.items()}
    return codes, {"pixel_ha":pixel_ha,"tolerance_ndvi":tolerance,
        "pixel_counts":counts,"hectares":{k:v*pixel_ha for k,v in counts.items()},
        "sampled_aoi_ha":int(inside.sum())*pixel_ha,
        "comparable_ha":int(good.sum())*pixel_ha,
        "mean_delta_ndvi":float(delta[good].mean()) if good.any() else None}

def item(scene_id):
    from urllib.parse import quote
    url = STAC.removesuffix("/search")+"/collections/"+COLLECTION+"/items/"+quote(scene_id,safe="")
    r=requests.get(url,timeout=60);r.raise_for_status()
    data=r.json()
    if data.get("collection")!=COLLECTION or data.get("id")!=scene_id:
        raise ValueError("Unexpected STAC item")
    return data

def compare(first, second, aoi, tolerance, out):
    if first["collection"]!=COLLECTION or second["collection"]!=COLLECTION:
        raise ValueError("Use the same approved collection")
    d1,d2=[datetime.fromisoformat(x["properties"]["datetime"].replace("Z","+00:00")) for x in (first,second)]
    if d1>=d2:raise ValueError("Select distinct chronological acquisitions")
    aoi=geometry(aoi)
    with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(first["assets"]["red"]["href"]) as ref:
            epsg=ref.crs.to_epsg() if ref.crs else None
            if not epsg or not (32601<=epsg<=32660 or 32701<=epsg<=32760):
                raise ValueError("Native metric UTM grid required")
            tr=ref.transform
            if tr.b or tr.d or tr.a<=0 or tr.e>=0:raise ValueError("Unsupported grid orientation")
            geom=transform_geom("EPSG:4326",ref.crs,aoi)
            w,s,e,n=shape(geom).bounds
            c0,r0=~tr*(w,n);c1,r1=~tr*(e,s)
            left,top=math.floor(c0),math.floor(r0)
            width,height=math.ceil(c1)-left,math.ceil(r1)-top
            if width<1 or height<1 or width*height>5_000_000:raise ValueError("Unsupported AOI grid size")
            transform=ref.window_transform(Window(left,top,width,height));crs=ref.crs
        inside=geometry_mask([geom],out_shape=(height,width),transform=transform,invert=True)
        if not inside.any():raise ValueError("No pixel centres in AOI")
        def read(scene):
            def band(k):
                a=scene["assets"][k]
                with rasterio.open(a["href"]) as src:
                    if src.crs is None:raise ValueError("Asset missing CRS")
                    with WarpedVRT(src,crs=crs,transform=transform,width=width,height=height,
                                   resampling=Resampling.nearest,dtype="float64",nodata=np.nan) as vrt:
                        raw=vrt.read(1,masked=True).filled(np.nan)
                return physical(raw,a) if k!="scl" else raw
            return ndvi(band("red"),band("nir"),band("scl"),inside)
        before,after=read(first),read(second)
        codes,report=classify(before,after,inside,abs(transform.a*transform.e)/10000,tolerance)
        tif=Path(out).with_suffix(".tif")
        with rasterio.open(tif,"w",driver="GTiff",width=width,height=height,count=1,
                           dtype="uint8",crs=crs,transform=transform,nodata=255,compress="deflate") as dst:
            dst.write(codes,1)
            dst.write_colormap(1,{0:(110,110,110,255),1:(220,55,55,255),2:(230,190,70,255),3:(40,170,85,255),255:(0,0,0,0)})
        report.update({"aoi":aoi,"source":STAC,"collection":COLLECTION,"dates":[d1.isoformat(),d2.isoformat()],
           "scenes":[x["id"] for x in (first,second)],"assets":[{k:x["assets"][k]["href"] for k in ("red","nir","scl")} for x in (first,second)],
           "crs":str(crs),"pixel_size_m":[transform.a,-transform.e],"scl_allowed":[4,5],
           "area_method":"native UTM pixel centre approximation; not cadastral area",
           "retrieved_at":datetime.now(timezone.utc).isoformat(),"classification_geotiff":tif.name,
           "codes":{"0":"not_comparable","1":"decrease","2":"stable","3":"increase","255":"outside"}})
    Path(out).write_text(json.dumps(report,indent=2,allow_nan=False))
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--aoi",required=True);p.add_argument("--before",required=True);p.add_argument("--after",required=True)
    p.add_argument("--tolerance",type=float,required=True,help="User-selected NDVI tolerance, not a prescribed threshold")
    p.add_argument("--out",default="ndvi-change.json")
    a=p.parse_args()
    compare(item(a.before),item(a.after),json.loads(Path(a.aoi).read_text()),a.tolerance,a.out)
if __name__=="__main__":main()
