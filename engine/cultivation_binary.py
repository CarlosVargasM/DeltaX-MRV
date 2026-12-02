"""Corrected step 2: archived pixels only, exact support, no uncertainty gate."""
import argparse,hashlib,json,math,random
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from affine import Affine
from pyproj import Transformer
from shapely.geometry import shape,Polygon
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
from parameters import load
from cultivation_experiment import fit
from cultivation_satellite import INDICES

def cell(t,x,y):
    return Polygon([t*(x,y),t*(x+1,y),t*(x+1,y+1),t*(x,y+1)])
def project(g,src,dst):
    return g if src==dst else transform(Transformer.from_crs(src,dst,always_xy=True).transform,g)
def extract_archived(folder):
    report=json.loads((folder/"spectral-territorial-report.json").read_text())
    g0=shape(report["aoi"]); layers={};target=None; dates=[];skipped=[]
    for s in sorted(report["results"],key=lambda q:q["datetime"]):
        day=s["datetime"][:10]
        if day in dates:raise ValueError("Duplicate scene date")
        dates.append(day); ls={}
        for name in INDICES:
            item=s.get("indicators",{}).get(name,{}).get("pixel_audit")
            if not item or not item.get("file"):continue
            path=folder/"pixel-evidence"/item["file"]
            if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest()!=item["sha256"]:raise ValueError("Archive hash mismatch")
            with np.load(path,allow_pickle=False) as z:
                md=json.loads(z["metadata"].item());a=z["operational"].astype(float);inside=z["inside"].astype(bool)
                if md["scene"]!=s["scene"] or md["indicator"]!=name or a.shape!=tuple(md["grid_shape"]):raise ValueError("Archive metadata mismatch")
                if np.any(np.isfinite(a)&((a<0)|~inside)):raise ValueError("Operational exclusion violation")
                if item["status"]!="passed":
                    if np.isfinite(a).any() or any(item.get(k,0) for k in ("mask_mismatches","calculation_mismatches","mathematical_range_violations")):raise ValueError("Actual audit failure")
                    continue
                tr=Affine(*md["affine"]);crs=md["crs"]
                if name=="NDRE" and target is None:target=(tr,crs)
                ls[name]=(a,tr,crs)
        if len(ls)==len(INDICES):layers[day]=ls
        else:skipped.append(day)
    if not target:return {"pixels":[],"area_m2":None,"dates":dates,"skipped_dates":skipped,"status":"no_joint_measurement"}
    tr,crs=target;g=project(g0,"EPSG:4326",crs);inv=~tr
    l,b,r,t=g.bounds;x0,y0=inv*(l,t);x1,y1=inv*(r,b)
    trees={}
    for d,ls in layers.items():
        trees[d]={}
        for name,(a,src,scrs) in ls.items():
            polys=[];vals=[]
            for y,x in np.argwhere(np.isfinite(a)):
                q=project(cell(src,int(x),int(y)),scrs,crs).intersection(g)
                if q.area>0:polys.append(q);vals.append(float(a[y,x]))
            trees[d][name]=(polys,vals,STRtree(polys))
    rows=[]
    for y in range(math.floor(y0),math.ceil(y1)):
        for x in range(math.floor(x0),math.ceil(x1)):
            q=cell(tr,x,y).intersection(g)
            if q.area<=0:continue
            supports=[];vectors=[];weights=[];valid_days=[]
            for d,ls in trees.items():
                pieces={}
                for name,(polys,vals,tree) in ls.items():
                    pieces[name]=[(polys[i].intersection(q),vals[i]) for i in tree.query(q,predicate="intersects")]
                common=q
                for name in INDICES:
                    common=common.intersection(unary_union([z for z,v in pieces[name]]))
                    if common.area<=0:break
                if common.area<=0:continue
                vector=[]
                for name in INDICES:
                    ws=[(z.intersection(common).area,v) for z,v in pieces[name]]
                    vector.append(sum(w*v for w,v in ws)/sum(w for w,v in ws))
                supports.append(common);vectors.append(vector);weights.append(common.area);valid_days.append(d)
            observed=min(q.area,unary_union(supports).area) if supports else 0.
            vec=np.average(vectors,axis=0,weights=weights).tolist() if observed>0 else None
            rows.append({"row":y,"col":x,"area_m2":q.area,"observed_m2":observed,"missing_m2":q.area-observed,"vector":vec,"dates":valid_days})
    if not math.isclose(sum(x["area_m2"] for x in rows),g.area,rel_tol=1e-8,abs_tol=1e-5):raise ValueError("AOI closure failure")
    return {"pixels":rows,"area_m2":g.area,"dates":dates,"skipped_dates":skipped,"crs":crs,"status":"extracted"}
