"""Historical native-pixel evidence; no new biomass coefficients or inferred losses."""
import argparse, json, sqlite3, math
from pathlib import Path
from itertools import combinations
from datetime import date, datetime, timezone, timedelta
import requests
import numpy as np
from parameters import initialize
from sentinel_ndvi import STAC, COLLECTION, discover
from sentinel_indices import SPECS, process
from pilot10_formula_execution import read_grid

SQL=Path(__file__).resolve().parent/"sql/059_historical_pixel_control.sql"

def setup(db):
    db.executescript(SQL.read_text())

def record(db, folder, scene):
    """Persist each native observation separately, including absent/invalid status."""
    for name in SPECS:
        entry=scene.get("indicators",{}).get(name)
        if not entry or entry.get("pixel_audit",{}).get("status")!="passed":
            db.execute("INSERT OR REPLACE INTO history_scene VALUES (?,?,?,?,?)",
                (scene["scene"],scene["datetime"],name,"not_validated",None))
            continue
        g=read_grid(folder,scene,name)
        proof=entry["pixel_audit"]
        with np.load(folder/"pixel-evidence"/proof["file"],allow_pickle=False) as z:
            inside=z["inside"].copy(); raw=z["actual"].copy(); scl=z["scl"].copy()
        if inside.shape!=g["array"].shape:raise ValueError("Native support mismatch")
        tr=g["tr"]
        db.execute("INSERT OR REPLACE INTO history_scene VALUES (?,?,?,?,?)",
            (scene["scene"],scene["datetime"],name,"arithmetic_audit_passed",g["sha256"]))
        rows=[]
        for r,c in np.argwhere(inside):
            r,c=int(r),int(c);x,y=tr*(c,r)
            native=json.dumps([str(g["crs"]),float(x),float(y),float(tr.a),float(tr.e)],separators=(",",":"))
            v=float(g["array"][r,c]) if g["mask"][r,c] and math.isfinite(g["array"][r,c]) else None
            raw_v=float(raw[r,c]) if math.isfinite(raw[r,c]) else None
            cls=int(scl[r,c]) if math.isfinite(scl[r,c]) else None
            status="observed" if v is not None else ("excluded_negative" if raw_v is not None and raw_v<0 else "no_valid_observation")
            rows.append((scene["scene"],scene["datetime"],name,native,r,c,cls,raw_v,v,status))
        db.executemany("INSERT OR REPLACE INTO history_pixel VALUES (?,?,?,?,?,?,?,?,?,?)",rows)
    db.commit()

def summary(db):
    return {"scenes":db.execute("SELECT count(DISTINCT scene) FROM history_scene").fetchone()[0],
        "observations":db.execute("SELECT count(*) FROM history_pixel").fetchone()[0],
        "valid_observations":db.execute("SELECT count(*) FROM history_pixel WHERE status='observed'").fetchone()[0],
        "first_valid":db.execute("SELECT min(day) FROM history_pixel WHERE status='observed'").fetchone()[0],
        "last_valid":db.execute("SELECT max(day) FROM history_pixel WHERE status='observed'").fetchone()[0],
        "by_status":dict(db.execute("SELECT status,count(*) FROM history_pixel GROUP BY status")),
        "scope":"Native observations and signed historical index differences; not proof of dry biomass loss."}

def catalogue_extent():
    r=requests.get(STAC.rsplit("/",1)[0]+"/collections/"+COLLECTION,timeout=60)
    r.raise_for_status()
    intervals=r.json()["extent"]["temporal"]["interval"]
    starts=[date.fromisoformat(x[0][:10]) for x in intervals if x[0]]
    if not starts:raise ValueError("Catalogue does not declare temporal start")
    return min(starts)

def windows(start,end,limit,aoi):
    # Divide any saturated catalogue response instead of dropping its remaining scenes.
    if start>end:return
    items=discover(aoi,start.isoformat(),end.isoformat(),limit=limit)
    if len(items)>=limit:
        if start==end:raise ValueError("Catalogue saturated for a single day")
        mid=start+(end-start)//2
        yield from windows(start,mid,limit,aoi)
        yield from windows(mid+timedelta(days=1),end,limit,aoi)
    else:
        yield from items

def run(out,year=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(out/"history.sqlite");initialize(db);setup(db)
    geom=json.loads(db.execute("SELECT geometry_geojson FROM pilot_scope WHERE code='PILOT-10HA'").fetchone()[0])
    cfg=dict(db.execute("SELECT parameter,value FROM pilot10_monthly_parameters")) if db.execute("SELECT 1 FROM sqlite_master WHERE name='pilot10_monthly_parameters'").fetchone() else {}
    if not cfg:
        db.executescript((SQL.parent/"057_pilot10_monthly.sql").read_text())
        cfg=dict(db.execute("SELECT parameter,value FROM pilot10_monthly_parameters"))
    first=catalogue_extent();last=datetime.now(timezone.utc).date()
    start=max(first,date(year,1,1)) if year else first
    end=min(last,date(year,12,31)) if year else last
    seen=set();fail=[]
    for item in windows(start,end,int(cfg["catalogue_limit"]),geom):
        key=item["id"]
        if key in seen:continue
        seen.add(key)
        try:
            scene=process(item,geom,float(cfg["min_coverage"]),str(out/"pixel-evidence"),reference_context=False)
            record(db,out,scene)
            if scene["errors"]:fail.append({"scene":key,"errors":scene["errors"]})
        except Exception as exc:
            fail.append({"scene":key,"error":str(exc)})
        print(json.dumps({"scene":key,"processed":len(seen),"errors":len(fail)}),flush=True)
    report={**summary(db),"catalogue_first":first.isoformat(),"requested_start":start.isoformat(),"requested_end":end.isoformat(),"catalogue_scenes":len(seen),"errors":fail}
    (out/"summary.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    db.close()
    print("HISTORY_RESULT "+json.dumps(report),flush=True)
    if fail:raise SystemExit("Incomplete source processing; evidence retained")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--year",type=int)
    a=p.parse_args();run(a.out,a.year)
