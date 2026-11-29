"""Extract real GEDI L4A footprint biomass; do not extrapolate sampled footprints."""
import argparse, json
from pathlib import Path
import h5py
import numpy as np
from shapely.geometry import shape
from shapely import intersects_xy
from sentinel_ndvi import geometry

def extract(path, aoi):
    g=shape(geometry(aoi))
    records=[]
    required=("lat_lowestmode","lon_lowestmode","agbd","agbd_se","l4_quality_flag","degrade_flag","shot_number")
    with h5py.File(path,"r") as h:
        for name in h:
            if not name.startswith("BEAM"):
                continue
            beam=h[name]
            if any(k not in beam for k in required):
                raise ValueError("Missing GEDI fields in "+name)
            lat,lon,b,se,q,d,shot=(beam[k][:] for k in required)
            good=(q==1)&(d==0)&np.isfinite(lat)&np.isfinite(lon)&np.isfinite(b)&np.isfinite(se)&(b>=0)&(se>=0)
            ids=np.flatnonzero(good)
            ids=ids[intersects_xy(g,lon[ids],lat[ids])]
            for i in ids:
                records.append({"beam":name,"shot_number":str(shot[i]),"lat":float(lat[i]),"lon":float(lon[i]),"agbd_Mg_ha":float(b[i]),"prediction_se_Mg_ha":float(se[i])})
    vals=[r["agbd_Mg_ha"] for r in records]
    return {"type":"GEDI_L4A_sampled_footprints_not_area_estimate","file":Path(path).name,
            "aoi":aoi,"filters":{"l4_quality_flag":1,"degrade_flag":0},"count":len(records),
            "sample_mean_Mg_ha":float(np.mean(vals)) if vals else None,"footprints":records}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--h5",required=True);p.add_argument("--aoi",required=True);p.add_argument("--out",default="gedi-report.json");a=p.parse_args()
    result=extract(a.h5,json.loads(Path(a.aoi).read_text()))
    Path(a.out).write_text(json.dumps(result,indent=2,allow_nan=False))
    if not result["count"]:raise SystemExit("No qualifying GEDI footprints in AOI")
