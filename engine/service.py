"""Local/private DeltaX service. Start with uvicorn service:app --app-dir engine.
Do not expose publicly without authentication and tenant isolation."""
from contextlib import contextmanager
import os,json,sqlite3,uuid,math
from pathlib import Path
from datetime import datetime,timezone
from fastapi import FastAPI,HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from nearby_fields import nearby
from parameters import initialize

ROOT=Path(__file__).resolve().parent.parent
DB=Path(os.environ.get("DELTAX_DB",str(ROOT/"var"/"monitor.sqlite")))
app=FastAPI(title="DeltaX MRV local/private API")
from satellite_archive_api import router as satellite_archive_router
app.include_router(satellite_archive_router)
def now():return datetime.now(timezone.utc).isoformat()
@contextmanager
def conn():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=30)
    c.execute("CREATE TABLE IF NOT EXISTS fields(id TEXT PRIMARY KEY,feature TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS registry(id TEXT PRIMARY KEY,enabled INTEGER NOT NULL,updated TEXT NOT NULL,result TEXT)")
    try:
        initialize(c)
        with c:yield c
    finally:c.close()
class Selection(BaseModel):
    ids:list[str]=Field(min_length=1)
    enabled:bool=True
@app.get("/api/nearby")
def search(lat:float,lon:float,radius:float=30):
    try:d=nearby(lat,lon,radius)
    except ValueError as e:raise HTTPException(400,str(e))
    except Exception:raise HTTPException(502,"FTW source unavailable")
    with conn() as c:
        c.executemany("INSERT OR IGNORE INTO fields VALUES (?,?)",[(str(f["id"]),json.dumps(f)) for f in d["features"]])
    return d
@app.post("/api/monitor")
def monitor(s:Selection):
    ids=list(dict.fromkeys(s.ids))
    with conn() as c:
        for k in ids:
            if not c.execute("SELECT 1 FROM fields WHERE id=?",(k,)).fetchone():raise HTTPException(404,"Unknown candidate field")
        c.executemany("INSERT INTO registry(id,enabled,updated) VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET enabled=excluded.enabled,updated=excluded.updated",[(k,int(s.enabled),now()) for k in ids])
    return {"registered":len(ids),"enabled":s.enabled,"status":"queued_for_next_worker_cycle" if s.enabled else "disabled"}
@app.get("/api/monitor")
def registry():
    with conn() as c:
        rows=c.execute("SELECT r.id,r.enabled,r.updated,r.result,f.feature FROM registry r JOIN fields f ON r.id=f.id").fetchall()
    return {"fields":[{"id":k,"enabled":bool(e),"updated":u,"result":json.loads(r) if r else None,"feature":json.loads(f)} for k,e,u,r,f in rows]}
@app.get("/api/parameters")
def parameters():
    with conn() as c:
        c.row_factory=sqlite3.Row
        return {table:[dict(row) for row in c.execute("SELECT * FROM "+table+" ORDER BY code")]
                for table in ("indicator_parameters","exclusion_parameters","methodology_requirements","cloud_filter_parameters", "spatial_resolution_requirements", "indicator_resolution_status", "external_standard_parameters", "biomass_source_parameters", "biomass_quality_rules", "biomass_freshness_parameters", "biomass_fallback_sources", "negative_review_parameters", "negative_review_procedures", "negative_diagnostic_filters", "biomass_cover_rules", "biomass_cover_transitions", "development_governance_requirements", "coverage_screen_classes", "coverage_gate_parameters", "coverage_reference_sources", "radar_source_parameters", "infrastructure_source_parameters", "vegetation_type_rules", "vegetation_reference_classes", "vegetation_type_parameters", "vegetation_vector_classes", "source_access_register", "source_access_events", "lidar_quality_parameters", "regional_source_register", "canopy_reference_parameters", "source_eligibility_policy", "atl08_read_parameters")}

app.mount("/viewer",StaticFiles(directory=ROOT/"viewer",html=True),name="viewer")
app.mount("/data",StaticFiles(directory=ROOT/"data"),name="public_data")
app.mount("/shared",StaticFiles(directory=ROOT/"shared"),name="shared")
