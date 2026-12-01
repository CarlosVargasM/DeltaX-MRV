"""NASA ATL08 V7 native geosegments. Preliminary reference only; no extrapolation."""
import argparse,json,os,re,tempfile
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from urllib.parse import urlsplit
import numpy as np,h5py,earthaccess
from shapely.geometry import shape,mapping,Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
from shapely import intersects_xy
from parameters import load
from lidar import discover
P={r["parameter"]:r["value"] for r in load()["atl08_read_parameters"]}
CITATION="Neuenschwander et al. (2025), ATLAS/ICESat-2 L3A Land and Vegetation Height, Version 7, NASA NSIDC DAAC, https://doi.org/10.5067/ATLAS/ATL08.007"
def value(ds,index):
    v=float(ds[index])
    for key in ("_FillValue","missing_value"):
        if key in ds.attrs and v==float(np.asarray(ds.attrs[key]).reshape(-1)[0]):return None
    return v if np.isfinite(v) and abs(v)<1e20 else None
def matrix(ds,n):
    a=ds[:]
    if a.shape==(n,5):return a
    if a.shape==(5,n) and n!=5:return a.T
    raise ValueError("Unexpected geosegment shape")
def extract(path,geoms,ids):
    union=unary_union(geoms);tree=STRtree(geoms);rows=[];schema={}
    with h5py.File(path,"r") as h:
        for b in h:
            if not re.fullmatch(r"gt[123][lr]",b):continue
            s=h[b]["land_segments"];n=len(s["latitude"])
            if not n:continue
            fields=[P[k] for k in ("latitude_field","longitude_field","height_field","canopy_flag_field","terrain_flag_field")]
            missing=[k for k in fields if k not in s]
            if missing:raise ValueError("Missing 20m fields: "+",".join(missing))
            lat,lon,he,can,ter=[matrix(s[k],n) for k in fields]
            parents=P["parent_fields"].split(",")
            schema[b]={"shape":list(lat.shape),"missing_parent_fields":[k for k in parents if k not in s],"native_fields":fields}
            valid=np.isfinite(lat)&np.isfinite(lon)&(abs(lat)<=90)&(abs(lon)<=180)
            i,j=np.where(valid);hit=intersects_xy(union,lon[i,j],lat[i,j]);i,j=i[hit],j[hit]
            for a,k in zip(i,j):
                raw=float(he[a,k]);height=raw if np.isfinite(raw) and abs(raw)<1e20 else None
                cf=int(can[a,k]);tf=int(ter[a,k])
                parent={name:value(s[name],int(a)) if name in s and s[name].ndim==1 and len(s[name])==n else None for name in parents}
                reasons=[]
                if height is None or not float(P["height_min_m"])<=height<float(P["height_max_exclusive_m"]):reasons.append("invalid_or_missing_height")
                if cf!=int(P["photon_present"]):reasons.append("canopy_photons_not_confirmed")
                if tf!=int(P["photon_present"]):reasons.append("terrain_photons_not_confirmed")
                if parent["layer_flag"]!=int(P["layer_clear"]):reasons.append("parent_cloud_not_clear")
                if parent["msw_flag"]!=int(P["msw_clear"]):reasons.append("parent_scattering_not_clear")
                if parent["canopy/can_quality_score"] is None or parent["terrain/te_quality_score"] is None:reasons.append("parent_quality_missing")
                matches=tree.query(Point(float(lon[a,k]),float(lat[a,k])),predicate="intersects")
                rows.append({"file":Path(path).name,"beam":b,"parent_index":int(a),"geosegment_index":int(k)+1,"lat":float(lat[a,k]),"lon":float(lon[a,k]),"parcel_ids":[ids[int(t)] for t in matches],"height_m":height,"canopy_flag":cf,"terrain_flag":tf,"parent_100m":parent,"status":"excluded" if reasons else "preliminary_candidate","reasons":reasons,"verified_height_m":None,"verified_biomass_t":None})
    return rows,schema
def main():
    p=argparse.ArgumentParser();p.add_argument("--start",required=True);p.add_argument("--end",required=True);p.add_argument("--parcels",default="data/demo/parcel-indicators.geojson");a=p.parse_args()
    fs=json.loads(Path(a.parcels).read_text())["features"];geoms=[shape(f["geometry"]) for f in fs];ids=[str(f["id"]) for f in fs]
    report={"citation":CITATION,"product":"ATL08 V7","retrieved_utc":datetime.now(timezone.utc).isoformat(),"start":a.start,"end":a.end,"parcel_count":len(fs),"native_along_track_m":20,"authentication":"pending","granules":[],"rows":[],"verified_biomass_t":None}
    try:
        if not os.environ.get("EARTHDATA_TOKEN"):raise RuntimeError("missing token")
        if not earthaccess.login(strategy="environment",persist=False).authenticated:raise RuntimeError("authentication failure")
        report["authentication"]="success"
        limit=int(P["candidate_limit"]);catalog=discover(mapping(unary_union(geoms)),a.start,a.end,"ATL08_V7",limit+1)
        granules=catalog["granules"];report["candidate_count_returned"]=len(granules);report["truncated"]=len(granules)>limit
        for gr in granules[:limit]:
            item={"id":gr["id"],"catalog_start":gr["start"],"catalog_end":gr["end"],"status":"pending"};report["granules"].append(item)
            try:
                urls=[u for u in gr["links"] if urlsplit(u).scheme=="https" and (urlsplit(u).hostname or "").endswith((".nasa.gov",".nsidc.org")) and urlsplit(u).path.lower().endswith((".h5",".hdf5"))]
                if not urls:raise RuntimeError("no trusted HDF5")
                with tempfile.TemporaryDirectory() as d:
                    files=earthaccess.download([urls[0]],local_path=d,provider=gr["id"].split("-",1)[-1],threads=1)
                    path=Path(files[0]);assert h5py.is_hdf5(path)
                    rows,schema=extract(path,geoms,ids);report["rows"].extend(rows)
                    item.update(status="processed",file=path.name,bytes=path.stat().st_size,schema=schema,in_parcel_centers=len(rows))
            except Exception as e:item.update(status="failed",error_type=type(e).__name__)
        return 0 if report["granules"] and all(g["status"]=="processed" for g in report["granules"]) else 1
    finally:
        counts=Counter(r["status"] for r in report["rows"]);report["counts"]=dict(counts);report["parcels_with_candidates"]=len({x for r in report["rows"] if r["status"]=="preliminary_candidate" for x in r["parcel_ids"]});report["exclusion_reasons"]=dict(Counter(x for r in report["rows"] for x in r["reasons"]))
        Path("atl08-geosegments.json").write_text(json.dumps(report,allow_nan=False,indent=2));print(json.dumps({k:v for k,v in report.items() if k!="rows"},allow_nan=False))
if __name__=="__main__":raise SystemExit(main())
