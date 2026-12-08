"""Sentinel-2 L2A spectral indicators, from physical reflectance and SCL.
Each index uses its native limiting grid (10 or 20 m).
No index is a carbon or LAI measurement.
"""
import argparse, json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom, Resampling
from rasterio.vrt import WarpedVRT
from sentinel_ndvi import geometry, physical, discover, STAC

# B08=nir, B04=red, B02=blue, B05=rededge1, B11=swir16, B12=swir22.
from parameters import spectral_configuration, ndvi_filter_configuration
import cloud_scene
import coverage_gate
from territorial_surfaces import summarize as summarize_surfaces
from vegetation_types import reference_grids,type_summary
from marn_vegetation import marn_grid,summarize_marn,context_areas
from negative_review import screen
import pixel_audit
import parallel_evidence
from parameters import load
RANGE_KIND={r['indicator']:r['range_kind'] for r in load()['indicator_parameters']}
SPECS, SCL_ALLOWED = spectral_configuration()
NDVI_RULES,_=ndvi_filter_configuration()
def calculate(name, bands, scl, inside, min_coverage=.70, return_pixels=False, additional_valid=None, return_raw=False):
    if not 0<=min_coverage<=1: raise ValueError("Coverage threshold must be 0..1")
    if name not in SPECS: raise ValueError("Unsupported indicator")
    _,_,keys,formula=SPECS[name]
    if any(bands[k].shape!=inside.shape for k in keys) or scl.shape!=inside.shape:
        raise ValueError("Misaligned bands")
    n= bands["nir"]
    other=bands[keys[1]]
    valid=inside & np.isin(scl,SCL_ALLOWED)
    if additional_valid is not None:
        if additional_valid.shape!=inside.shape: raise ValueError("Misaligned cloud mask")
        valid &= additional_valid
    for k in keys: valid &= np.isfinite(bands[k]) & (bands[k]>=0)
    num=n-other
    den=n+other
    if name=="EVI":
        num=2.5*num;den=n+6*other-7.5*bands["blue"]+1
    elif name=="SAVI":
        num=1.5*num;den=den+.5
    valid &= np.isfinite(den) & (den>pixel_audit.CONFIG['denominator_min'])
    pixels=np.full(inside.shape,np.nan,dtype=np.float32)
    pixels[valid]=num[valid]/den[valid]
    pixels[~np.isfinite(pixels)]=np.nan
    raw_pixels=pixels.copy()
    negative_review=screen(name,raw_pixels,scl,inside,den,num,keys,bands,RANGE_KIND[name])
    pixels[pixels<pixel_audit.CONFIG['calculation_minimum']]=np.nan
    values=pixels[np.isfinite(pixels)]
    # Normalized differences bounded mathematically; EVI/SAVI are not clipped.
    total=int(inside.sum());count=int(values.size)
    frac=count/total if total else None
    result={"formula":formula,"resolution_m":SPECS[name][1],"aoi_pixels":total,
        "valid_pixels":count,"valid_fraction":frac,
        "quality":"insufficient" if frac is None or frac<min_coverage or not count else "passes_coverage_screen",
        "mean":float(values.mean()) if count else None,"min":float(values.min()) if count else None,
        "max":float(values.max()) if count else None,"median":float(np.median(values)) if count else None,
        "std":float(values.std()) if count else None}
    result['negative_review']=negative_review
    result['excluded_negative_pixels']=negative_review['negative_pixels']
    if return_raw:return result,pixels,raw_pixels
    return (result,pixels) if return_pixels else result
