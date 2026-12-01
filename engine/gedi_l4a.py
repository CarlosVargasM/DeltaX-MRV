"""Extract real GEDI L4A footprint biomass; do not extrapolate sampled footprints."""
import argparse, json
from datetime import datetime,timedelta,timezone
from parameters import load
from pathlib import Path
import h5py
import numpy as np
from shapely.geometry import shape
from shapely import intersects_xy
from sentinel_ndvi import geometry

def extract(path, aoi, version=None):
    g=shape(geometry(aoi))
    records=[]
    params={r["parameter"]:r["value"] for r in load()["lidar_quality_parameters"]}
    base=("lat_lowestmode","lon_lowestmode","agbd","agbd_se","degrade_flag","shot_number")
    rejected_strata=set(params["gedi_v3_blocked_strata"].split(","))
    blocked=[];quality_fields=set()
    with h5py.File(path,"r") as h:
        for name in h:
            if not name.startswith("BEAM"):
                continue
            beam=h[name]
            flag=params["gedi_v3_quality_field"] if version==3 or params["gedi_v3_quality_field"] in beam else "l4_quality_flag"
            v3=flag==params["gedi_v3_quality_field"]
            required=base+(flag,)+(("predict_stratum","predictor_limit_flag","response_limit_flag","delta_time","elev_highestreturn_outlier_flag") if v3 else ())
            missing=[k for k in required if k not in beam]
            if missing:raise ValueError("Missing GEDI fields in "+name+": "+",".join(missing))
            quality_fields.add(flag)
            lat,lon,b,se,d,shot=(beam[k][:] for k in base);q=beam[flag][:]
            good=(q==int(params["gedi_quality_valid"]))&(d==int(params["gedi_degrade_valid"]))&np.isfinite(lat)&np.isfinite(lon)&np.isfinite(b)&np.isfinite(se)&(b>=0)&(se>=0)
            if v3:
                st=beam["predict_stratum"][:];dt=beam["delta_time"][:];pl=beam["predictor_limit_flag"][:];rl=beam["response_limit_flag"][:];eo=beam["elev_highestreturn_outlier_flag"][:]
                good &= (pl==int(params["gedi_limit_valid"]))&(rl==int(params["gedi_limit_valid"]))&(eo==0)&np.isfinite(dt)&(dt>=0)&(dt<1e9)
            ids=np.flatnonzero(good)
            ids=ids[intersects_xy(g,lon[ids],lat[ids])]
            for i in ids:
                row={"beam":name,"shot_number":str(shot[i]),"lat":float(lat[i]),"lon":float(lon[i]),"agbd_Mg_ha":float(b[i]),"prediction_se_Mg_ha":float(se[i]),"quality_flag":flag,"quality_status":"preliminary_candidate"}
                if v3:
                    raw=st[i];s=raw.decode("utf-8",errors="replace").strip("\x00 ") if isinstance(raw,(bytes,np.bytes_)) else str(raw)
                    row.update(predict_stratum=s,acquisition_datetime=(datetime(2018,1,1,tzinfo=timezone.utc)+timedelta(seconds=float(dt[i]))).isoformat(),predictor_limit_flag=int(pl[i]),response_limit_flag=int(rl[i]),elev_highestreturn_outlier_flag=int(eo[i]),degrade_flag=int(d[i]))
                    if not s or s in rejected_strata or s.lower() in ("none","nan","unknown"):
                        row["quality_status"]="blocked_stratum_pending_verification";blocked.append(row);continue
                records.append(row)
    vals=[r["agbd_Mg_ha"] for r in records]
    return {"type":"GEDI_L4A_sampled_footprints_not_area_estimate","file":Path(path).name,
            "aoi":aoi,"filters":{"quality_fields":sorted(quality_fields),"quality_valid":1,"degrade_flag":0,"blocked_strata":sorted(rejected_strata)},"count":len(records),"blocked_footprints":blocked,
            "sample_mean_Mg_ha":float(np.mean(vals)) if vals else None,"footprints":records}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--h5",required=True);p.add_argument("--aoi",required=True);p.add_argument("--out",default="gedi-report.json");a=p.parse_args()
    result=extract(a.h5,json.loads(Path(a.aoi).read_text()))
    Path(a.out).write_text(json.dumps(result,indent=2,allow_nan=False))
    if not result["count"]:raise SystemExit("No qualifying GEDI footprints in AOI")
