"""Incremental experiment: read only new WorldCereal samples, retain original MARN features and fixed holdout."""
import argparse,csv,io,json,hashlib,random
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from shapely.geometry import shape
from parameters import load
from cultivation_experiment import read_sample,fit,infer

def evaluate(samples,w,b,lo,hi):
    counts=Counter(); rows=[]
    for s in samples:
        p=float(np.median([infer(v,w,b,lo,hi)[1] for v in s["vectors"]]))
        pred="cultivated" if p>=hi else "noncultivated" if p<=lo else "undetermined"
        expected=s["properties"]["candidate_class"];counts[expected+"->"+pred]+=1
        rows.append({"id":s["id"],"reference_class":expected,"predicted":pred,"probability":p,"reference_date":s.get("reference_date"),"reference_date_gap_days":s.get("reference_date_gap_days"),"block":s["block"]})
    return {"n":len(samples),"matrix":dict(counts),"agreement":sum(counts[k+"->"+k] for k in ("cultivated","noncultivated"))/len(samples) if samples else None,"predictions":rows}
def pilot_areas(pilot,names,w,b,lo,hi):
    totals=defaultdict(float);rows=[]
    for p in pilot["pixels"]:
        f=p["features"]
        label,prob=infer([f[k] for k in names],w,b,lo,hi) if all(k in f for k in names) else ("undetermined",None)
        totals[label]+=p["area_m2"];rows.append({"row":p["row"],"col":p["col"],"class":label,"probability":prob,"area_m2":p["area_m2"]})
    area=pilot["total_m2"]
    assert abs(sum(totals.values())-area)<1e-5
    return {"areas":{k:{"ha":totals[k]/10000,"percent":totals[k]/area*100} for k in ("cultivated","noncultivated","undetermined")},"pixels":rows}
def main():
    a=argparse.ArgumentParser()
    for k in ("worldcereal","baseline","pilot","out"):a.add_argument("--"+k,type=Path,required=True)
    args=a.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    data=load();cfg={r["parameter"]:r["value"] for r in data["cultivation_calibration_parameters"]};wc={r["parameter"]:r["value"] for r in data["worldcereal_parameters"]}
    cols=json.loads((args.worldcereal/"collections.json").read_text());leg={r["ewoc_code"].replace("-",""):r for r in csv.DictReader(io.StringIO((args.worldcereal/"official-legend.csv").read_text(encoding="utf-8-sig")),delimiter=";")}
    rec=next(r for r in cols if r["collection_id"]==wc["experiment_collection"])
    meta={x["name"]:x["value"] for x in rec["metadata"]}
    if meta.get("OriginalDataSet:Provider:Code:")!="IIASA" or meta.get("OriginalDataSet:License:TypeOfLicense:")!="CC_BY":raise ValueError("Unexpected source/license")
    selected=[];excluded=[]
    for f in rec["sample_features"]:
        pr=f["properties"];code=str(pr["ewoc_code"]);g=shape(f["geometry"]);reason=None
        if str(pr.get("extract"))!=wc["experiment_extract_flag"]:reason="extraction_flag"
        elif leg.get(code,{}).get("level_1")!=wc["experiment_class"]:reason="not_explicit_cultivated"
        elif g.is_empty or not g.is_valid or g.geom_type not in ("Polygon","MultiPolygon"):reason="invalid_polygon"
        if reason:excluded.append({"sample_id":pr["sample_id"],"reason":reason});continue
        selected.append({"type":"Feature","geometry":f["geometry"],"properties":{"source":rec["collection_id"],"object_id":pr["sample_id"],"candidate_class":"cultivated","reference_observation_date":pr["valid_time"],"ewoc_code":code,"quality_score_lc":pr.get("quality_score_lc"),"license":"CC_BY","citation":meta.get("OriginalDataSet:License:RequiredCitation:")}})
    (out/"selection.json").write_text(json.dumps({"selected":selected,"excluded":excluded,"collection":rec["collection_id"],"metadata":meta},indent=2))
    pilot=json.loads((args.pilot/"step2-satellite.json").read_text())
    old=json.loads((args.baseline/"draft-model.json").read_text())
    prior=[json.loads(p.read_text()) for p in sorted((args.baseline/"external").glob("sample-*/features.json"))]
    train=[s for s in prior if s["id"] in old["train_ids"] and s["status"]=="experimental_features"];hold=[s for s in prior if s["id"] in old["holdout_ids"] and s["status"]=="experimental_features"]
    assert len(train)==len(old["train_ids"]) and len(hold)==len(old["holdout_ids"])
    root=out/"external";root.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=int(cfg["experiment_workers"])) as pool:
        samples=list(pool.map(read_sample,[(1000+i,f,data,cfg,pilot["dates"],root) for i,f in enumerate(selected)]))
    valid=[s for s in samples if s["status"]=="experimental_features"]
    old_train_blocks={tuple(s["block"]) for s in train};old_hold_blocks={tuple(s["block"]) for s in hold}
    groups=defaultdict(list);excluded_overlap=[]
    for s in valid:
        block=tuple(s["block"])
        if block in old_train_blocks or block in old_hold_blocks:excluded_overlap.append(s["id"]);continue
        groups[block].append(s)
    keys=sorted(groups);random.Random(int(cfg["selection_seed"])).shuffle(keys)
    n=max(1,round(len(keys)*float(cfg["experiment_holdout_fraction"])))
    new_hold=[s for k in keys[:n] for s in groups[k]];new_train=[s for k in keys[n:] for s in groups[k]]
    lo,hi=old["lower_probability"],old["upper_probability"];w0=np.array(old["coefficients"]);b0=old["intercept"]
    summary={"status":"experimental_only","selected":len(selected),"usable":len(valid),"failed":len(selected)-len(valid),"new_train":len(new_train),"new_holdout":len(new_hold),"excluded_spatial_overlap":excluded_overlap,"old_train_reused":len(train),"old_holdout_reused":len(hold),"baseline_marn":evaluate(hold,w0,b0,lo,hi),"baseline_worldcereal":evaluate(new_hold,w0,b0,lo,hi),"pilot_unchanged":True}
    if new_train and new_hold:
        w,b=fit(train+new_train,cfg);summary["augmented_marn"]=evaluate(hold,w,b,lo,hi);summary["augmented_worldcereal"]=evaluate(new_hold,w,b,lo,hi)
        result=pilot_areas(pilot,old["features"],w,b,lo,hi);summary["pilot_experimental_areas"]=result["areas"]
        (out/"pilot-experimental.json").write_text(json.dumps(result,indent=2))
        (out/"draft-model.json").write_text(json.dumps({"status":"draft","features":old["features"],"coefficients":w.tolist(),"intercept":b,"lower_probability":lo,"upper_probability":hi,"old_train_ids":old["train_ids"],"new_train_ids":[s["id"] for s in new_train],"old_holdout_ids":old["holdout_ids"],"new_holdout_ids":[s["id"] for s in new_hold]},indent=2))
    else:summary["reason"]="Not enough distinct new blocks for augmentation and holdout"
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in summary.items() if k not in ("baseline_marn","baseline_worldcereal","augmented_marn","augmented_worldcereal")},allow_nan=False))
    for k in ("baseline_marn","baseline_worldcereal","augmented_marn","augmented_worldcereal"):
        if k in summary:print(k,json.dumps({q:v for q,v in summary[k].items() if q!="predictions"}))
if __name__=="__main__":main()
