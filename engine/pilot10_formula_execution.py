"""Run the single SQL biomass model on verified original pixel evidence.
Use the coarsest selected native grid; finer observations are area-weighted
only over completely observed support. No fill, no third-party stock."""
import argparse,hashlib,json,sqlite3,math
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from affine import Affine
from shapely.geometry import shape,box
from rasterio.warp import transform_geom
from parameters import initialize
from formula_inputs import config,estimate
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def jd(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))
def read_grid(inp,scene,code):
    proof=scene["indicators"][code]["pixel_audit"];p=inp/"pixel-evidence"/proof["file"]
    if sha(p)!=proof["sha256"] or proof["status"]!="passed":raise ValueError("Invalid source evidence")
    with np.load(p,allow_pickle=False) as f:
        meta=json.loads(f["metadata"].item());a=f["operational"].copy();mask=f["operational_valid"].copy()
    if meta["scene"]!=scene["scene"] or meta["indicator"]!=code or int(mask.sum())!=proof["operational_pixels"]:raise ValueError("Source identity mismatch")
    tr=Affine(*meta["affine"][:6])
    if tr.b!=0 or tr.d!=0 or tr.a<=0 or tr.e>=0:raise ValueError("Unsupported rotated grid")
    return {"array":a,"mask":mask,"tr":tr,"crs":meta["crs"],"sha256":proof["sha256"]}
def cell(grid,r,c):
    a,b=grid["tr"]*(c,r);x,y=grid["tr"]*(c+1,r+1)
    return box(min(a,x),min(b,y),max(a,x),max(b,y))
def observed(grid,poly):
    if poly.is_empty or poly.area<=0:return None
    inv=~grid["tr"];x0,y0,x1,y1=poly.bounds
    corners=[inv*(x,y) for x in (x0,x1) for y in (y0,y1)]
    c0=max(0,math.floor(min(x for x,y in corners)));c1=min(grid["array"].shape[1],math.ceil(max(x for x,y in corners)))
    r0=max(0,math.floor(min(y for x,y in corners)));r1=min(grid["array"].shape[0],math.ceil(max(y for x,y in corners)))
    weighted=0.;area=0.
    for r in range(r0,r1):
        for c in range(c0,c1):
            a=cell(grid,r,c).intersection(poly).area
            if a<=0:continue
            if grid["mask"][r,c] and np.isfinite(grid["array"][r,c]) and grid["array"][r,c]>=0:
                area+=a;weighted+=a*float(grid["array"][r,c])
    if not math.isclose(area,poly.area,rel_tol=1e-8,abs_tol=1e-6):return None
    return weighted/area
