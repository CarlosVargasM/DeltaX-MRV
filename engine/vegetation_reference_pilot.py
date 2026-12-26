"""Vegetation reference audit of the parcels of a master territory, no inference of species from broad classes."""
import json,csv,os,math
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np,requests,rasterio
from rasterio.features import geometry_mask,geometry_window
from rasterio.warp import transform_geom
from rasterio.vrt import WarpedVRT
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
from vegetation_types import P,source_type,candidate,reference_grids
from sentinel_ndvi import STAC,COLLECTION
from reference_parcel import reference_parcels
def main():
    out=Path("vegetation-pilot");out.mkdir(exist_ok=True)
    fs=reference_parcels(every=True)
    report={"plots":len(fs),"sources":{},"warnings":["Annual cover maps are proxies, not current field confirmation.","A tree-cover class does not establish coffee, forest origin or individual tree count.","SCL quality only; no verified biomass."]}
    manifest={}
    for key,year,href in [("WC",int(P["worldcover_year"]),P["worldcover_url"]),("IO",int(P["io_year"]),P["io_tile_url"]),("IO",int(P["io_fallback_year"]),P["io_fallback_url"])]:
        if key in manifest:continue
        try:
            with rasterio.Env(GDAL_HTTP_TIMEOUT="30",GDAL_HTTP_MAX_RETRY="1",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                with rasterio.open(href) as ds:
                    report["sources"][f"{key}-{year}"]={"status":"opened","shape":list(ds.shape),"resolution":list(ds.res),"crs":str(ds.crs),"href":href}
            manifest[key]={"year":year,"href":href}
        except Exception as e:report["sources"][f"{key}-{year}"]={"status":"unavailable","reason":str(e)[:300]}
    for key in ("marn_ecosystem_url","marn_coffee_url"):
        try:
            r=requests.get(P[key],params={"f":"json"},timeout=20);j=r.json()
            report["sources"][key]={"http":r.status_code,"metadata":{k:j[k] for k in ("name","description","geometryType","fields","error","layers","extent","copyrightText") if k in j},"status":"metadata_only" if not j.get("error") else "unavailable"}
        except Exception as e:report["sources"][key]={"status":"unavailable","reason":str(e)[:200]}
    mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2));os.environ["DELTAX_VEGETATION_REFERENCE_MANIFEST"]=str(mp.resolve())
    groups=defaultdict(list);missing=[]
    for f in fs:
        scene=f["properties"].get("NDMI_scene") or f["properties"].get("NDVI_scene")
        if not scene:missing.append(f["id"]);continue
        p=shape(f["geometry"]).representative_point();groups[(scene,math.floor(p.x/.04),math.floor(p.y/.04))].append(f)
    # Native 10m optical grid; SCL inherited 20m, map support explicitly recorded.
    def group(entry):
        (sid,_,_),features=entry;records=[];summaries=[]
        try:
            r=requests.get(STAC.rsplit("/",1)[0]+f"/collections/{COLLECTION}/items/{sid}",timeout=30);r.raise_for_status();item=r.json()
            dt=item["properties"]["datetime"];year=int(dt[:4]);u=unary_union([shape(f["geometry"]) for f in features])
            with rasterio.Env(GDAL_HTTP_TIMEOUT="35",GDAL_HTTP_MAX_RETRY="1",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                with rasterio.open(item["assets"]["red"]["href"]) as ds:
                    crs=ds.crs;g=transform_geom("EPSG:4326",crs,mapping(u));win=geometry_window(ds,[g],boundless=True)
                    w,h=int(win.width),int(win.height);t=ds.window_transform(win)
                if w*h>1000000:raise ValueError("Pilot group exceeds limit")
                with rasterio.open(item["assets"]["scl"]["href"]) as ds:
                    with WarpedVRT(ds,crs=crs,transform=t,width=w,height=h,dtype="float32",nodata=float("nan")) as v:scl=v.read(1,masked=True).filled(np.nan)
                refs,meta=reference_grids(crs,t,w,h,year)
                for f in features:
                    g=transform_geom("EPSG:4326",crs,f["geometry"]);m=geometry_mask([g],out_shape=(h,w),transform=t,invert=True)
                    counts=Counter();wc_counts=Counter();io_counts=Counter()
                    for iy,ix in zip(*np.where(m)):
                        wc=float(refs["WC"][iy,ix]) if "WC" in refs else float("nan")
                        io=float(refs["IO"][iy,ix]) if "IO" in refs else float("nan")
                        typ,ref=candidate(scl[iy,ix],False,wc,io,meta.get("IO",{}).get("year"),year)
                        counts[typ]+=1
                        if "WC" in ref:wc_counts[ref["WC"]]+=1
                        if "IO" in ref:io_counts[ref["IO"]]+=1
                        x,y=t*(int(ix)+.5,int(iy)+.5)
                        records.append([f["id"],sid,dt,str(crs),x,y,int(scl[iy,ix]) if np.isfinite(scl[iy,ix]) else None,int(wc) if np.isfinite(wc) else None,int(io) if np.isfinite(io) else None,meta.get("IO",{}).get("year"),typ,ref.get("WC"),ref.get("IO"),"unverified",None])
                    summaries.append({"parcel_id":f["id"],"scene":sid,"date":dt,"pixels":int(m.sum()),"candidate_counts":dict(counts),"wc_types":dict(wc_counts),"io_types":dict(io_counts),"source_status":meta})
            return records,summaries,None
        except Exception as e:return [],[],{"scene":sid,"parcels":[f["id"] for f in features],"error":str(e)[:300]}
    totals=Counter();wc_total=Counter();io_total=Counter();summaries=[];errors=[]
    with (out/"pixels.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["parcel_id","scene","date","crs","x","y","scl_20m_context","wc_2021","io_class","io_year","candidate","wc_type","io_type","validation","living_agb_t"])
        with ThreadPoolExecutor(max_workers=4) as pool:
            for i,(rs,ss,err) in enumerate(pool.map(group,groups.items())):
                w.writerows(rs);summaries.extend(ss)
                if err:errors.append(err)
                for s in ss:totals.update(s["candidate_counts"]);wc_total.update(s["wc_types"]);io_total.update(s["io_types"])
                print(json.dumps({"group":i+1,"of":len(groups),"plots":len(ss),"error":err}),flush=True)
    (out/"parcels.json").write_text(json.dumps(summaries,allow_nan=False))
    report.update(status="reference_inventory_not_verified",processed_plots=len(summaries),missing_scene=missing,errors=errors,pixels=sum(totals.values()),candidate_counts=dict(totals),worldcover_types=dict(wc_total),io_types=dict(io_total),verified_type_pixels=0,approved_model=None)
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k!="sources"}),flush=True)
    print(json.dumps({"source_status":{k:{a:b for a,b in v.items() if a!="metadata"} for k,v in report["sources"].items()}}),flush=True)
if __name__=="__main__":main()
