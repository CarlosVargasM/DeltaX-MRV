"""Run one monitoring cycle for enabled fields; invoke with a scheduler in private deployment."""
import json
from datetime import date,timedelta
from service import conn,now
from parcel_indices import run
from coverage_gate import verified_product_status

def main():
    with conn() as c:
        rows=c.execute("SELECT f.feature FROM fields f JOIN registry r ON f.id=r.id WHERE r.enabled=1").fetchall()
    fs=[json.loads(r[0]) for r in rows]
    if not fs:
        print("No enabled fields");return
    end=date.today()-timedelta(days=1);start=end-timedelta(days=30)
    report=run(fs,str(start),str(end),6,.70,0,1)
    with conn() as c:
        for row in report["results"]:
            payload={**row,"verified_biomass":verified_product_status(),"processed_at":now(),"start":str(start),"end":str(end),
                     "status":"measured" if any(v["quality"]=="passes_coverage_screen" for v in row["indices"].values()) else "no_accepted_measurement"}
            c.execute("UPDATE registry SET result=? WHERE id=? AND enabled=1",(json.dumps(payload,allow_nan=False),row["parcel_id"]))
    print("Processed",len(report["results"]),"enabled fields")
if __name__=="__main__":main()