def compare_co2(db,run_ids):
    """Compare all chronological pairs of this execution on identical spatial support."""
    from formula_engine import calculate
    from itertools import combinations
    for initial,final in combinations(run_ids,2):
        meta=db.execute("SELECT pilot,period_year,model_code,model_version,configuration_json,source_sha256,engine_sha256,observation_datetime FROM biomass_runs WHERE run_id=?",(initial,)).fetchone()
        end=db.execute("SELECT pilot,period_year,model_code,model_version,configuration_json,source_sha256,engine_sha256,observation_datetime FROM biomass_runs WHERE run_id=?",(final,)).fetchone()
        if not meta or not end or (meta[0],*meta[2:7])!=(end[0],*end[2:7]) or meta[7]>=end[7]:raise ValueError("Incomparable CO2 runs")
        db.execute("INSERT OR IGNORE INTO co2_comparison VALUES (?,?,?)",(initial,final,"DELTA-CO2-STOCK"))
        db.execute("DELETE FROM co2_pixel_change WHERE initial_run=? AND final_run=?",(initial,final))
        rows=db.execute("""SELECT a.support_id,a.area_ha,a.co2_t,b.co2_t,b.area_ha
            FROM biomass_pixel_results a JOIN biomass_pixel_results b ON a.support_id=b.support_id
            WHERE a.run_id=? AND b.run_id=? AND a.status='calculated' AND b.status='calculated'
            AND a.co2_t IS NOT NULL AND b.co2_t IS NOT NULL ORDER BY a.support_id""",(initial,final)).fetchall()
        for support,area,c0,ct,area_end in rows:
            if not math.isclose(area,area_end,rel_tol=1e-8,abs_tol=1e-10):raise ValueError("CO2 comparison area mismatch")
            delta=calculate("DELTA-CO2-STOCK",{"CO2_t":ct,"CO2_0":c0},db=db)["value"]
            if delta is None:raise ValueError("Missing CO2 difference")
            db.execute("INSERT INTO co2_pixel_change VALUES (?,?,?,?,?,?,?)",(initial,final,support,area,c0,ct,delta))
    cur=db.cursor();cur.row_factory=sqlite3.Row
    return [dict(row) for initial,final in combinations(run_ids,2) for row in cur.execute("SELECT * FROM co2_change_summary WHERE initial_run=? AND final_run=?",(initial,final))]
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--db",required=True);p.add_argument("--monthly",action="store_true");args=p.parse_args()
    inp=Path(args.input);rp=inp/"spectral-territorial-report.json";report=json.loads(rp.read_text())
    db=sqlite3.connect(args.db);db.execute("PRAGMA foreign_keys=ON");initialize(db)
    geom=json.loads(db.execute("SELECT geometry_geojson FROM pilot_scope WHERE code='PILOT-10HA'").fetchone()[0])
    if json.loads((inp/"smoke-aoi.geojson").read_text())!=geom or report["aoi"]!=geom:raise ValueError("Pilot mismatch")
    cfg=config(db);manifest_sha=sha(rp);engine_sha=hashlib.sha256(b"".join((ROOT/k).read_bytes() for k in ("pilot10_formula_execution.py","formula_engine.py","formula_inputs.py","sql/056_single_biomass_model.sql"))).hexdigest()
    summaries=[];statuses={};source_hashes={};run_ids=[]
    for scene in sorted(report["results"],key=lambda r:r["datetime"]):
        year=int(scene["datetime"][:4]);month=scene["datetime"][:7]
        if (args.monthly and not ("2025-12"<=month<="2026-12")) or (not args.monthly and year!=2026):raise ValueError("Period mismatch")
        grids={k:read_grid(inp,scene,k) for k in cfg["selected"]}
        grid=max(grids.values(),key=lambda g:abs(g["tr"].a*g["tr"].e))
        if any(g["crs"]!=grid["crs"] for g in grids.values()):raise ValueError("Unaligned CRS")
        poly=shape(transform_geom("EPSG:4326",grid["crs"],geom))
        hashes={k:g["sha256"] for k,g in grids.items()};source_hashes[scene["scene"]]=hashes
        runid=hashlib.sha256(jd([manifest_sha,scene["scene"],cfg,engine_sha,hashes]).encode()).hexdigest()
        run_ids.append(runid)
        grid_id=hashlib.sha256(jd([str(grid["crs"]),list(grid["tr"][:6])]).encode()).hexdigest()
        db.execute("DELETE FROM biomass_pixel_results WHERE run_id=?",(runid,))
        db.execute("INSERT OR REPLACE INTO biomass_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",(runid,"PILOT-10HA",year,scene["scene"],scene["datetime"],manifest_sha,cfg["model_code"],cfg["version"],jd(cfg),engine_sha,datetime.now(timezone.utc).isoformat()))
        areas=[]
        for r in range(grid["array"].shape[0]):
            for c in range(grid["array"].shape[1]):
                clipped=cell(grid,r,c).intersection(poly);a=clipped.area/10000
                if a<=0:continue
                areas.append(a);vals={k:observed(g,clipped) for k,g in grids.items()}
                result=estimate(db,vals,a,cfg)
                statuses[result["status"]]=statuses.get(result["status"],0)+1
                db.execute("INSERT INTO biomass_pixel_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(runid,f"{grid_id}:{r}:{c}",r,c,a,jd(vals),result["status"],jd(result["missing"]),result["agbd_t_ha"],result["biomass_t"],result["carbon_t"],result["co2_t"]))
        if not math.isclose(math.fsum(areas),poly.area/10000,rel_tol=1e-8,abs_tol=1e-7):raise ValueError("Polygon support closure failed")
    comparisons=compare_co2(db,run_ids)
    db.commit();assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok";assert not db.execute("PRAGMA foreign_key_check").fetchall()
    db.row_factory=sqlite3.Row
    summaries=[dict(x) for x in db.execute("SELECT * FROM biomass_scene_summary ORDER BY observation_datetime")]
    result={"pilot":"PILOT-10HA","period_year":None if args.monthly else 2026,"active_models":db.execute("SELECT count(*) FROM formula_catalog").fetchone()[0],"formula":db.execute("SELECT formula FROM formula_catalog").fetchone()[0],"configuration":cfg,"statuses":statuses,"scenes":summaries,"co2_comparisons":comparisons,"sources":source_hashes,"publication":"No credit or verified sequestration claim; no own stock publication without PROV-01 to PROV-03."}
    Path("pilot10-formula-execution.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    print(jd(result));db.close()
if __name__=="__main__":main()
