"""All available Sentinel-2 Collection 1 scenes, partitioned on the native grid.
Monthly means give equal weight to accepted observation dates within each parcel.
All scene observations, including rejected and overlapping-tile candidates, retained.
No inference of biomass or carbon from spectral indices."""
import argparse,calendar,gzip,json,math,time
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime,timezone
import numpy as np,requests,h3,rasterio
from pyproj import Transformer
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
from parcel_indices import clusters,analyse_scene
from sentinel_indices import SPECS
from sentinel_ndvi import STAC,COLLECTION
from hexagon_indices import intersections,summarize
import evi_quality

SCENES=4  # Scenes measured at the same time; they are recorded in the order of the catalogue

def request(method,url,waits=(3,10,30),**kw):
    """Temporary failures of the catalogue are repeated; any other answer is final."""
    for wait in (*waits,None):
        try:
            r=requests.request(method,url,**kw)
            if r.status_code not in (429,500,502,503,504) or wait is None:
                r.raise_for_status();return r
        except (requests.ConnectionError,requests.Timeout):
            if wait is None:raise
        time.sleep(wait)

def read_scene(item,group,capture,commit,waits=(3,15)):
    """Observations of a scene. An incomplete reading is repeated and only the last one is recorded."""
    for wait in (*waits,None):
        pending=[]
        _,err=analyse_scene(item,group,on_pixels=lambda *a:pending.append(capture(*a)),vegetation=False)
        if not err or wait is None:
            for o in pending:commit(o)
            return err
        time.sleep(wait)

def discover_all(aoi,start,end):
    payload={"collections":[COLLECTION],"intersects":aoi,"datetime":start+"T00:00:00Z/"+end+"T23:59:59Z","limit":100}
    url=STAC;method="POST";seen=set();items={}
    for _ in range(1000):
        fingerprint=json.dumps([url,method,payload],sort_keys=True)
        if fingerprint in seen:raise RuntimeError("STAC pagination cycle")
        seen.add(fingerprint)
        page=request(method,url,json=payload if method=="POST" else None,timeout=90).json()
        for it in page["features"]:
            if it.get("collection")!=COLLECTION:raise ValueError("Unexpected collection")
            items[it["id"]]=it
        link=next((x for x in page.get("links",[]) if x.get("rel")=="next"),None)
        if not link:return sorted(items.values(),key=lambda i:(i["properties"]["datetime"],i["id"]))
        url=link["href"];method=link.get("method","GET").upper()
        payload=({**payload,**link.get("body",{})} if link.get("merge") else link.get("body",{})) if method=="POST" else None
    raise RuntimeError("STAC pagination not exhausted")

def obs_rank(o,control=False):
    r=evi_quality.controlled(o["indicator"],o["parcel"]) if control else o["parcel"]
    return (r["quality"]=="passes_coverage_screen",r["quality"]!="radiometry_review_required",r["valid_pixels"],r["valid_fraction"] or 0,o["scene"])
def monthly_evi(original,controlled,unit=None):
    """The mean uses the pixels that pass the quality control; the original statistics stay next to it."""
    return {**monthly_values(controlled,unit,True),"original":monthly_values(original,unit)}
def monthly_values(records,unit=None,control=False):
    vals=[];counts=[];totals=[];accepted=0
    for o in records:
        r=o["parcel"] if unit is None else o["hexagons"].get(unit,{})
        if control:r=evi_quality.controlled(o["indicator"],r)
        if r.get("quality")=="passes_coverage_screen":
            vals.append(r["mean"]);counts.append(r["valid_pixels"]);totals.append(r["aoi_pixels"]);accepted+=1
    return {"accepted_days":accepted,"observed_days":len(records),"mean":float(np.mean(vals)) if vals else None,
            "temporal_sd":float(np.std(vals,ddof=1)) if len(vals)>1 else None,"min":min(vals) if vals else None,"max":max(vals) if vals else None,
            "valid_pixel_observations":sum(counts),"candidate_pixel_observations":sum(totals),
            "quality":"observed" if vals else "insufficient","note":"Temporal variation is not measurement uncertainty"}
