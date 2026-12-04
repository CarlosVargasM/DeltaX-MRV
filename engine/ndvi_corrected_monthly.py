"""Recalculate monthly stocks from original B04/B08 evidence and vegetation screen.
No new coefficients, no extrapolation; exclusions are not zero biomass.
"""
import argparse,json,math,sqlite3,hashlib
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from parameters import initialize
from formula_inputs import config,estimate
from formula_engine import calculate
from pixel_audit import CONFIG

def audit_bands(z,entry):
    reflectance={}
    for k in ("red","nir"):
        r=entry["radiometry"][k]
        original=z["source_dn_"+k].astype("float64")
        expected=original*r["scale"]+r["offset"]
        if not np.array_equal(expected,z["reflectance_"+k],equal_nan=True):
            raise ValueError("Radiometric scale/offset mismatch: "+k)
        reflectance[k]=expected
    n,r=reflectance["nir"],reflectance["red"]
    den=n+r
    with np.errstate(divide="ignore",invalid="ignore"):
        ndvi=(n-r)/den
    good=np.isfinite(n)&np.isfinite(r)&(n>=0)&(r>=0)&(den>CONFIG["denominator_min"])&np.isfinite(ndvi)
    return ndvi,good

def main():
    p=argparse.ArgumentParser();p.add_argument("--monthly",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    root=Path(a.monthly);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    source=json.loads((root/"spectral-territorial-report.json").read_text())
    monthly=json.loads((root/"pilot10-monthly-results.json").read_text())
    original=sqlite3.connect(root/"pilot10-monthly.sqlite");original.row_factory=sqlite3.Row
    db=sqlite3.connect(":memory:");initialize(db)
    db.executescript((Path(__file__).parent/"sql/061_ndvi_correction.sql").read_text())
    rules=dict(db.execute("SELECT parameter,value FROM ndvi_correction_rules"))
    cfg=config(db)
    if cfg["selected"]!=["NDVI"]:raise ValueError("Unexpected model")
    scenes={s["datetime"][:7]:s for s in source["results"]}
    runs={r["observation_datetime"][:7]:dict(r) for r in original.execute("SELECT * FROM biomass_runs")}
    output=[];previous={};prev_month=None
    evidence=sqlite3.connect(out/"ndvi-corrected-pixels.sqlite")
    evidence.execute("CREATE TABLE pixels(month TEXT,support TEXT,row INTEGER,col INTEGER,area REAL,scl INTEGER,ndvi REAL,status TEXT,biomass REAL,carbon REAL,co2 REAL,PRIMARY KEY(month,support))")
    for baseline in monthly["months"]:
        m=baseline["month"];row={"month":m,"status":"no_data","biomass_t":None,"carbon_t":None,"co2_t":None,"delta_biomass_t":None,"delta_co2_t":None,"common_area_ha":None,"original_co2_t":baseline["co2_t"]}
        current={};output.append(row)
        if m not in runs or m not in scenes:
            previous={};prev_month=m;continue
        scene=scenes[m];entry=scene["indicators"]["NDVI"];proof=entry["pixel_audit"];file=root/"pixel-evidence"/proof["file"]
        if hashlib.sha256(file.read_bytes()).hexdigest()!=proof["sha256"]:raise ValueError("Evidence hash mismatch")
        with np.load(file,allow_pickle=False) as z:
            ndvi,good=audit_bands(z,entry);scl=z["scl"];inside=z["inside"];saved=z["actual"];cloud=z["cloud_valid"] if "cloud_valid" in z.files else None
            old_mask=inside&np.isin(scl,[4,5])&good
            if cloud is not None:old_mask &= cloud
            mismatch=int(np.count_nonzero(np.isfinite(saved)!=old_mask))
            errors=int(np.count_nonzero(old_mask & (np.abs(saved-ndvi)>CONFIG["recalculation_tolerance"])))
            if mismatch or errors:raise ValueError("NDVI original evidence discrepancy")
            areas=defaultdict(float);counts=Counter()
            for r in original.execute("SELECT * FROM biomass_pixel_results WHERE run_id=?",(runs[m]["run_id"],)):
                y,x=r["row_index"],r["col_index"];ha=r["area_ha"];support=r["support_id"];cls=int(scl[y,x]) if np.isfinite(scl[y,x]) else None
                value=float(np.float32(ndvi[y,x])) if good[y,x] else None
                if not inside[y,x]:status="boundary_unobserved"
                elif cls in map(int,rules["cloud_scl"].split(",")):status="cloud"
                elif cls in map(int,rules["shadow_scl"].split(",")):status="shadow"
                elif cls==int(rules["water_scl"]):status="water"
                elif cloud is not None and not cloud[y,x]:status="additional_cloud_quality"
                elif cls==int(rules["nonvegetated_scl"]):status="nonvegetated_candidate_excluded"
                elif cls!=int(rules["eligible_scl"]):status="other_unavailable"
                elif value is None:status="invalid_reflectance"
                elif value<CONFIG["calculation_minimum"]:status="excluded_negative"
                else:status="eligible"
                v={}
                if status=="eligible":
                    v=estimate(db,{"NDVI":value},ha,cfg);status=v["status"]
                    if status=="calculated":current[support]=(ha,v["biomass_t"],v["carbon_t"],v["co2_t"])
                areas[status]+=ha;counts[status]+=1
                evidence.execute("INSERT INTO pixels VALUES (?,?,?,?,?,?,?,?,?,?,?)",(m,support,y,x,ha,cls,value,status,v.get("biomass_t"),v.get("carbon_t"),v.get("co2_t")))
            row.update(scene=scene["scene"],radiometric_mismatches=mismatch,ndvi_mismatches=errors,additional_cloud_mask_available=cloud is not None,area_by_status=dict(areas),pixels_by_status=dict(counts),area_total_ha=sum(areas.values()),area_valid_ha=areas.get("calculated",0),infrastructure_specific_verification="not_available")
            if not math.isclose(sum(areas.values()),baseline["area_valid_ha"]+baseline["area_missing_ha"],abs_tol=1e-7):raise ValueError("Area closure failed")
            if current:
                row.update(status="calculated",biomass_t=math.fsum(v[1] for v in current.values()),carbon_t=math.fsum(v[2] for v in current.values()),co2_t=math.fsum(v[3] for v in current.values()))
                row["stock_difference_vs_original_t"]=row["co2_t"]-baseline["co2_t"]
            common=current.keys()&previous.keys()
            if common:
                if any(not math.isclose(current[k][0],previous[k][0],abs_tol=1e-8) for k in common):raise ValueError("Common area mismatch")
                row["common_area_ha"]=math.fsum(current[k][0] for k in common)
                row["delta_biomass_t"]=calculate("DELTA-B",{"B_t":math.fsum(current[k][1] for k in common),"B_0":math.fsum(previous[k][1] for k in common)},db=db)["value"]
                row["delta_co2_t"]=calculate("DELTA-CO2-STOCK",{"CO2_t":math.fsum(current[k][3] for k in common),"CO2_0":math.fsum(previous[k][3] for k in common)},db=db)["value"]
        previous=current;prev_month=m
    evidence.commit();evidence.close()
    result={"pilot":"PILOT-10HA","model":cfg,"months":output,"note":"SCL vegetation candidate screen, not independently verified roads/roofs; no quantitative seasonality correction, no zero substitution."}
    (out/"ndvi-corrected-results.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("NDVI_CORRECTED "+json.dumps(result,allow_nan=False),flush=True)
if __name__=="__main__":main()
