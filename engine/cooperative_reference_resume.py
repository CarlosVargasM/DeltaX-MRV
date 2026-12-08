"""Resume catalogue evidence without repeating successful queries; no carbon attribution."""
import json, pathlib, datetime as dt, calendar, concurrent.futures, collections
from cooperative_reference_acquisition import month_row, ROOT, CATALOG
def main():
    prev=pathlib.Path("prior/reference-catalogue-2026.json")
    prior=json.loads(prev.read_text())["rows"]
    old={(r["cooperative_id"],r["month"]):r for r in prior}
    groups=json.loads((ROOT/"data/cooperatives-2026.json").read_text())["cooperatives"]
    assert len(groups)==25 and len({c["id"] for c in groups})==25
    cutoff=dt.datetime.now(dt.timezone.utc).date()
    reused=0
    pending=[]
    out=[]
    for c in groups:
        for m in range(1,13):
            key=f"2026-{m:02d}"
            r=old.get((c["id"],key))
            p=c.get("reference")
            end=dt.date(2026,m,calendar.monthrange(2026,m)[1])
            if r and p and r["status"]=="catalogue_observations_found" and r.get("query",{}).get("intersects",{}).get("coordinates")==[p["lon"],p["lat"]] and r.get("cutoff")==min(cutoff,end).isoformat():
                out.append(dict(r,reused=True))
                reused+=1
            else:
                pending.append((c,m,cutoff))
    def acquire(args):
        c,m,date=args
        row=month_row(c,m,date)
        if c.get("reference",{}).get("status")=="locality_context_only":
            row["scope"]="locality_context_only_not_cooperative_territory"
            row["coordinate_source"]=c["reference"]["coordinate_source"]
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        out.extend(pool.map(acquire,pending))
    out.sort(key=lambda r:(r["cooperative_id"],r["month"]))
    assert len(out)==300
    folder=ROOT/"cooperative-acquisition";folder.mkdir(exist_ok=True)
    (folder/"reference-catalogue-2026.json").write_text(json.dumps({"source":CATALOG,"cutoff":cutoff.isoformat(),"rows":out},ensure_ascii=False,indent=2))
    print(json.dumps({"cooperatives":25,"months":300,"reused_successful":reused,"catalogue_states":dict(collections.Counter(r["status"] for r in out)),"locality_context_periods":sum(r["scope"]=="locality_context_only_not_cooperative_territory" for r in out),"carbon_measurements":0}))
if __name__=="__main__":main()
