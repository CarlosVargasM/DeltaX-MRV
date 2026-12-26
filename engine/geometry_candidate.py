"""Compare a rebuilt FTW geometry with the official master. It only reads the master.

The rebuild is an experiment: its result is a candidate. This program says which territories
would change and leaves a report. Replacing the master is a decision of the project owner and
no program or workflow of this repository does it.
"""
import argparse,hashlib,json
from pathlib import Path
from ftw_coordinate_registry import APPROVAL

ENGINE=Path(__file__).resolve().parent
OFFICIAL=ENGINE/"DeltaX-Master-Geometries.json"

def isolated(path):
    """Output folder of an experiment. The folders of the official masters are refused."""
    path=Path(path).resolve()
    if path==ENGINE.parent or path==ENGINE or ENGINE in path.parents:
        raise ValueError("The experimental output cannot be written next to the official masters: "+str(path))
    return path

def compare(official,candidate):
    old,new=official["cooperatives"],candidate["cooperatives"]
    rows=[]
    for ident in sorted(set(old)|set(new)):
        a,b=old.get(ident),new.get(ident)
        if b is None or b.get("status")!="validated":state="not_rebuilt"
        elif a is None:state="added"
        elif a.get("sha256")==b.get("sha256"):state="identical"
        else:state="different"
        approved=((a or {}).get("scope_approval") or {})
        rows.append({"id":ident,"result":state,"official_sha256":(a or {}).get("sha256"),"candidate_sha256":(b or {}).get("sha256"),
            "official_area_ha":(a or {}).get("union_area_ha"),"candidate_area_ha":(b or {}).get("union_area_ha"),
            "approved_by_owner":approved.get("status")==APPROVAL and approved.get("geometry_sha256")==(a or {}).get("sha256"),
            "error":(b or {}).get("error")})
    count=lambda s:sum(r["result"]==s for r in rows)
    return {"status":"candidate_only","replaces_master":False,"territories":len(rows),
        **{s:count(s) for s in ("identical","different","added","not_rebuilt")},"rows":rows}

def main():
    p=argparse.ArgumentParser();p.add_argument("--candidate",type=Path,required=True);p.add_argument("--output",required=True)
    a=p.parse_args();out=isolated(a.output);raw=OFFICIAL.read_bytes()
    report=compare(json.loads(raw),json.loads(a.candidate.read_text(encoding="utf-8")))
    report["official_master_sha256"]=hashlib.sha256(raw).hexdigest()
    out.mkdir(parents=True,exist_ok=True)
    (out/"comparison.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("CANDIDATE",json.dumps({k:v for k,v in report.items() if k!="rows"}))
    for r in report["rows"]:
        if r["result"]!="identical":print("CANDIDATE_CHANGE",json.dumps(r,ensure_ascii=False))
    if report["not_rebuilt"]:raise SystemExit("Incomplete candidate; the official master is unchanged")

if __name__=="__main__":main()
