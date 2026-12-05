"""Compare each selected monthly observation with earlier same-month native observations.
Descriptive evidence only; do not invent a loss threshold or change SQL056.
"""
import argparse, json, sqlite3, csv
from pathlib import Path

def validate(db, selected):
    db.execute("CREATE TEMP TABLE selected_months(month TEXT PRIMARY KEY,scene TEXT NOT NULL)")
    db.executemany("INSERT INTO selected_months VALUES (?,?)", selected)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS seasonal_validation(
        month TEXT, scene TEXT, indicator TEXT, native_support TEXT, current_value REAL,
        historical_count INTEGER, historical_years INTEGER, historical_min REAL,
        historical_max REAL, historical_mean REAL, status TEXT,
        PRIMARY KEY(month,indicator,native_support));
    DELETE FROM seasonal_validation;
    INSERT INTO seasonal_validation
    WITH comparison AS (
      SELECT m.month,c.scene,c.indicator,c.native_support,c.value,
      COUNT(h.value) n,COUNT(DISTINCT substr(h.day,1,4)) years,
      MIN(h.value) low,MAX(h.value) high,AVG(h.value) mean
      FROM selected_months m JOIN current.history_pixel c ON c.scene=m.scene AND c.status='observed'
      LEFT JOIN history_pixel h ON h.indicator=c.indicator AND h.native_support=c.native_support
      AND substr(h.day,6,2)=substr(m.month,6,2) AND substr(h.day,1,4)<substr(m.month,1,4)
      AND h.status='observed'
      GROUP BY m.month,c.scene,c.indicator,c.native_support,c.value
    )
    SELECT *,CASE WHEN n=0 THEN 'no_historical_data'
      WHEN value<low THEN 'below_observed_history'
      WHEN value>high THEN 'above_observed_history'
      ELSE 'within_observed_history' END FROM comparison;
    """)
    db.commit()
    db.row_factory=sqlite3.Row
    return [dict(r) for r in db.execute("""SELECT month,indicator,status,count(*) pixels,
      min(historical_years) min_years,max(historical_years) max_years
      FROM seasonal_validation GROUP BY month,indicator,status ORDER BY month,indicator,status""")]

INDICES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")

def footprint(native):
    crs,x,y,w,h=json.loads(native)
    return crs,x,min(y,y+h),x+w,max(y,y+h)

def contains(outer,inner):
    return outer[0]==inner[0] and outer[1]<=inner[1] and outer[2]<=inner[2] and outer[3]>=inner[3] and outer[4]>=inner[4]

def native_context(rows):
    # Native footprint retained; 20m measurement is context, never a 10m estimate.
    groups={}
    for row in rows:
        d=dict(row); key=(d["scene"],d["indicator"]); groups.setdefault(key,[]).append((footprint(d["native_support"]),d))
    return groups

def context_for(groups,scene,ndvi_support):
    target=footprint(ndvi_support); result={}
    for indicator in INDICES:
        hits=[d for b,d in groups.get((scene,indicator),[]) if contains(b,target)]
        if len(hits)>1:raise ValueError("Ambiguous native context")
        if hits:
            d=hits[0]
            result[indicator]={k:d[k] for k in ("native_support","current_value","historical_count","historical_years","historical_min","historical_max","status")}
        else:result[indicator]=None
    return result

def joint(db,folder,result):
    import math
    db.executescript((Path(__file__).resolve().parent/"sql/060_joint_pixel_validation.sql").read_text())
    db.execute("DELETE FROM joint_pixel_validation")
    db.execute("ATTACH DATABASE ? AS biomass",(str((folder/"pilot10-monthly.sqlite").resolve()),))
    db.row_factory=sqlite3.Row
    groups=native_context(db.execute("SELECT * FROM seasonal_validation"))
    ndvi={}
    for d in db.execute("SELECT scene,row,col,native_support,value FROM current.history_pixel WHERE indicator='NDVI' AND status='observed'"):
        ndvi[(d["scene"],d["row"],d["col"])]=(d["native_support"],d["value"])
    runs={r["observation_datetime"][:7]:dict(r) for r in db.execute("SELECT * FROM biomass.biomass_runs")}
    by_month={}
    for initial,final in zip(result["months"],result["months"][1:]):
        month=final["month"]
        if final["delta_co2_t"] is None:continue
        a,b=runs[initial["month"]],runs[month]
        rows=db.execute("""SELECT p.support_id,p.row_index,p.col_index,q.row_index end_row,q.col_index end_col,
        p.area_ha,p.biomass_t b0,q.biomass_t bt,p.co2_t c0,q.co2_t ct,p.inputs_json i0,q.inputs_json it
        FROM biomass.biomass_pixel_results p JOIN biomass.biomass_pixel_results q USING(support_id)
        WHERE p.run_id=? AND q.run_id=? AND p.status='calculated' AND q.status='calculated'""",(a["run_id"],b["run_id"])).fetchall()
        stats={}
        for r in rows:
            na=ndvi[(a["scene"],r["row_index"],r["col_index"])]
            nb=ndvi[(b["scene"],r["end_row"],r["end_col"])]
            if footprint(na[0])!=footprint(nb[0]):raise ValueError("NDVI spatial support mismatch")
            if not all(math.isclose(n[1],json.loads(r[k])["NDVI"],abs_tol=1e-8) for n,k in ((na,"i0"),(nb,"it"))):raise ValueError("NDVI biomass input mismatch")
            ca=context_for(groups,a["scene"],na[0]);cb=context_for(groups,b["scene"],nb[0])
            directions={}
            for i in INDICES:
                u,v=ca[i],cb[i]
                if u is None or v is None or u["native_support"]!=v["native_support"]:
                    directions[i]=None
                else:
                    diff=v["current_value"]-u["current_value"]
                    directions[i]={"delta":diff,"sign":"decrease" if diff<0 else "increase" if diff>0 else "unchanged"}
            complete=all(x is not None for x in directions.values())
            dbio=r["bt"]-r["b0"];dc=r["ct"]-r["c0"]
            sign="decrease" if dc<0 else "increase" if dc>0 else "unchanged"
            k=(sign,complete)
            st=stats.setdefault(k,{"sign":sign,"complete_six_indicator_context":complete,"pixels":0,"area_ha":0.0,"delta_biomass_t":0.0,"delta_co2_t":0.0,"indicator_directions":{i:{} for i in INDICES},"final_historical_position":{i:{} for i in INDICES}})
            st["pixels"]+=1;st["area_ha"]+=r["area_ha"];st["delta_biomass_t"]+=dbio;st["delta_co2_t"]+=dc
            for i in INDICES:
                sign_i=directions[i]["sign"] if directions[i] else "no_comparable_data"
                st["indicator_directions"][i][sign_i]=st["indicator_directions"][i].get(sign_i,0)+1
                pos=cb[i]["status"] if cb[i] else "no_comparable_data"
                st["final_historical_position"][i][pos]=st["final_historical_position"][i].get(pos,0)+1
            db.execute("INSERT INTO joint_pixel_validation VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(month,a["scene"],b["scene"],r["support_id"],r["area_ha"],dbio,dc,na[1],nb[1],json.dumps(ca),json.dumps(cb),json.dumps(directions),int(complete)))
        totals=list(stats.values())
        for key,expected in (("area_ha",final["area_common_ha"]),("delta_biomass_t",final["delta_biomass_t"]),("delta_co2_t",final["delta_co2_t"])):
            if not math.isclose(sum(x[key] for x in totals),expected,rel_tol=1e-8,abs_tol=1e-7):raise ValueError("Reconciliation failed: "+month+" "+key)
        by_month[month]=totals
        final["joint_control"]=totals
        final["joint_control_status"]="executed_reconciled" if totals else "no_comparable_data"
    db.commit()
    return by_month

def test_footprint():
    a=json.dumps(["EPSG:32616",0,20,20,-20]);b=json.dumps(["EPSG:32616",10,10,10,-10])
    assert contains(footprint(a),footprint(b))
    assert not contains(footprint(b),footprint(a))
    assert not contains(footprint(a),footprint(json.dumps(["EPSG:32617",10,10,10,-10])))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--historical",required=True);p.add_argument("--monthly",required=True);p.add_argument("--out",required=True)
    a=p.parse_args();folder=Path(a.monthly);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    acquisition=json.loads((folder/"monthly-acquisition.json").read_text())
    result=json.loads((folder/"pilot10-monthly-results.json").read_text())
    selected=[(r["month"],r["scene"]) for r in acquisition["months"] if r.get("status")=="selected"]
    src=sqlite3.connect(a.historical);db=sqlite3.connect(out/"seasonal-validation.sqlite")
    src.backup(db);src.close()
    db.execute("ATTACH DATABASE ? AS current",(str((folder/"monthly-native-history.sqlite").resolve()),))
    summary=validate(db,selected)
    for row in result["months"]:
        observations=[x for x in summary if x["month"]==row["month"]]
        row["seasonal_control"]=observations
        row["seasonal_control_status"]="historical_comparison_executed" if observations else "no_comparable_observations"
        row["biomass_change_validation"]="not_confirmed_by_spectral_history_alone"
    test_footprint()
    joint_results=joint(db,folder,result)
    (out/"joint-summary.json").write_text(json.dumps(joint_results,indent=2,allow_nan=False))
    print("JOINT_CONTROL "+json.dumps(joint_results,allow_nan=False),flush=True)
    result["seasonal_control_note"]="Observed historical range, not a confidence interval. No removal of signed biomass changes, no correction factor, no proof of dry biomass loss. Missing historical scenes limit the reference."
    (out/"monthly-seasonal-results.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    (out/"seasonal-summary.json").write_text(json.dumps(summary,indent=2))
    db.close()
    print("SEASONAL_CONTROL "+json.dumps({"selected_months":len(selected),"summary":summary}),flush=True)

if __name__=="__main__":main()
