"""Authenticated Earthdata HDF5 download and parcel-level LiDAR extraction.
Never write credentials or raw HDF5 into published reports."""
import argparse,json,os
from pathlib import Path
from datetime import datetime,timezone
from collections import defaultdict
import earthaccess
import numpy as np
import h5py
from shapely.geometry import shape, mapping, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
from lidar import atl08, PRODUCTS, discover
from lidar_storage import download_originals
from urllib.parse import urlsplit
from gedi_l4a import extract

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--parcels",required=True);p.add_argument("--start",default="2024-01-01")
    p.add_argument("--end",default="2026-04-30");p.add_argument("--product",choices=["GEDI_L4A_V3","ATL08_V7"],required=True)
    p.add_argument("--max-granules",type=int,default=None,help="Optional caller-requested cap; default processes all candidates");p.add_argument("--out",required=True)
    a=p.parse_args()
    if a.max_granules is not None and a.max_granules<1:p.error("max-granules must be positive")
    fs=json.loads(Path(a.parcels).read_text())["features"]
    geoms=[shape(f["geometry"]) for f in fs];union=unary_union(geoms)
    tree=STRtree(geoms);pid=[str(f["id"]) for f in fs]
    report={"product":a.product,"source":"NASA Earthdata","start":a.start,"end":a.end,"authentication":"not_tested",
        "retrieved_at":datetime.now(timezone.utc).isoformat(),"parcel_count":len(fs),"granules":[],"results":[]}
    grouped=defaultdict(list);seen=set()
    try:
        token_present=bool(os.environ.get("EARTHDATA_TOKEN"))
        pair_present=bool(os.environ.get("EARTHDATA_USERNAME") and os.environ.get("EARTHDATA_PASSWORD"))
        report["credential_presence"]={"token":token_present,"username":bool(os.environ.get("EARTHDATA_USERNAME")),"password":bool(os.environ.get("EARTHDATA_PASSWORD"))}
        if not token_present and not pair_present:
            report["authentication"]="missing_secrets";return 1
        # Prefer token if supplied; never print any credential or exception detail.
        if token_present:
            os.environ.pop("EARTHDATA_USERNAME",None);os.environ.pop("EARTHDATA_PASSWORD",None)
        report["authentication_method"]="token" if token_present else "username_password"
        try:
            auth=earthaccess.login(strategy="environment",persist=False)
            if not auth.authenticated:raise RuntimeError("authentication failed")
            report["authentication"]="success"
        except Exception:
            report["authentication"]="failed";return 1
        try:
            catalog=discover(mapping(union),a.start,a.end,a.product,limit=a.max_granules)
            candidates=catalog["granules"]
            report["search_method"]="public_CMR_then_authenticated_HTTPS"
        except Exception as e:
            report["search_error_type"]=type(e).__name__;return 1
        report["returned_candidates"]=len(candidates)
        report["truncated"]=catalog["truncated"]
        report["max_granules"]=a.max_granules
        for granule,files,error in download_originals(candidates,Path(os.environ.get("DELTAX_LIDAR_ORIGINALS","lidar-originals"))/a.product,(".nasa.gov",".ornl.gov",".nsidc.org")):
            entry={"status":"pending","granule_id":granule["id"]};report["granules"].append(entry)
            try:
                if error is not None:raise error
                entry["files"]=[]
                for f in files:
                    if not h5py.is_hdf5(f):raise ValueError("invalid HDF5")
                    file_info={"name":f.name,"bytes":f.stat().st_size,"hdf5_valid":True};entry["files"].append(file_info)
                    result=extract(f,mapping(union),version=3,retain_all=True) if a.product=="GEDI_L4A_V3" else atl08(f,mapping(union),retain_all=True)
                    if a.product=="GEDI_L4A_V3":file_info["blocked_footprints"]=result.get("blocked_footprints",[])
                    samples=result.get("footprints",result.get("samples",[]))
                    file_info["samples_in_union"]=len(samples)
                    for row in samples:
                        key=(row["beam"],row["shot_number"]) if a.product=="GEDI_L4A_V3" and row.get("shot_number") is not None else (f.name,row["beam"],row["segment_index"])
                        if key in seen:continue
                        seen.add(key)
                        for idx in tree.query(Point(row["lon"],row["lat"]),predicate="intersects"):
                            grouped[pid[int(idx)]].append({**row,"file":f.name})
                entry["status"]="processed"
            except Exception as e:
                entry["status"]="failed";entry["error_type"]=type(e).__name__
                if isinstance(e,ValueError) and str(e).startswith("Missing GEDI fields in "):entry["reader_error"]=str(e)[:250]
        report["downloaded_granules"]=sum(x["status"]=="processed" for x in report["granules"])
        return 0 if report["downloaded_granules"] or not candidates else 1
    finally:
        field="agbd_Mg_ha" if a.product=="GEDI_L4A_V3" else "canopy_height_m"
        for k in pid:
            samples=grouped[k]
            valid=[r[field] for r in samples if r.get("quality_pass") and r.get(field) is not None]
            report["results"].append({"parcel_id":k,"count":len(samples),"quality_pass_count":len(valid),"sample_mean":float(np.mean(valid)) if valid else None,"samples":samples})
        report["parcels_with_samples"]=sum(bool(grouped[k]) for k in pid)
        report["unique_samples"]=len(seen)
        report["warning"]="Sample centers intersecting candidate fields; no area-wide biomass estimate. ATL08 numerical screen only."
        Path(a.out).write_text(json.dumps(report,allow_nan=False))
        print(json.dumps({k:v for k,v in report.items() if k!="results"},allow_nan=False))
if __name__=="__main__":raise SystemExit(main())
