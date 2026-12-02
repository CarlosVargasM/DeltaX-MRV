"""Batch spectral analysis of exact FTW candidate parcels, sharing raster reads by local cluster.
No ownership, biomass or credits are inferred from spectral indicators."""
import argparse, json, csv, math, hashlib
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
from sentinel_ndvi import discover, physical, STAC, COLLECTION
from sentinel_indices import SPECS, calculate, SCL_ALLOWED
import cloud_scene
import coverage_gate
from territorial_surfaces import summarize as summarize_surfaces
from vegetation_types import reference_grids,type_summary
from marn_vegetation import marn_grid,summarize_marn
import pixel_audit
import parallel_evidence

def clusters(features, cell=.04):
    groups=defaultdict(list)
    for f in features:
        p=shape(f["geometry"]).representative_point()
        groups[(math.floor(p.x/cell),math.floor(p.y/cell))].append(f)
    return sorted(groups.items())

def analyse_scene(item, features, min_coverage=.70, map_dir=None, prior=None, on_pixels=None, pixel_dir=None):
    assets=item["assets"]; rows={str(f["id"]):{} for f in features}; errors=[]
    prior=prior or {}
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
                    audit={}; raw_cache={}
                    def read(key):
                        with rasterio.open(assets[key]["href"]) as src:
                            header_scale=float(src.scales[0]);header_offset=float(src.offsets[0])
                            with WarpedVRT(src,crs=ref.crs,transform=tr,width=width,height=height,
                                dtype="float32",nodata=float("nan"),resampling=Resampling.nearest) as vrt:
                                raw=vrt.read(1,masked=True).astype("float64").filled(np.nan)
                        if pixel_dir is not None:raw_cache[key]=raw.copy()
                        if key=="scl":return raw
                        b=assets[key]["raster:bands"][0]
                        converted=physical(raw,assets[key])
                        flag=item["properties"].get("earthsearch:boa_offset_applied")
                        # Collection 1 uses the asset's physical scale/offset; compare independent
                        # GeoTIFF metadata when it actually declares a conversion.
                        meaningful_header=abs(header_scale-1)>1e-12 or abs(header_offset)>1e-12
                        conflict=(item.get("collection")!=COLLECTION or
                            (meaningful_header and (abs(header_scale-float(b["scale"]))>1e-10 or abs(header_offset-float(b["offset"]))>1e-8)))
                        audit[key]={"scale":b["scale"],"offset":b["offset"],"boa_offset_applied":flag,
                                    "header_scale":header_scale,"header_offset":header_offset,
                                    "header_conversion_declared":meaningful_header,"collection":item.get("collection"),
                                    "metadata_conflict":conflict}
                        return converted
                    scl=read("scl"); bands={};bad={}
                    q,meta=cloud_scene.evaluate(item,ref.crs,tr,width,height) if cloud_scene.enabled() else (None,{"status":"not_evaluated","reason":"s2cloudless manifest not configured"})
                    for k in sorted({k for n in names for k in SPECS[n][2]}):
                        try:bands[k]=read(k)
                        except Exception as ex:bad[k]=str(ex)
                    year=int(item["properties"]["datetime"][:4])
                    veg_refs,veg_meta=reference_grids(ref.crs,tr,width,height,year)
                    marn,marn_meta=marn_grid(ref.crs,tr,width,height)
                    for f in features:
                        geom=transform_geom("EPSG:4326",ref.crs,f["geometry"])
                        # Crop each parcel's computation to its own grid window, retaining actual pixel centers.
                        pw=geometry_window(ref,[geom],boundless=True)
                        x0=max(0,int(pw.col_off-win.col_off));y0=max(0,int(pw.row_off-win.row_off))
                        x1=min(width,x0+int(pw.width));y1=min(height,y0+int(pw.height))
                        if x1<=x0 or y1<=y0:continue
                        sl=np.s_[y0:y1,x0:x1];pt=tr*rasterio.Affine.translation(x0,y0)
                        inside=geometry_mask([geom],out_shape=(y1-y0,x1-x0),transform=pt,invert=True)
                        cover,cover_blocked=coverage_gate.screen_grid(scl[sl],inside,q["valid"][sl] if q is not None else None)
                        cover_summary=coverage_gate.summary(cover,cover_blocked,inside,abs(pt.a))
                        cover_summary["cloud_qc_available"]=q is not None
                        def vr(k):return veg_refs[k][sl] if k in veg_refs else None
                        mixed=np.zeros(inside.shape,bool)
                        for k in ("WC_mixed","IO_mixed"):
                            if k in veg_refs:mixed |= veg_refs[k][sl]
                        cover_summary["vegetation_type"]=type_summary(cover,inside,cover_blocked,vr("WC"),vr("IO"),veg_meta.get("IO",{}).get("year"),year,mixed)
                        cover_summary["vegetation_type"]["source_status"]=veg_meta
                        cover_summary["territorial_surfaces"]=summarize_surfaces(geom,ref.crs,pt,cover,inside,cover_blocked,vr("WC"),vr("IO"),veg_meta.get("IO",{}).get("year"),year,mixed)
                        cover_summary["parallel_evidence"]=parallel_evidence.examine(cover,inside,cover_blocked,vr("WC"),vr("IO"),veg_meta.get("IO",{}).get("year"),year,mixed,marn[sl] if marn is not None else None,cover_summary["territorial_surfaces"])
                        cover_summary["vegetation_type"]["marn_reference"]={**marn_meta,"original_label_counts":summarize_marn(marn[sl] if marn is not None else None,inside)}
                        for name in names:
                            keys=SPECS[name][2]
                            if any(k in bad for k in keys):continue
                            r,pixels,raw_pixels=calculate(name,{k:bands[k][sl] for k in keys},scl[sl],inside,min_coverage,return_raw=True,additional_valid=q["valid"][sl] if q is not None else None)
                            if pixel_dir is not None:
                                parcel_key=hashlib.sha256(str(f["id"]).encode()).hexdigest()[:24]
                                r["pixel_audit"]=pixel_audit.save(Path(pixel_dir)/parcel_key,item["id"],name,{k:bands[k][sl] for k in keys},{k:raw_cache[k][sl] for k in keys},scl[sl],inside,raw_pixels,pt,ref.crs,q["valid"][sl] if q is not None else None,calculation_pixels=pixels)
                                r["pixel_audit"]["parcel_key"]=parcel_key
                                if r["pixel_audit"]["status"]!="passed":errors.append({"parcel":str(f["id"]),"indicator":name,"error":"pixel audit failed or no valid pixels"})
                            r["coverage_gate"]=cover_summary
                            r["cloud_qc"]={**meta,"counts":{k:int((inside&v[sl]).sum()) for k,v in q.items()} if q is not None else None}
                            land=inside & np.isin(scl[sl],SCL_ALLOWED)
                            checks={}
                            for k in keys:
                                values=bands[k][sl];good=land & np.isfinite(values)
                                checks[k]={**audit[k],"negative_fraction":float((good & (values<0)).sum()/good.sum()) if good.any() else None}
                            suspect=any(v["metadata_conflict"] or (v["negative_fraction"] is not None and v["negative_fraction"]>.2) for v in checks.values())
                            r["radiometry_audit"]=checks
                            r["radiometry_status"]="review_required" if suspect else "no_screen_alert"
                            if suspect:r["quality"]="radiometry_review_required"
                            # Require at least 5 native pixels, a preliminary QC threshold.
                            if r["valid_pixels"]<5 and not suspect:r["quality"]="insufficient"
                            pid=str(f["id"])
                            prev=prior.get(pid,{}).get(name)
                            if map_dir and r["valid_pixels"] and better(r,prev):
                                basename=hashlib.sha256(pid.encode()).hexdigest()[:24]+"_"+name+".tif"
                                path=Path(map_dir)/basename
                                path.parent.mkdir(parents=True,exist_ok=True)
                                with rasterio.open(path,"w",driver="GTiff",height=pixels.shape[0],width=pixels.shape[1],
                                    count=1,dtype="float32",crs=ref.crs,transform=pt,nodata=float("nan"),compress="deflate") as dst:
                                    dst.write(pixels,1)
                                    dst.update_tags(parcel_id=pid,indicator=name,scene=item["id"],
                                        date=item["properties"]["datetime"],quality=r["quality"],formula=r["formula"])
                                r["raster_file"]=basename
                            if on_pixels is not None:on_pixels(f,name,r,pixels,inside,pt,ref.crs,item)
                            rows[pid][name]=r
                    if bad:errors.append({"grid":grid,"bands":bad})
        except Exception as ex:errors.append({"grid":grid,"error":str(ex)})
    return rows,errors

