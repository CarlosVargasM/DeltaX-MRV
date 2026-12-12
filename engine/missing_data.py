"""Shared missing-data accounting. Missing evidence is not a processing error."""
import math
from parameters import load

def policy():
    p={r["parameter"]:r["value"] for r in load()["missing_data_policy"]}
    if len(p)!=8 or p["missing_label"]!="no_data" or p["continuity"]!="nonblocking" or p["processing_errors"]!="separate":
        raise ValueError("Missing-data registry inconsistent")
    return p

def summarize(rows,total,classes):
    """Allocate observed area to a substantive class and missing area to no_data.
    A missing vector is not permission to suppress a processing error.
    """
    p=policy(); missing=p["missing_label"]
    if not math.isfinite(total) or total<=0 or missing in classes:raise ValueError("Invalid territorial total or classes")
    values=dict.fromkeys((*classes,missing),0.0)
    for r in rows:
        if r.get("status")=="processing_error":raise ValueError("Processing error cannot be reported as missing data")
        a,o,m=(float(r[k]) for k in ("area_m2","observed_m2","missing_m2"))
        if not all(math.isfinite(v) and v>=0 for v in (a,o,m)) or not math.isclose(a,o+m,rel_tol=1e-9,abs_tol=1e-6):raise ValueError("Invalid cell area accounting")
        c=r["class"]
        if c==missing:
            if o!=0:raise ValueError("Observed area cannot be labelled no_data")
        elif c in classes:values[c]+=o
        else:raise ValueError("Unknown or failed classification")
        values[missing]+=m
    if not math.isclose(sum(values.values()),total,rel_tol=1e-8,abs_tol=1e-5):raise ValueError("Territory does not reconcile")
    return {k:{"ha":v/10000,"percent":100*v/total} for k,v in values.items()}

def status():
    return {"policy":"SQL 035 MD-01–MD-08","missing_data_blocks_processing":False,"missing_data_blocks_stage_closure":False,"repeat_confirmed_missing":False,"processing_errors_separate":True}
