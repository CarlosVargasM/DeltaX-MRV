"""PILOT-10HA monthly acquisition and stock comparison, SQL056 only."""
import calendar,csv,json,math,sqlite3,subprocess,sys
from datetime import date,datetime,timezone
from pathlib import Path
from parameters import initialize
from sentinel_ndvi import discover,STAC
from sentinel_indices import process,SPECS
from missing_data import policy
from formula_engine import calculate
from historical_pixel_control import setup as setup_history, record as record_history, summary as history_summary

ROOT=Path(__file__).resolve().parent
OUT=Path("monthly")
def dump(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
def periods(start,end):
    y,m=map(int,start.split("-"))
    while f"{y:04d}-{m:02d}"<=end:
        yield date(y,m,1),date(y,m,calendar.monthrange(y,m)[1])
        y,m=(y+1,1) if m==12 else (y,m+1)

def acquire(cfg,aoi,cutoff):
    rows=[];scenes=[];alerts=[]
    history=sqlite3.connect(OUT/"monthly-native-history.sqlite")
    setup_history(history)
    for start,end in periods(cfg["start_month"],cfg["end_month"]):
        month=start.isoformat()[:7]
        row={"month":month,"window_start":start.isoformat(),"window_end":min(end,cutoff).isoformat(),
             "partial":end>cutoff,"status":"no_data","attempted":[],"catalogue_count":None}
        rows.append(row)
        if start>cutoff:
            row["status"]="not_yet_observed";continue
        try:
            items=discover(aoi,start.isoformat(),min(end,cutoff).isoformat(),limit=int(cfg["catalogue_limit"]))
            row["catalogue_count"]=len(items)
            if len(items)>=int(cfg["catalogue_limit"]):raise ValueError("Catalogue truncated")
        except Exception as exc:
            row.update(status="processing_error",error=str(exc));continue
        error=False
        for item in sorted(items,key=lambda x:x["properties"]["datetime"],reverse=True):
            try:
                scene=process(item,aoi,float(cfg["min_coverage"]),str(OUT/"pixel-evidence"),reference_context=False)
                record_history(history,OUT,scene)
                attempted={"scene":scene["scene"],"datetime":scene["datetime"],"errors":scene["errors"],
                    "coverage":{k:v["valid_fraction"] for k,v in scene["indicators"].items()},
                    "negative_review":{k:v["negative_review"] for k,v in scene["indicators"].items()}}
                row["attempted"].append(attempted)
                for k,v in attempted["negative_review"].items():
                    if v["negative_alert"]:alerts.append({"month":month,"scene":scene["scene"],"indicator":k,"percent":v["negative_percent"]})
                if scene["errors"] or set(scene["indicators"])!=set(SPECS) or any(v["pixel_audit"]["status"]!="passed" for v in scene["indicators"].values()):
                    error=True;continue
                if all(v["quality"]=="passes_coverage_screen" for v in scene["indicators"].values()):
                    row.update(status="selected",scene=scene["scene"],observation_datetime=scene["datetime"])
                    scenes.append(scene);break
            except Exception as exc:
                error=True;row["attempted"].append({"scene":item.get("id"),"error":str(exc)})
        if row["status"]!="selected" and error:row["status"]="processing_error"
        print(json.dumps({"month":month,"status":row["status"],"scene":row.get("scene"),"attempts":len(row["attempted"])}),flush=True)
    dump(OUT/"monthly-acquisition.json",{"parameters":cfg,"cutoff":cutoff.isoformat(),"months":rows,"negative_alerts":alerts})
    dump(OUT/"spectral-territorial-report.json",{"type":"spectral_indicators_not_carbon","source":STAC,"aoi":aoi,"results":scenes,"cutoff":cutoff.isoformat()})
    dump(OUT/"monthly-native-history-summary.json",history_summary(history));history.close()
    return rows,alerts

def summarize(db,months,pilot_area):
    db.row_factory=sqlite3.Row
    scenes={r["observation_datetime"][:7]:dict(r) for r in db.execute("SELECT * FROM biomass_scene_summary ORDER BY observation_datetime")}
    output=[];previous=None
    for m in months:
        s=scenes.get(m["month"])
        row={"month":m["month"],"partial":m["partial"],"status":m["status"],"observation_date":None,
             "biomass_t":None,"carbon_t":None,"co2_t":None,"area_valid_ha":None,"area_missing_ha":None,
             "area_common_ha":None,"biomass_initial_common_t":None,"biomass_final_common_t":None,"co2_initial_common_t":None,"co2_final_common_t":None,
             "delta_biomass_t":None,"delta_co2_t":None,"delta_biomass_pct":None,"delta_co2_pct":None}
        if s:
            area=float(s["calculated_area_ha"] or 0)
            row.update(status="calculated" if s["biomass_t"] is not None else "no_data",
                observation_date=s["observation_datetime"][:10],biomass_t=s["biomass_t"],carbon_t=s["carbon_t"],co2_t=s["co2_t"],
                area_valid_ha=area,area_missing_ha=max(0,float(s["polygon_area_ha"])-area))
        elif m["status"]=="no_data":
            row.update(area_valid_ha=0,area_missing_ha=pilot_area)
        if previous and s and previous["biomass_t"] is not None and s["biomass_t"] is not None:
            q=db.execute("""SELECT SUM(a.area_ha) area,SUM(a.biomass_t) b0,SUM(b.biomass_t) bt,
                SUM(a.co2_t) c0,SUM(b.co2_t) ct
                FROM biomass_pixel_results a JOIN biomass_pixel_results b USING(support_id)
                WHERE a.run_id=? AND b.run_id=? AND a.status='calculated' AND b.status='calculated'""",
                (previous["run_id"],s["run_id"])).fetchone()
            if q["area"]:
                d=db.execute("SELECT * FROM co2_change_summary WHERE initial_run=? AND final_run=?",(previous["run_id"],s["run_id"])).fetchone()
                if not d or not math.isclose(q["area"],d["comparable_area_ha"],abs_tol=1e-8):raise ValueError("Common support mismatch")
                dbio=calculate("DELTA-B",{"B_t":q["bt"],"B_0":q["b0"]},db=db)["value"]
                dc=d["delta_co2_t"]
                row.update(area_common_ha=q["area"],biomass_initial_common_t=q["b0"],biomass_final_common_t=q["bt"],
                    co2_initial_common_t=q["c0"],co2_final_common_t=q["ct"],delta_biomass_t=dbio,delta_co2_t=dc,
                    delta_biomass_pct=100*dbio/q["b0"] if q["b0"] else None,delta_co2_pct=100*dc/q["c0"] if q["c0"] else None)
        output.append(row);previous=s
    return output

def main():
    OUT.mkdir(exist_ok=True)
    dbpath=OUT/"pilot10-monthly.sqlite"
    if dbpath.exists():raise ValueError("Use a new output directory; do not overwrite evidence")
    db=sqlite3.connect(dbpath);db.execute("PRAGMA foreign_keys=ON");initialize(db)
    db.executescript((ROOT/"sql/057_pilot10_monthly.sql").read_text())
    cfg=dict(db.execute("SELECT parameter,value FROM pilot10_monthly_parameters"))
    area,raw=db.execute("SELECT area_ha,geometry_geojson FROM pilot_scope WHERE code=?",(cfg["pilot"],)).fetchone()
    aoi=json.loads(raw);policy();db.commit();db.close()
    dump(OUT/"smoke-aoi.geojson",aoi)
    cutoff=min(datetime.now(timezone.utc).date(),date(2026,12,31))
    months,alerts=acquire(cfg,aoi,cutoff)
    subprocess.run([sys.executable,str(ROOT/"pilot10_formula_execution.py"),"--input",str(OUT),"--db",str(dbpath),"--monthly"],check=True)
    db=sqlite3.connect(dbpath);rows=summarize(db,months,area);db.close()
    result={"pilot":cfg["pilot"],"model":"SQL056 v2","cutoff":cutoff.isoformat(),"selection":cfg["selection"],
            "months":rows,"negative_alerts":alerts,"note":"Estimated stock on observed area; no imputation, certification or credit claim. December remains partial until calendar end."}
    dump(OUT/"pilot10-monthly-results.json",result)
    with (OUT/"pilot10-monthly-results.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print("MONTHLY_RESULTS "+json.dumps(result,ensure_ascii=False,allow_nan=False),flush=True)
if __name__=="__main__":main()