def external(folder):
    old=json.loads((folder/"features.json").read_text())
    s={k:old.get(k) for k in ("id","properties","block","reference_date","geometry")}
    try:
        e=extract_archived(folder)
        s["pixels"]=e["pixels"];s["vectors"]=[p["vector"] for p in e["pixels"] if p["vector"] is not None]
        s["dates"]=e["dates"];s["skipped_dates"]=e["skipped_dates"]
        s["status"]="usable" if s["vectors"] else "no_data"
    except Exception as e:s.update(status="processing_error",error=str(e),vectors=[],pixels=[])
    return s
def classify(pixels,w,b,cut,window,protect,filtered=False):
    rows=[]
    for p in pixels:
        v=p["vector"];prob=None if v is None else float(1/(1+np.exp(-np.clip(np.dot(v,w)+b,-35,35))))
        label="no_data" if prob is None else "cultivated" if prob>=cut else "noncultivated"
        rows.append({**p,"probability":prob,"confidence_margin":None if prob is None else 100*abs(2*prob-1),"class":label})
    if filtered:
        original={(p["row"],p["col"]):p["class"] for p in rows};rad=window//2
        for p in rows:
            if p["class"]=="no_data" or (p["class"]=="cultivated" and p["confidence_margin"]>=protect):continue
            c=Counter(original.get((y,x)) for y in range(p["row"]-rad,p["row"]+rad+1) for x in range(p["col"]-rad,p["col"]+rad+1))
            if c["cultivated"]!=c["noncultivated"]:p["class"]="cultivated" if c["cultivated"]>c["noncultivated"] else "noncultivated"
    return rows
def evaluate(ss,w,b,cut,window,protect,filtered):
    m=Counter();details=[]
    for s in ss:
        rows=classify(s["pixels"],w,b,cut,window,protect,filtered);a=defaultdict(float)
        for p in rows:a[p["class"]]+=p["observed_m2"]
        pred="cultivated" if a["cultivated"]>=a["noncultivated"] else "noncultivated"
        ref=s["properties"]["candidate_class"];m[ref+"->"+pred]+=1
        details.append({"id":s["id"],"expected":ref,"predicted":pred,"block":s["block"]})
    n=len(ss);correct=sum(m[c+"->"+c] for c in ("cultivated","noncultivated"))
    metrics={}
    for c in ("cultivated","noncultivated"):
        tp=m[c+"->"+c];actual=sum(v for k,v in m.items() if k.startswith(c+"->"));predicted=sum(v for k,v in m.items() if k.endswith("->"+c))
        metrics[c]={"reference_recall":tp/actual if actual else None,"precision":tp/predicted if predicted else None,"reference_n":actual}
    # Wilson interval describes sample agreement only, not design-based population accuracy.
    if n:
        ph=correct/n;z=1.959963984540054;den=1+z*z/n;center=(ph+z*z/(2*n))/den;half=z*math.sqrt(ph*(1-ph)/n+z*z/(4*n*n))/den;interval=[max(0,center-half),min(1,center+half)]
    else:interval=None
    return {"n":n,"agreement":correct/n if n else None,"matrix":dict(m),"per_class":metrics,"sample_wilson_95":interval,"predictions":details}
