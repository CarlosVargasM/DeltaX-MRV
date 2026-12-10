"""SQL065 v2 presentation-only projection of existing SQL056 variations."""
import argparse,json,math,sqlite3
from pathlib import Path
def apply(db, records):
    rows=[]
    for key,r in records.items():
        cid,month=r['cooperative'],r['month']
        if key!=cid+'/'+month:raise ValueError('Invalid identity')
        status=r['comparison_status'];v=r.get('delta_co2_t')
        if v is not None and (isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v)):
            raise ValueError('Invalid original variation')
        rows.append((cid,month,status,v))
    with db:
        db.executemany('INSERT INTO co2_presentation_input VALUES(?,?,?,?) ON CONFLICT(cooperative_id,month) DO UPDATE SET comparison_status=excluded.comparison_status,delta_co2_t=excluded.delta_co2_t',rows)
    cur=db.execute('SELECT cooperative_id,month,original_delta_co2_t,previous_variation_month,previous_delta_co2_t,next_variation_month,next_delta_co2_t,presentation_co2_t,presentation_status,presentation_version FROM co2_presentation_v2')
    out={}
    for cid,month,original,prev_month,previous,next_month,following,value,status,version in cur:
        key=cid+'/'+month
        if key not in records:continue
        if original!=records[key].get('delta_co2_t'):raise ValueError('Original mismatch')
        out[key]={**records[key],'previous_variation_month':prev_month,'previous_delta_co2_t':previous,'next_variation_month':next_month,'next_delta_co2_t':following,'presentation_co2_t':value,'presentation_status':status,'presentation_version':version}
    assert len(out)==len(records)
    return out
if __name__=='__main__':
    from parameters import initialize
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--db',default=':memory:');a=p.parse_args()
    with sqlite3.connect(a.db) as db:
        initialize(db);out=apply(db,json.loads(Path(a.input).read_text()))
    Path(a.output).write_text(json.dumps(out,ensure_ascii=False,allow_nan=False))
