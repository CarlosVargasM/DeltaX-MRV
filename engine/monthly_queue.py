"""Months still missing in the published histories, for every territory of the master.

The most recent months go first in all the territories. A month already complete is not calculated
again while the geometry of the territory is the same. GitHub accepts 256 jobs per run, so the rest
stays for the next one.
"""
import argparse,json
from pathlib import Path
from master_aoi import ROOT,geometry_sha256
from month_period import months

JOBS=250

def published(folder,ident,sha):
    path=Path(folder)/(ident+".json")
    data=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return data if data.get("geometry_sha256")==sha else {}

def pending(folder,wanted=None,start=None,end=None,root=ROOT,today=None):
    rows=json.loads((root/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))
    master=json.loads((root/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
    ids=[r["id"] for r in rows]
    if wanted and set(wanted)-set(ids):raise ValueError("Not in the master: "+", ".join(sorted(set(wanted)-set(ids))))
    done={i:{m["month"] for m in published(folder,i,geometry_sha256(i,master)).get("monthly",[]) if m["status"]=="complete"} for i in wanted or ids}
    return [{"territory":i,"month":m} for m in reversed(months(start,end,today)) for i in done if m not in done[i]]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--published",default=str(ROOT/"data/history"))
    p.add_argument("--territory",nargs="*");p.add_argument("--start");p.add_argument("--end");a=p.parse_args()
    queue=pending(a.published,a.territory,a.start or None,a.end or None)
    print(json.dumps({"total":len(queue),"jobs":queue[:JOBS]}))

if __name__=="__main__":main()
