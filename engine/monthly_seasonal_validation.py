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
    result["seasonal_control_note"]="Observed historical range, not a confidence interval. No removal of signed biomass changes, no correction factor, no proof of dry biomass loss. Missing historical scenes limit the reference."
    (out/"monthly-seasonal-results.json").write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    (out/"seasonal-summary.json").write_text(json.dumps(summary,indent=2))
    db.close()
    print("SEASONAL_CONTROL "+json.dumps({"selected_months":len(selected),"summary":summary}),flush=True)

if __name__=="__main__":main()