def run(fs,month,out,shard=0,shards=1):
    y,m=map(int,month.split("-"));start=month+"-01";end=month+"-"+str(calendar.monthrange(y,m)[1])
    selected=[f for i,(_,group) in enumerate(clusters(fs)) if i%shards==shard for f in group]
    out.mkdir(parents=True,exist_ok=True);parts={};areas={};cache={};errors=[];scene_ids=set();candidate_count=0;record_count=0
    for f in selected:
        pid=str(f["id"]);parts[pid],areas[pid]=intersections(f,10)
    daily={};daily_evi={}
    with gzip.open(out/"observations.jsonl.gz","wt",encoding="utf-8") as log:
        def capture(f,name,r,pixels,inside,tr,crs,item):
            pid=str(f["id"]);date=item["properties"]["datetime"];key=(pid,str(crs),tuple(tr),inside.shape)
            if key not in cache:
                iy,ix=np.nonzero(inside);x,y=rasterio.transform.xy(tr,iy,ix,offset="center")
                lon,lat=Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform(x,y)
                labels=np.array([h3.latlng_to_cell(float(la),float(lo),10) for la,lo in zip(lat,lon)])
                groups={c:(iy[labels==c],ix[labels==c]) for c in np.unique(labels)}
                if not set(groups)<=set(parts[pid]):raise ValueError("H3 pixel outside intersections")
                cache[key]=groups
            cells={};suspect=r["radiometry_status"]=="review_required"
            for c in parts[pid]:
                a,b=cache[key].get(c,(np.array([],dtype=int),np.array([],dtype=int)));v=pixels[a,b];ok=np.isfinite(v);v=v[ok]
                cells[c]=summarize(len(a),len(v),float(v.astype("float64").sum()),suspect=suspect)
                if name=="EVI":cells[c]["evi_quality"]=evi_quality.summary(v,r["evi_flags"][a,b][ok],len(a),suspect)
            n=sum(x["valid_pixels"] for x in cells.values());total=sum(x["aoi_pixels"] for x in cells.values());s=sum(x["sum"] for x in cells.values())
            if n!=r["valid_pixels"] or total!=r["aoi_pixels"] or (n and not math.isclose(s/n,r["mean"],abs_tol=1e-6)):raise ValueError("H3 observation reconciliation")
            parcel=summarize(total,n,s,suspect=suspect)
            if name=="EVI":parcel["evi_quality"]=evi_quality.summary(pixels[inside&np.isfinite(pixels)],r["evi_flags"][inside&np.isfinite(pixels)],total,suspect)
            return {"parcel_id":pid,"indicator":name,"scene":item["id"],"datetime":date,"resolution_m":r["resolution_m"],"parcel":parcel,"hexagons":cells,"radiometry_status":r["radiometry_status"]}
        def commit(o):
            nonlocal record_count
            log.write(json.dumps(o,allow_nan=False)+"\n");record_count+=1
            day=o["datetime"][:10];k=(o["parcel_id"],o["indicator"],day)
            if k not in daily or obs_rank(o)>obs_rank(daily[k]):daily[k]=o
            if o["indicator"]=="EVI" and (k not in daily_evi or obs_rank(o,True)>obs_rank(daily_evi[k],True)):daily_evi[k]=o
        for i,(key,group) in enumerate(clusters(fs)):
            if i%shards!=shard:continue
            aoi=mapping(unary_union([shape(f["geometry"]) for f in group]))
            try:items=discover_all(aoi,start,end)
            except Exception as e:errors.append({"cluster":key,"catalog_error":str(e)});continue
            candidate_count+=len(items)
            def measure(item):
                found=[];return item,found,read_scene(item,group,capture,found.append)
            with ThreadPoolExecutor(SCENES) as pool:measured=list(pool.map(measure,items))
            for item,found,err in measured:
                scene_ids.add(item["id"])
                for o in found:commit(o)
                if err:errors.append({"cluster":key,"scene":item["id"],"errors":err})
            print(json.dumps({"month":month,"cluster":key,"catalog_scenes":len(items),"observations":record_count,"errors":len(errors)}),flush=True)
    grouped=defaultdict(list)
    for (pid,name,date),o in sorted(daily.items()):grouped[pid,name].append(o)
    controlled=defaultdict(list)
    for (pid,name,date),o in sorted(daily_evi.items()):controlled[pid].append(o)
    def values(pid,unit=None):return {n:monthly_evi(grouped[pid,n],controlled[pid],unit) if n=="EVI" else monthly_values(grouped[pid,n],unit) for n in SPECS}
    parcels=[];hexes=[]
    for f in selected:
        pid=str(f["id"])
        parcels.append({"parcel_id":pid,"area_ha":areas[pid],"indices":values(pid)})
        for c,p in parts[pid].items():
            hexes.append({"parcel_id":pid,"h3_id":c,"area_ha":p["area_ha"],"indices":values(pid,c)})
    summary={"month":month,"shard":shard,"parcels":len(parcels),"hex_parcel_units":len(hexes),"unique_scenes":sorted(scene_ids),"cluster_scene_candidates":candidate_count,"scene_indicator_records":record_count,"errors":errors,
    "method":"All paginated STAC scenes processed; duplicate same-day tile observations retained but monthly series uses highest-quality parcel observation per date; no gap filling; monthly mean of accepted daily values. Coverage screen >=70%, >=5 native pixels. Temporal SD is not uncertainty. EVI means use the pixels that pass "+evi_quality.VERSION+"; the original statistics are kept in each EVI record."}
    (out/"month.json").write_text(json.dumps({"summary":summary,"parcels":parcels,"hexagons":hexes},allow_nan=False))
    print(json.dumps({k:v for k,v in summary.items() if k not in ("unique_scenes","errors")}|{"error_count":len(errors),"unique_scene_count":len(scene_ids)},allow_nan=False),flush=True)
    if errors:raise SystemExit("Some scenes or catalog queries failed: inspect artifact; month incomplete")
    if not record_count:raise SystemExit("No pixel observations")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parcels",required=True);p.add_argument("--month",required=True);p.add_argument("--out-dir",required=True);p.add_argument("--shard",type=int,default=0);p.add_argument("--shards",type=int,default=1);a=p.parse_args()
    run(json.loads(Path(a.parcels).read_text())["features"],a.month,Path(a.out_dir),a.shard,a.shards)
