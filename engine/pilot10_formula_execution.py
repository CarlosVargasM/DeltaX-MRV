"""Execute available formula paths from the real pilot evidence, never external stock."""
import json,sqlite3,hashlib
from pathlib import Path
from parameters import initialize
from formula_engine import calculate
from own_carbon_provenance import check_publication

ROOT=Path(__file__).resolve().parent.parent
def main():
    with sqlite3.connect(":memory:") as db:
        initialize(db)
        models=db.execute("SELECT model_id,version FROM own_carbon_models ORDER BY model_id").fetchall()
        inputs=db.execute("SELECT input_id,period_year FROM own_carbon_inputs WHERE pilot=? AND period_year=?",("PILOT-10HA",2026)).fetchall()
        formulas=db.execute("SELECT code FROM formula_execution ORDER BY code").fetchall()
    gp=ROOT/"evidence/pilot10-gedi-v003-coverage-final.json"
    ap=ROOT/"evidence/pilot10-continuacion-pasos4-5.json"
    g=json.loads(gp.read_text()); a=json.loads(ap.read_text())
    assert g["pilot"]==a["pilot"]=="PILOT-10HA"
    assert g["eligible"]==0 and a["atl08"]["eligible_segments"]==0
    results=[]
    for (code,) in formulas:
        r=calculate(code,{},reference=True)
        results.append(r)
    report={"pilot":"PILOT-10HA","period_year":2026,"registered_models":models,"registered_inputs":inputs,
        "status":"no_own_model" if not models else "no_own_result",
        "gedi_eligible":g["eligible"],"atl08_eligible":a["atl08"]["eligible_segments"],
        "atl08_truncated_queries":a["atl08"]["truncated_queries"],
        "source_evidence":[{"path":str(x.relative_to(ROOT)),"sha256":hashlib.sha256(x.read_bytes()).hexdigest()} for x in (gp,ap)],
        "formula_attempts":results,"publication_check":check_publication(),
        "note":"Availability execution only. No registered density or model substituted; no biomass estimates published. ATL08 truncation is not proof of no coverage."}
    out=ROOT/"pilot10-formula-execution.json"
    out.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