def process(item,aoi,min_coverage=.70,pixel_dir=None,reference_context=True):
    from task7_policy import require_url
    require_url(STAC)  # SQL064: no external raster acquisition or archived inputs.
    assets=item["assets"];out={};errors={}
    # Group by native resolution. Full AOI grid, even beyond a tile, to avoid overestimating coverage.
    for ref_key in ("red","rededge1","swir16","swir22"):
        names=[n for n,s in SPECS.items() if s[0]==ref_key]
        if not names:continue
        try:
            with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                with rasterio.open(assets[ref_key]["href"]) as ref:
                    geom=transform_geom("EPSG:4326",ref.crs,geometry(aoi))
                    win=geometry_window(ref,[geom],boundless=True)
                    width,height=int(win.width),int(win.height)
                    if width*height>5_000_000:raise ValueError("AOI too large")
                    tr=ref.window_transform(win)
                    inside=geometry_mask([geom],out_shape=(height,width),transform=tr,invert=True)
                    raw_cache={}
                    def read(key):
                        with rasterio.open(assets[key]["href"]) as src:
                            # NaN destination preserves uncovered regions and nodata.
                            with WarpedVRT(src,crs=ref.crs,transform=tr,width=width,height=height,
                                dtype="float32",nodata=float("nan"),resampling=Resampling.nearest) as vrt:
                                raw=vrt.read(1,masked=True).astype("float64").filled(np.nan)
                        if pixel_dir is not None:raw_cache[key]=raw.copy()
                        return raw if key=="scl" else physical(raw,assets[key])
                    scl=read("scl"); cache={}
                    q,meta=cloud_scene.evaluate(item,ref.crs,tr,width,height) if cloud_scene.enabled() else (None,{"status":"not_evaluated","reason":"s2cloudless manifest not configured"})
                    cover,cover_blocked=coverage_gate.screen_grid(scl,inside,q["valid"] if q is not None else None)
                    cover_summary=coverage_gate.summary(cover,cover_blocked,inside,abs(tr.a))
                    cover_summary["cloud_qc_available"]=q is not None
                    year=int(item["properties"]["datetime"][:4])
                    if reference_context:
                        veg_refs,veg_meta=reference_grids(ref.crs,tr,width,height,year)
                        marn,marn_meta=marn_grid(ref.crs,tr,width,height)
                        mixed=np.zeros(inside.shape,bool)
                        for k in ("WC_mixed","IO_mixed"):
                            if k in veg_refs:mixed |= veg_refs[k]
                        cover_summary["vegetation_type"]=type_summary(cover,inside,cover_blocked,veg_refs.get("WC"),veg_refs.get("IO"),veg_meta.get("IO",{}).get("year"),year,mixed)
                        cover_summary["vegetation_type"]["source_status"]=veg_meta
                        cover_summary["territorial_surfaces"]=summarize_surfaces(geom,ref.crs,tr,cover,inside,cover_blocked,veg_refs.get("WC"),veg_refs.get("IO"),veg_meta.get("IO",{}).get("year"),year,mixed)
                        cover_summary["parallel_evidence"]=parallel_evidence.examine(cover,inside,cover_blocked,veg_refs.get("WC"),veg_refs.get("IO"),veg_meta.get("IO",{}).get("year"),year,mixed,marn,cover_summary["territorial_surfaces"])
                        cover_summary["official_reference_areas"]=context_areas(geom,ref.crs)
                        cover_summary["vegetation_type"]["marn_reference"]={**marn_meta,"original_label_counts":summarize_marn(marn,inside)}
                    for name in names:
                        try:
                            for k in SPECS[name][2]:
                                if k not in cache:cache[k]=read(k)
                            valid=q["valid"] if q is not None else None
                            if name=="NDVI":
                                vegetation=scl==int(NDVI_RULES["eligible_scl"])
                                valid=vegetation if valid is None else valid&vegetation
                            out[name],pixels,raw_pixels=calculate(name,cache,scl,inside,min_coverage,return_raw=True,additional_valid=valid)
                            if pixel_dir is not None:
                                out[name]["pixel_audit"]=pixel_audit.save(pixel_dir,item["id"],name,cache,raw_cache,scl,inside,raw_pixels,tr,ref.crs,valid,calculation_pixels=pixels)
                                if out[name]["pixel_audit"]["status"]!="passed":errors[name]="Pixel audit failed"
                            out[name]["coverage_gate"]=cover_summary
                            out[name]["cloud_qc"]={**meta,"counts":{k:int((inside&v).sum()) for k,v in q.items()} if q is not None else None}
                            out[name]["assets"]={k:assets[k]["href"] for k in (*SPECS[name][2],"scl")}
                            out[name]["radiometry"]={k:assets[k]["raster:bands"][0] for k in SPECS[name][2]}
                        except Exception as ex:errors[name]=str(ex)
        except Exception as ex:
            for name in names:errors[name]=str(ex)
    return {"scene":item["id"],"datetime":item["properties"]["datetime"],
        "scene_cloud_cover":item["properties"].get("eo:cloud_cover"),"indicators":out,"errors":errors}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--aoi",required=True);p.add_argument("--start",required=True);p.add_argument("--end",required=True)
    p.add_argument("--out",default="spectral-report.json");p.add_argument("--max-scenes",type=int,default=6)
    p.add_argument("--min-coverage",type=float,default=.70)
    p.add_argument("--pixel-dir",help="Directory for full native-grid per-pixel evidence")
    a=p.parse_args()
    if not 1<=a.max_scenes<=20 or not 0<=a.min_coverage<=1 or datetime.strptime(a.start,"%Y-%m-%d")>datetime.strptime(a.end,"%Y-%m-%d"):p.error("Invalid parameters")
    aoi=geometry(json.loads(Path(a.aoi).read_text()))
    scenes=discover(aoi,a.start,a.end,limit=100)
    scenes.sort(key=lambda x:x["properties"].get("eo:cloud_cover") if isinstance(x["properties"].get("eo:cloud_cover"),(int,float)) else 101)
    results=[process(x,aoi,a.min_coverage,a.pixel_dir) for x in scenes[:a.max_scenes]]
    report={"type":"spectral_indicators_not_carbon","source":STAC,"retrieved_at":datetime.now(timezone.utc).isoformat(),
        "aoi":aoi,"start":a.start,"end":a.end,"scl_allowed":list(SCL_ALLOWED),"min_coverage":a.min_coverage,
        "coverage_threshold_note":"Configurable preliminary screen, not certification or proof of representativeness.",
        "first_page_count":len(scenes),"results":results}
    Path(a.out).write_text(json.dumps(report,indent=2,allow_nan=False))
    for row in results:
        print(json.dumps({"scene":row["scene"],"date":row["datetime"],"indicators":{k:{x:v[x] for x in ("mean","valid_fraction","quality","excluded_negative_pixels","negative_review",* (("pixel_audit",) if "pixel_audit" in v else ()))} for k,v in row["indicators"].items()},"errors":row["errors"]},allow_nan=False))
    present={k for row in results for k,v in row["indicators"].items() if v["valid_pixels"]>0}
    if a.pixel_dir and (not results or any(row["errors"] or set(row["indicators"])!=set(SPECS) or any(v.get("pixel_audit",{}).get("status")!="passed" for v in row["indicators"].values()) for row in results)):
        raise SystemExit("Per-pixel evidence or validation failed")
    if present!=set(SPECS):raise SystemExit("Missing measured pixels for: "+str(sorted(set(SPECS)-present)))
if __name__=="__main__":main()