def split_groups(samples,ratio,seed):
    groups=defaultdict(list)
    for s in samples:groups[tuple(s["block"])].append(s)
    keys=sorted(groups);rng=random.Random(seed);best=None
    for _ in range(3000):
        rng.shuffle(keys);n=len(keys);nval=max(1,round(n*ratio[1]));ntest=max(1,round(n*ratio[2]));parts=[keys[nval+ntest:],keys[:nval],keys[nval:nval+ntest]]
        sets=[[s for k in p for s in groups[k]] for p in parts]
        if not all(len({s["properties"]["candidate_class"] for s in part})==2 for part in sets):continue
        score=sum(abs(len(p)/len(samples)-r) for p,r in zip(sets,ratio))
        if best is None or score<best[0]:best=(score,sets)
    return None if best is None else best[1]
def main():
    a=argparse.ArgumentParser()
    for k in ("pilot","baseline","worldcereal","out"):a.add_argument("--"+k,type=Path,required=True)
    args=a.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True);data=load()
    p={r["parameter"]:r["value"] for r in data["cultivation_binary_parameters"]};cfg={r["parameter"]:r["value"] for r in data["cultivation_calibration_parameters"]}
    cut=float(p["decision_probability"]);window=int(p["majority_window"]);protect=float(p["protect_margin"])
    folders=sorted((args.baseline/"external").glob("sample-*"))+sorted((args.worldcereal/"external").glob("sample-*"))
    with ThreadPoolExecutor(max_workers=6) as pool:ss=list(pool.map(external,folders))
    (out/"external-features.json").write_text(json.dumps(ss,allow_nan=False))
    good=[s for s in ss if s["status"]=="usable"];pilot=extract_archived(args.pilot)
    (out/"pilot-features.json").write_text(json.dumps(pilot,allow_nan=False))
    summary={"status":"experimental_only","pilot_unchanged":True,"no_step1_recalculation":True,"candidate_count":len(ss),"usable_counts":dict(Counter(s["properties"]["candidate_class"] for s in good)),"source_status":dict(Counter(("worldcereal" if s["id"]>=1000 else "marn")+":"+s["status"] for s in ss)),"errors":[{"id":s["id"],"error":s.get("error")} for s in ss if s["status"]=="processing_error"],"pilot_observed_m2":sum(x["observed_m2"] for x in pilot["pixels"]),"pilot_area_m2":pilot["area_m2"]}
    parts=split_groups(good,json.loads(p["split"]),int(cfg["selection_seed"]))
    if parts is None:summary["reason"]="Insufficient independent blocks for both classes in train, validation and test"
    else:
        train,val,test=parts;w,b=fit(train,cfg)
        raw=evaluate(val,w,b,cut,window,protect,False);smooth=evaluate(val,w,b,cut,window,protect,True)
        # Only select a filter based on validation, never test.
        use_filter=smooth["agreement"]>raw["agreement"]
        test_report=evaluate(test,w,b,cut,window,protect,use_filter)
        rows=classify(pilot["pixels"],w,b,cut,window,protect,use_filter)
        totals=defaultdict(float)
        for r in rows:totals[r["class"]]+=r["observed_m2"];totals["no_data"]+=r["missing_m2"]
        assert math.isclose(sum(totals.values()),pilot["area_m2"],rel_tol=1e-8,abs_tol=1e-5)
        summary.update(split_counts=[len(x) for x in parts],split_class_counts=[dict(Counter(s["properties"]["candidate_class"] for s in x)) for x in parts],validation_raw=raw,validation_filtered=smooth,filter_applied=use_filter,test=test_report,areas={k:{"ha":totals[k]/10000,"percent":100*totals[k]/pilot["area_m2"]} for k in ("cultivated","noncultivated","no_data")})
        (out/"pilot-classification.json").write_text(json.dumps({"status":"experimental_only","pixels":rows,"areas":summary["areas"]},allow_nan=False))
        (out/"model.json").write_text(json.dumps({"status":"draft","features":list(INDICES),"weights":w.tolist(),"intercept":b,"decision_probability":cut,"filter":use_filter,"split_ids":[[s["id"] for s in x] for x in parts],"note":"Historical reference agreement, not independently surveyed current truth."}))
    (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False));print(json.dumps(summary,allow_nan=False))
if __name__=="__main__":main()
