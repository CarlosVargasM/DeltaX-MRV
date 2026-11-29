"""Batch spectral analysis of exact FTW candidate parcels, sharing raster reads by local cluster.
No ownership, biomass or credits are inferred from spectral indicators."""
import argparse, json, csv, math
from datetime import datetime, timezone
from pathlib import Path
from collections import defaultdict
import numpy as np
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom, Resampling
from rasterio.vrt import WarpedVRT
from shapely.geometry import shape, mapping, box
from shapely.ops import unary_union
from sentinel_ndvi import discover, physical, STAC
from sentinel_indices import SPECS, calculate

def clusters(features, cell=.04):
    groups=defaultdict(list)
    for f in features:
        p=shape(f["geometry"]).representative_point()
        groups[(math.floor(p.x/cell),math.floor(p.y/cell))].append(f)
    return sorted(groups.items())

def analyse_scene(item, features, min_coverage=.70):
    assets=item["assets"]; rows={str(f["id"]):{} for f in features}; errors=[]
    union=unary_union([shape(f["geometry"]) for f in features])
    for grid,names in [("red",["NDVI","EVI","SAVI"]),("rededge1",["NDRE","NDMI","NBR"])]:
        try:
            with rasterio.Env(GDAL_HTTP_TIMEOUT="45",GDAL_HTTP_MAX_RETRY="2",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                with rasterio.open(assets[grid]["href"]) as ref:
                    local=transform_geom("EPSG:4326",ref.crs,mapping(union))
                    win=geometry_window(ref,[local],boundless=True)
                    width,height=int(win.width),int(win.height)
                    if width*height>5_000_000:raise ValueError("Cluster exceeds pixel limit")
                    tr=ref.window_transform(win)
                    def read(key):
                        with rasterio.open(assets[key]["href"]) as src:
                            with WarpedVRT(src,crs=ref.crs,transform=tr,width=width,height=height,
                                dtype="float32",nodata=float("nan"),resampling=Resampling.nearest) as vrt:
                                raw=vrt.read(1,masked=True).astype("float64").filled(np.nan)
                        return raw if key=="scl" else physical(raw,assets[key])
                    scl=read("scl"); bands={};bad={}
                    for k in sorted({k for n in names for k in SPECS[n][2]}):
                        try:bands[k]=read(k)
                        except Exception as ex:bad[k]=str(ex)
                    for f in features:
                        geom=transform_geom("EPSG:4326",ref.crs,f["geometry"])
                        # Crop each parcel's computation to its own grid window, retaining actual pixel centers.
                        pw=geometry_window(ref,[geom],boundless=True)
                        x0=max(0,int(pw.col_off-win.col_off));y0=max(0,int(pw.row_off-win.row_off))
                        x1=min(width,x0+int(pw.width));y1=min(height,y0+int(pw.height))
                        if x1<=x0 or y1<=y0:continue
                        sl=np.s_[y0:y1,x0:x1];pt=tr*rasterio.Affine.translation(x0,y0)
                        inside=geometry_mask([geom],out_shape=(y1-y0,x1-x0),transform=pt,invert=True)
                        for name in names:
                            keys=SPECS[name][2]
                            if any(k in bad for k in keys):continue
                            r=calculate(name,{k:bands[k][sl] for k in keys},scl[sl],inside,min_coverage)
                            # Require at least 5 native pixels, a preliminary QC threshold.
                            if r["valid_pixels"]<5:r["quality"]="insufficient"
                            rows[str(f["id"])][name]=r
                    if bad:errors.append({"grid":grid,"bands":bad})
        except Exception as ex:errors.append({"grid":grid,"error":str(ex)})
    return rows,errors

def run(features,start,end,max_scenes,min_coverage,shard,shards):
    reports=[];errors=[];scenes_used={}
    for i,(key,group) in enumerate(clusters(features)):
        if i%shards!=shard:continue
        aoi=mapping(unary_union([shape(f["geometry"]) for f in group]))
        try:
            candidates=discover(aoi,start,end,limit=100)
            candidates.sort(key=lambda x:(x["properties"].get("eo:cloud_cover") if isinstance(x["properties"].get("eo:cloud_cover"),(int,float)) else 101,x["id"]))
        except Exception as ex:
            candidates=[];errors.append({"cluster":key,"error":str(ex)})
        best={str(f["id"]):{} for f in group}
        for item in candidates[:max_scenes]:
            rows,err=analyse_scene(item,group,min_coverage)
            if err:errors.append({"cluster":key,"scene":item["id"],"errors":err})
            scenes_used[item["id"]]={"datetime":item["properties"]["datetime"],
                "assets":{k:{"href":v.get("href"),"radiometry":v.get("raster:bands")} for k,v in item["assets"].items() if k in ("red","nir","blue","rededge1","swir16","swir22","scl")}}
            for pid,indices in rows.items():
                for name,r in indices.items():
                    prev=best[pid].get(name)
                    if prev is None or (r["valid_fraction"] or 0,r["valid_pixels"])>(prev["valid_fraction"] or 0,prev["valid_pixels"]):
                        best[pid][name]={**r,"scene":item["id"],"date":item["properties"]["datetime"]}
        for f in group:
            p=f["properties"];pid=str(f["id"])
            reports.append({"parcel_id":pid,"selection_order":p.get("selection_order"),"area_ha":p.get("computed_area_ha"),
                "distance_m":p.get("distance_to_field_m"),"indices":best[pid],"candidate_scene_count":len(candidates),
                "status":"FTW_candidate_not_verified"})
        print(json.dumps({"cluster":key,"parcels":len(group),"candidate_scenes":len(candidates),"processed":min(max_scenes,len(candidates))}),flush=True)
    return {"source":STAC,"start":start,"end":end,"min_coverage":min_coverage,"min_valid_pixels":5,"shard":shard,
            "results":reports,"scenes":scenes_used,"errors":errors}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--parcels",required=True);p.add_argument("--start",required=True);p.add_argument("--end",required=True)
    p.add_argument("--shard",type=int,default=0);p.add_argument("--shards",type=int,default=1)
    p.add_argument("--max-scenes",type=int,default=3);p.add_argument("--min-coverage",type=float,default=.70)
    p.add_argument("--out",required=True)
    a=p.parse_args();data=json.loads(Path(a.parcels).read_text())
    if not 0<=a.shard<a.shards or not 1<=a.max_scenes<=20: p.error("Invalid shard or scenes")
    r=run(data["features"],a.start,a.end,a.max_scenes,a.min_coverage,a.shard,a.shards)
    Path(a.out).write_text(json.dumps(r,allow_nan=False))
    print("Processed parcels:",len(r["results"]),flush=True)
if __name__=="__main__":main()
