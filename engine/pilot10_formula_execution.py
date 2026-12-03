"""Execute the catalogue against existing original native-grid pilot observations; no stock substitution."""
import argparse,hashlib,json,sqlite3,collections
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from parameters import initialize
from formula_engine import calculate,registry
from own_carbon_provenance import check_publication
ROOT=Path(__file__).resolve().parent.parent
def jd(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":"))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--input",required=True);parser.add_argument("--db",required=True);args=parser.parse_args()
    inp=Path(args.input);rp=inp/"spectral-territorial-report.json";report=json.loads(rp.read_text());runid="PILOT-10HA-2026-"+digest(rp)[:16]+"-SQL054"
    db=sqlite3.connect(args.db);db.execute("PRAGMA foreign_keys=ON");initialize(db)
    geom=json.loads(db.execute("SELECT geometry_geojson FROM pilot_scope WHERE code='PILOT-10HA'").fetchone()[0])
    assert json.loads((inp/"smoke-aoi.geojson").read_text())==geom
    db.execute("INSERT OR REPLACE INTO formula_execution_runs VALUES (?,?,?,?,?,?)",(runid,"PILOT-10HA",2026,digest(rp),"catalogue_reference",datetime.now(timezone.utc).isoformat()))
    db.execute("DELETE FROM formula_execution_results WHERE run_id=?",(runid,))
    counts=collections.defaultdict(collections.Counter);errors=[];sources=[]
    def store(code,support,vals,source,expected=None):
        try:r=calculate(code,vals,reference=True)
        except ValueError as e:
            r={"status":"processing_error","value":None,"missing":[]};errors.append([code,support,str(e)])
        if expected is not None and (r["value"] is None or abs(r["value"]-expected)>1e-6):
            errors.append([code,support,"Original arithmetic discrepancy"])
        counts[code][r["status"]]+=1
        db.execute("INSERT INTO formula_execution_results VALUES (?,?,?,?,?,?,?,?)",(runid,code,support,r["status"],jd(r["value"]) if r["value"] is not None else None,jd(vals),jd(r["missing"]),source))
    fields={"B08":"nir","B04":"red","B02":"blue","B05":"rededge1","B11":"swir16","B12":"swir22"}
    for scene in report["results"]:
        sid=scene["scene"];assert scene["datetime"].startswith("2026-");arrays={}
        for code,item in scene["indicators"].items():
            if code not in fields and code not in ("NDVI","EVI","SAVI","NDRE","NDMI","NBR"):continue
            proof=item["pixel_audit"];p=inp/"pixel-evidence"/proof["file"];sha=digest(p);assert sha==proof["sha256"];sources.append({"file":p.name,"sha256":sha})
            with np.load(p,allow_pickle=False) as f:arrays[code]={k:f[k] for k in f.files}
            a=arrays[code];meta=json.loads(a["metadata"].item());assert meta["scene"]==sid and meta["indicator"]==code
            source=sha;mask=a["operational_valid"];assert int(mask.sum())==proof["operational_pixels"]
            for row,col in zip(*np.nonzero(mask)):
                support=f"{sid}:{item['resolution_m']}m:{row}:{col}"
                vals={k:float(a["reflectance_"+fields[k]][row,col]) for k in json.loads(registry()[code]["inputs_json"])}
                expected=float(a["operational"][row,col]);store(code,support,vals,source,expected)
                if code=="NDVI":
                    store("WAPOR-FPAR",support,{"NDVI":expected},source)
                    store("USGS-MSAVI",support,{"NIR":vals["B08"],"R":vals["B04"]},source)
                if code in ("NDVI","NDMI"):
                    # Nominal native cell area only; never sum overlapping grids as polygon area.
                    store("AREA",support,{"ancho_m":abs(meta["affine"][0]),"largo_m":abs(meta["affine"][4])},source)
        a,b=arrays["NDMI"],arrays["NBR"]
        ma,mb=(json.loads(x["metadata"].item()) for x in (a,b))
        assert ma["affine"]==mb["affine"] and ma["crs"]==mb["crs"] and a["operational_valid"].shape==b["operational_valid"].shape
        for row,col in zip(*np.nonzero(a["operational_valid"]&b["operational_valid"])):
            store("USGS-NBR2",f"{sid}:20m:{row}:{col}",{"SWIR1":float(a["reflectance_swir16"][row,col]),"SWIR2":float(b["reflectance_swir22"][row,col])},scene["indicators"]["NDMI"]["pixel_audit"]["sha256"]+":"+scene["indicators"]["NBR"]["pixel_audit"]["sha256"])
    # No substitutions from third-party stock. Unmapped inputs are not confirmed missing measurements.
    for code,spec in registry().items():
        if code in counts:continue
        r=calculate(code,{},reference=True)
        db.execute("INSERT INTO formula_execution_results VALUES (?,?,?,?,?,?,?,?)",(runid,code,"catalogue","inputs_not_mapped",None,"{}",jd(r["missing"]),"No compatible input adapter for this pilot and formula"))
        counts[code]["inputs_not_mapped"]+=1
    db.commit();assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok";assert not db.execute("PRAGMA foreign_key_check").fetchall()
    summary={"pilot":"PILOT-10HA","period_year":2026,"run_id":runid,"formula_count":len(registry()),"counts":{k:dict(v) for k,v in sorted(counts.items())},"calculated_formulas":sum(v["calculated"]>0 for v in counts.values()),"calculated_rows":sum(v["calculated"] for v in counts.values()),"sources":sources,"errors":errors,"publication_check":check_publication(),"registered_models":db.execute("SELECT model_id FROM own_carbon_models").fetchall(),"scope":"Reference arithmetic on original native satellite observations; no own biomass stock estimate or historical replacement."}
    db.close();Path("pilot10-formula-execution.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False));print(jd(summary));assert not errors
if __name__=="__main__":main()
