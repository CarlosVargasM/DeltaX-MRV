"""SQL-scoped inputs and same-support dependencies; no cross-method matching."""
import json
from formula_engine import calculate,registry
def bindings(db):
    result={}
    for c,s,t,k,u,d in db.execute("SELECT code,symbol,binding_type,source_key,unit,source_detail FROM formula_input_bindings"):
        result.setdefault(c,{})[s]=(t,k,u,d)
    assert set(result)==set(registry())
    assert all(set(result[c])==set(json.loads(r["inputs_json"])) for c,r in registry().items())
    return result

def resolve(db,run_id,code,support,seen=()):
    if code in seen:raise ValueError("Circular dependency")
    spec=registry()[code]; vals={}; missing={}; refs={}
    for sym,(kind,key,unit,detail) in bindings_cached(db)[code].items():
        if sym in spec["fixed"]:
            vals[sym]=spec["fixed"][sym];refs[sym]="SQL:"+code+":"+sym;continue
        row=db.execute("SELECT value_json,unit,source_ref FROM formula_input_observations WHERE run_id=? AND code=? AND support_id=? AND symbol=?",(run_id,code,support,sym)).fetchone()
        if row:
            if row[1]!=unit:raise ValueError("Input unit mismatch: "+code+"/"+sym)
            if kind=="own_stock_required":raise ValueError("Own stock requires PROV verified model execution")
            vals[sym]=json.loads(row[0]);refs[sym]=row[2];continue
        if kind=="derived_same_support":
            r,_,_,_=resolve(db,run_id,key,support,seen+(code,))
            if r["status"]=="calculated":
                vals[sym]=r["value"];refs[sym]="derived:"+key+":"+support;continue
        missing[sym]={"binding_type":kind,"source":detail,"unit":unit}
    r=calculate(code,vals,reference=True)
    if r["status"]=="no_data":r["status"]="required_inputs_unavailable"
    return r,vals,missing,refs

def bindings_cached(db):
    # Each invocation reads SQL; no stale global connection cache.
    return bindings(db)

def ingest(db,run_id,code,support,vals,source):
    for sym,v in vals.items():
        row=db.execute("SELECT unit,binding_type FROM formula_input_bindings WHERE code=? AND symbol=?",(code,sym)).fetchone()
        if not row:raise ValueError("Unknown formula input")
        if row[1]=="own_stock_required":raise ValueError("No unverified stock input")
        db.execute("INSERT OR REPLACE INTO formula_input_observations VALUES (?,?,?,?,?,?,?)",(run_id,code,support,sym,json.dumps(v,allow_nan=False),row[0],source))
