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

def extract(path, aoi, version=None, retain_all=False):
    if retain_all:return extract_all(path,aoi,version)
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
                elif "delta_time" in beam:
                    row["acquisition_datetime"]=(datetime(2018,1,1,tzinfo=timezone.utc)+timedelta(seconds=float(beam["delta_time"][i]))).isoformat()
                records.append(row)
    vals=[r["agbd_Mg_ha"] for r in records]
    return {"type":"GEDI_L4A_sampled_footprints_not_area_estimate","file":Path(path).name,
            "aoi":aoi,"filters":{"quality_fields":sorted(quality_fields),"quality_valid":1,"degrade_flag":0,"blocked_strata":sorted(rejected_strata)},"count":len(records),"blocked_footprints":blocked,
            "sample_mean_Mg_ha":float(np.mean(vals)) if vals else None,"footprints":records}
def extract_all(path,aoi,version=None):
    """Recover all geolocated source records; quality metadata never gates storage."""
    g=shape(geometry(aoi))
    params={r["parameter"]:r["value"] for r in load()["lidar_quality_parameters"]}
    rejected=set(params["gedi_v3_blocked_strata"].split(","))
    records=[];blocked=[];schema=[]
    def field(b,*keys):
        return next((b[k] for k in keys if k in b),None)
    def read(ds,i):
        if ds is None:return None
        v=ds[i]
        if isinstance(v,(bytes,np.bytes_)):return v.decode("utf-8",errors="replace").strip("\\x00 ")
        if isinstance(v,(int,np.integer)):return int(v)
        v=float(v)
        if not np.isfinite(v):return None
        return v
    def usable(ds,i):
        v=read(ds,i)
        if v is None:return False
        return all(v!=np.asarray(ds.attrs[k]).reshape(-1)[0] for k in ("_FillValue","missing_value") if k in ds.attrs)
    with h5py.File(path,"r") as h:
        for name in h:
            if not name.startswith("BEAM"):continue
            b=h[name]
            lat=field(b,"lat_lowestmode","geolocation/lat_lowestmode")
            lon=field(b,"lon_lowestmode","geolocation/lon_lowestmode")
            if lat is None or lon is None:
                schema.append({"beam":name,"error":"missing_coordinates"});continue
            yy,xx=lat[:],lon[:]
            idx=np.flatnonzero(np.isfinite(xx)&np.isfinite(yy)&(abs(xx)<=180)&(abs(yy)<=90))
            idx=idx[intersects_xy(g,xx[idx],yy[idx])]
            fields={"agbd_Mg_ha":field(b,"agbd"),"prediction_se_Mg_ha":field(b,"agbd_se"),
                    "quality_flag_value":field(b,params["gedi_v3_quality_field"],"l4_quality_flag"),
                    "degrade_flag":field(b,"degrade_flag","geolocation/degrade_flag"),
                    "predict_stratum":field(b,"predict_stratum"),"predictor_limit_flag":field(b,"predictor_limit_flag"),
                    "response_limit_flag":field(b,"response_limit_flag"),"elev_highestreturn_outlier_flag":field(b,"elev_highestreturn_outlier_flag"),
                    "delta_time":field(b,"delta_time")}
            shot=field(b,"shot_number")
            for i in idx:
                i=int(i)
                row={"beam":name,"shot_number":str(read(shot,i)) if shot is not None else None,"segment_index":i,"lat":float(yy[i]),"lon":float(xx[i])}
                row.update({k:read(ds,i) for k,ds in fields.items()})
                reasons=[]
                for k in ("agbd_Mg_ha","prediction_se_Mg_ha"):
                    if not usable(fields[k],i) or row[k]<0:reasons.append("invalid_"+k)
                if row["quality_flag_value"]!=int(params["gedi_quality_valid"]):reasons.append("quality_flag")
                if row["degrade_flag"]!=int(params["gedi_degrade_valid"]):reasons.append("degrade_flag")
                if version==3 or fields["predict_stratum"] is not None:
                    if row["predictor_limit_flag"]!=int(params["gedi_limit_valid"]):reasons.append("predictor_limit")
                    if row["response_limit_flag"]!=int(params["gedi_limit_valid"]):reasons.append("response_limit")
                    if row["elev_highestreturn_outlier_flag"]!=0:reasons.append("elevation_outlier")
                    s=row["predict_stratum"]
                    if not s or s in rejected or str(s).lower() in ("none","nan","unknown"):reasons.append("stratum_pending_verification")
                row["quality_reasons"]=reasons
                row["quality_status"]="retained_flagged" if reasons else "preliminary_candidate"
                row["quality_pass"]=not reasons
                records.append(row)
                if reasons:blocked.append(row)
    vals=[r["agbd_Mg_ha"] for r in records if r["quality_pass"]]
    return {"type":"GEDI_L4A_original_footprints","file":Path(path).name,"aoi":aoi,"count":len(records),
            "footprints":records,"blocked_footprints":blocked,"schema_issues":schema,"quality_pass_count":len(vals),
            "sample_mean_Mg_ha":float(np.mean(vals)) if vals else None}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--h5",required=True);p.add_argument("--aoi",required=True);p.add_argument("--out",default="gedi-report.json");a=p.parse_args()
    result=extract(a.h5,json.loads(Path(a.aoi).read_text()))
    Path(a.out).write_text(json.dumps(result,indent=2,allow_nan=False))
    if not result["count"]:raise SystemExit("No qualifying GEDI footprints in AOI")
