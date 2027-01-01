"""Same-season interannual change on common valid pixels only.
Not a biomass, tree growth, sequestration or credit estimate."""
import argparse,json,csv
from pathlib import Path
from datetime import date
from collections import Counter
import numpy as np
import rasterio
from rasterio.warp import reproject,Resampling
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
def load(root):
    reports={};files={}
    for p in Path(root).rglob("spectral-*.json"):
        for row in json.loads(p.read_text())["results"]:
            key=row["parcel_id"]
            if key in reports:raise ValueError("Duplicate parcel "+key)
            reports[key]=row
        for f in p.parent.joinpath("maps").glob("*.tif"):
            if f.name in files:raise ValueError("Duplicate map "+f.name)
            files[f.name]=f
    return reports,files
def compare(a,b,files_a,files_b,geometry,min_coverage=.70,max_day_gap=10):
    if a.get("quality")!="passes_coverage_screen" or b.get("quality")!="passes_coverage_screen":
        return {"status":"quality_not_passed"}
    ad=date.fromisoformat(a["date"][:10]);bd=date.fromisoformat(b["date"][:10])
    gap=abs((date(2000,ad.month,ad.day)-date(2000,bd.month,bd.day)).days)
    meta={"baseline_date":str(ad),"comparison_date":str(bd),"seasonal_day_gap":gap,
          "baseline_scene":a["scene"],"comparison_scene":b["scene"]}
    if gap>max_day_gap:return {**meta,"status":"seasonal_date_mismatch"}
    if not a.get("raster_file") or not b.get("raster_file"):return {**meta,"status":"missing_map"}
    with rasterio.open(files_a[a["raster_file"]]) as x,rasterio.open(files_b[b["raster_file"]]) as y:
        if x.crs!=y.crs or x.res!=y.res:return {**meta,"status":"grid_mismatch"}
        av=x.read(1,masked=True).astype("float32").filled(np.nan)
        bv=np.full(av.shape,np.nan,dtype=np.float32)
        reproject(source=rasterio.band(y,1),destination=bv,src_transform=y.transform,src_crs=y.crs,
                  src_nodata=np.nan,dst_transform=x.transform,dst_crs=x.crs,dst_nodata=np.nan,resampling=Resampling.nearest)
        inside=geometry_mask([transform_geom("EPSG:4326",x.crs,geometry)],out_shape=av.shape,transform=x.transform,invert=True)
        valid=inside & np.isfinite(av)&np.isfinite(bv)
        n=int(valid.sum());total=int(inside.sum());fraction=n/total if total else 0
        meta.update(common_valid_pixels=n,common_valid_fraction=fraction)
        if n<5 or fraction<min_coverage:return {**meta,"status":"insufficient_common_pixels"}
        delta=bv[valid]-av[valid]
        return {**meta,"status":"comparable","baseline_mean":float(av[valid].mean()),
                "comparison_mean":float(bv[valid].mean()),"delta_mean":float(delta.mean()),
                "delta_std":float(delta.std())}
def main():
    p=argparse.ArgumentParser()
    for k in ("parcels","baseline","comparison","out-dir"):p.add_argument("--"+k,required=True)
    a=p.parse_args();fs=json.loads(Path(a.parcels).read_text())["features"];ar,af=load(a.baseline);br,bf=load(a.comparison)
    ids={str(f["id"]) for f in fs}
    if set(ar)!=ids or set(br)!=ids:raise ValueError("Incomplete historical parcel results")
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True);rows=[];counts={k:Counter() for k in NAMES}
    for f in fs:
        k=str(f["id"])
        for name in NAMES:
            try:r=compare(ar[k]["indices"].get(name,{}),br[k]["indices"].get(name,{}),af,bf,f["geometry"])
            except Exception as ex:r={"status":"processing_error","error":type(ex).__name__}
            counts[name][r["status"]]+=1
            rows.append({"parcel_id":k,"selection_order":f["properties"]["selection_order"],"indicator":name,**r})
    summary={"parcels":len(fs),"records":len(rows),"quality":{k:dict(v) for k,v in counts.items()},
      "method":"Same-season, <=10 calendar days apart, >=70% common valid pixels and >=5 pixels. Best available scene in each period; no carbon inference."}
    (out/"historical-comparison.json").write_text(json.dumps({"summary":summary,"results":rows},allow_nan=False))
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (out/"historical-comparison.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