def better(r,prev):
    def rank(v):
        return (v["quality"]=="passes_coverage_screen",v["radiometry_status"]!="review_required",
                v["valid_fraction"] or 0,v["valid_pixels"])
    return prev is None or rank(r)>rank(prev)

def run(features,start,end,max_scenes,min_coverage,shard,shards,map_dir=None,pixel_dir=None):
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
            rows,err=analyse_scene(item,group,min_coverage,map_dir,best,pixel_dir=pixel_dir)
            if err:errors.append({"cluster":key,"scene":item["id"],"errors":err})
            scenes_used[item["id"]]={"datetime":item["properties"]["datetime"],"collection":item.get("collection"),
                "assets":{k:{"href":v.get("href"),"radiometry":v.get("raster:bands")} for k,v in item["assets"].items() if k in ("red","nir","blue","rededge1","swir16","swir22","scl")}}
            for pid,indices in rows.items():
                for name,r in indices.items():
                    prev=best[pid].get(name)
                    if better(r,prev):
                        best[pid][name]={**r,"scene":item["id"],"date":item["properties"]["datetime"]}
        for f in group:
            p=f["properties"];pid=str(f["id"])
            reports.append({"parcel_id":pid,"selection_order":p.get("selection_order"),"area_ha":p.get("computed_area_ha"),
                "distance_m":p.get("distance_to_field_m"),"indices":best[pid],"candidate_scene_count":len(candidates),
                "status":"FTW_candidate_not_verified"})
        print(json.dumps({"cluster":key,"parcels":len(group),"candidate_scenes":len(candidates),"processed":min(max_scenes,len(candidates))}),flush=True)
    return {"source":STAC,"collection":COLLECTION,"start":start,"end":end,"min_coverage":min_coverage,"min_valid_pixels":5,"shard":shard,
            "results":reports,"scenes":scenes_used,"errors":errors}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--parcels",required=True);p.add_argument("--start",required=True);p.add_argument("--end",required=True)
    p.add_argument("--shard",type=int,default=0);p.add_argument("--shards",type=int,default=1)
    p.add_argument("--max-scenes",type=int,default=3);p.add_argument("--min-coverage",type=float,default=.70)
    p.add_argument("--out",required=True);p.add_argument("--map-dir")
    p.add_argument("--pixel-dir")
    a=p.parse_args();data=json.loads(Path(a.parcels).read_text())
    if not 0<=a.shard<a.shards or not 1<=a.max_scenes<=20: p.error("Invalid shard or scenes")
    r=run(data["features"],a.start,a.end,a.max_scenes,a.min_coverage,a.shard,a.shards,a.map_dir,a.pixel_dir)
    Path(a.out).write_text(json.dumps(r,allow_nan=False))
    print("Processed parcels:",len(r["results"]),flush=True)
    if a.pixel_dir and (r["errors"] or not r["results"] or any(set(p["indices"])!=set(SPECS) or any(v.get("pixel_audit",{}).get("status")!="passed" for v in p["indices"].values()) for p in r["results"])):
        raise SystemExit("Incomplete parcel pixel audit: inspect saved evidence")
if __name__=="__main__":main()
