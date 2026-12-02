"""REDD+ CCAD-GIZ inspired coverage signatures, archived step-2 features only."""
import argparse,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from parameters import load

def vector(s):
    p=[p for p in s["pixels"] if p["vector"] is not None and p["observed_m2"]>0]
    return np.average([x["vector"] for x in p],axis=0,weights=[x["observed_m2"] for x in p])

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    rules={r["parameter"]:r["value"] for r in load()["spectral_signature_rules"]}
    names=rules["features"].split(",")
    prev=json.loads((a.input/"model.json").read_text())
    old=json.loads((a.input/"summary.json").read_text())
    all_rows=json.loads((a.input/"external-features.json").read_text())
    eligible={s["id"]:s for s in all_rows if s["id"]<1000 and s["status"]=="usable" and s["properties"].get("original_label") and s["properties"]["candidate_class"] in ("cultivated","noncultivated")}
    groups=[[eligible[i] for i in ids if i in eligible] for ids in prev["split_ids"]]
    train,val,test=groups
    assert len({tuple(s["block"]) for s in train}&{tuple(s["block"]) for s in val+test})==0
    assert len({tuple(s["block"]) for s in val}&{tuple(s["block"]) for s in test})==0
    by=defaultdict(list)
    for s in train:by[s["properties"]["original_label"]].append(s)
    signatures={}
    for name,ss in sorted(by.items()):
        vectors=np.array([vector(s) for s in ss]);labels={s["properties"]["candidate_class"] for s in ss}
        if len(labels)!=1:raise ValueError("Reference coverage mapping ambiguous")
        signatures[name]={"binary_class":labels.pop(),"n_polygons":len(ss),"mean":vectors.mean(0).tolist(),"minimum":vectors.min(0).tolist(),"maximum":vectors.max(0).tolist(),"std":vectors.std(0).tolist(),"reference_ids":[s["id"] for s in ss]}
    if {s["binary_class"] for s in signatures.values()}!={"cultivated","noncultivated"}:raise ValueError("Both classes required")
    scale=np.std([vector(s) for s in train],axis=0);scale[scale==0]=1
    def predict(v):
        d=[(float(np.linalg.norm((np.array(v)-r["mean"])/scale)),name) for name,r in signatures.items()]
        return signatures[min(d)[1]]["binary_class"]
    def eval_group(ss):
        cm=Counter();rows=[]
        for s in ss:
            areas=defaultdict(float)
            for p in s["pixels"]:
                if p["vector"] is not None:areas[predict(p["vector"])]+=p["observed_m2"]
            pred="cultivated" if areas["cultivated"]>=areas["noncultivated"] else "noncultivated"
            ref=s["properties"]["candidate_class"];cm[ref+"->"+pred]+=1
            rows.append({"id":s["id"],"expected":ref,"predicted":pred})
        return {"n":len(ss),"agreement":sum(v for k,v in cm.items() if k.split("->")[0]==k.split("->")[1])/len(ss) if ss else None,"matrix":dict(cm),"predictions":rows}
    pilot=json.loads((a.input/"pilot-features.json").read_text());totals=defaultdict(float);pixels=[]
    for p in pilot["pixels"]:
        cls=predict(p["vector"]) if p["vector"] is not None else "no_data"
        totals[cls]+=p["observed_m2"];totals["no_data"]+=p["missing_m2"]
        pixels.append({"row":p["row"],"col":p["col"],"class":cls,"observed_m2":p["observed_m2"],"missing_m2":p["missing_m2"],"area_m2":p["area_m2"]})
    area=pilot["area_m2"]
    assert math.isclose(sum(totals.values()),area,rel_tol=1e-8,abs_tol=1e-5)
    result={"status":"experimental_only","source":"CA-12","features":names,"training_coverage_count":len(signatures),"split_counts":[len(x) for x in groups],"validation":eval_group(val),"test":eval_group(test),"areas":{c:{"ha":totals[c]/10000,"percent":100*totals[c]/area} for c in ("cultivated","noncultivated","no_data")},"missing_training_reference_labels":sorted({s["properties"]["original_label"] for s in eligible.values()}-set(signatures)),"pilot_unchanged":True,"no_step1_recalculation":True,"limitations":"Historical MARN labels; coincident multi-year reference polygons not verified, small previously evaluated holdouts, restricted geographic coverage, source data permission pending. Nearest signature is DeltaX adaptation, not the GIZ algorithm."}
    (a.out/"signatures.json").write_text(json.dumps({"features":names,"scale":scale.tolist(),"signatures":signatures},indent=2,ensure_ascii=False))
    (a.out/"pilot-binary.json").write_text(json.dumps({"areas":result["areas"],"pixels":pixels},indent=2))
    (a.out/"summary.json").write_text(json.dumps(result,indent=2,ensure_ascii=False))
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":main()
