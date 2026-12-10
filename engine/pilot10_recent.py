"""Latest usable native-grid observations, exact authorized SQL pilot."""
import json,sqlite3
from pathlib import Path
from datetime import datetime,timezone,timedelta
from parameters import initialize
from sentinel_indices import process,SPECS,SCL_ALLOWED
from sentinel_ndvi import discover,STAC
def main():
    db=sqlite3.connect(":memory:");initialize(db)
    aoi=json.loads(db.execute("SELECT geometry_geojson FROM pilot_scope WHERE code='PILOT-10HA'").fetchone()[0])
    out=Path("recent");out.mkdir(exist_ok=True);(out/"smoke-aoi.geojson").write_text(json.dumps(aoi))
    end=min(datetime.now(timezone.utc).date(),datetime.fromisoformat("2026-12-02").date())
    start=end-timedelta(days=45)
    items=discover(aoi,start.isoformat(),end.isoformat(),limit=100)
    if len(items)>=100:raise RuntimeError("Catalogue truncated")
    items.sort(key=lambda x:x["properties"]["datetime"],reverse=True)
    attempted=[];accepted=[]
    for item in items:
        row=process(item,aoi,.70,str(out/"pixel-evidence"),reference_context=False)
        attempted.append({"scene":row["scene"],"datetime":row["datetime"],"errors":row["errors"],"coverage":{k:v["valid_fraction"] for k,v in row["indicators"].items()},"negative_review":{k:v["negative_review"] for k,v in row["indicators"].items()}})
        if not row["errors"] and set(row["indicators"])==set(SPECS) and all(v["pixel_audit"]["status"]=="passed" and v["quality"]=="passes_coverage_screen" for v in row["indicators"].values()):
            accepted.append(row)
        if len(accepted)>=3:break
    report={"type":"spectral_indicators_not_carbon","source":STAC,"aoi":aoi,"start":start.isoformat(),"end":end.isoformat(),"scl_allowed":list(SCL_ALLOWED),"catalogue_count":len(items),"attempted":attempted,"results":accepted,"retrieved_at":datetime.now(timezone.utc).isoformat()}
    (out/"spectral-territorial-report.json").write_text(json.dumps(report,allow_nan=False,indent=2))
    print(json.dumps({"catalogue_count":len(items),"attempted":attempted,"accepted":[{"scene":x["scene"],"datetime":x["datetime"]} for x in accepted]},allow_nan=False))
    if not accepted:raise SystemExit("No accepted scenes; inspect processing and coverage")
if __name__=="__main__":main()
