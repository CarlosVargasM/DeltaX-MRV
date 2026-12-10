"""Experimental cultivation calibration; only external samples are read from satellite again.
Reference dates are covariates for diagnostics, not eligibility gates. No production model activation."""
import argparse, json, math, hashlib, re, random
from datetime import date
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collections import Counter,defaultdict
import numpy as np
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
from sentinel_ndvi import discover
from sentinel_indices import process
from cultivation_satellite import extract,INDICES
from parameters import load

def read_sample(args):
    idx,f,data,cfg,dates,root=args
    prop=f["properties"];geom=f["geometry"];folder=root/f"sample-{idx:03d}"
    folder.mkdir(parents=True,exist_ok=True)
    base={"id":idx,"properties":prop,"geometry":geom,"reference_date":prop.get("reference_observation_date"),"source_map_year":None}
    yrs=re.findall(r"20[0-9]{2}",str(prop.get("source","")))
    if yrs:base["source_map_year"]=int(yrs[-1])
    center=shape(geom).centroid; p=Transformer.from_crs(4326,32616,always_xy=True).transform(center.x,center.y)
    size=int(cfg["experiment_spatial_block_m"]);base["block"]=[math.floor(v/size) for v in p]
    try:
        scenes=discover(geom,cfg["experiment_start"],cfg["experiment_end"],limit=100)
        selected=[];used=set()
        for day in dates:
            ranked=sorted(scenes,key=lambda s:(abs((date.fromisoformat(s["properties"]["datetime"][:10])-date.fromisoformat(day)).days),s["properties"].get("eo:cloud_cover") or 0,s["id"]))
            for s in ranked:
                d=s["properties"]["datetime"][:10]
                if d in used:continue
                selected.append(s);used.add(d);break
        if len(selected)!=len(dates):raise ValueError("insufficient distinct dates")
        # Same formulas, native grids, mask and negative rules; no reference lookup during feature calculation.
        rows=[process(s,geom,pixel_dir=folder/"pixel-evidence",reference_context=False) for s in selected]
        report={"aoi":geom,"results":rows}
        (folder/"spectral-territorial-report.json").write_text(json.dumps(report,allow_nan=False))
        res=extract(folder,data,calibration_geometry=geom)
        names=[f"{n}_{suffix}" for n in INDICES for suffix in ("mean","range","delta")]+["NDVI_local_std_mean"]
        good=[p for p in res["pixels"] if all(n in p["features"] for n in names)]
        base.update(dates=res["dates"],reference_date_gap_days=None,map_year_gap=None,feature_names=names,pixel_count=len(good))
        if base["reference_date"]:
            base["reference_date_gap_days"]=[(date.fromisoformat(d)-date.fromisoformat(base["reference_date"][:10])).days for d in res["dates"]]
        elif base["source_map_year"] is not None:
            base["map_year_gap"]=[int(d[:4])-base["source_map_year"] for d in res["dates"]]
        if not good:raise ValueError("no complete six-index spatial/temporal feature vectors")
        base["vectors"]=[[p["features"][n] for n in names] for p in good]
        base["status"]="experimental_features"
    except Exception as e:base.update(status="unavailable",error=str(e)[:400])
    (folder/"features.json").write_text(json.dumps(base,allow_nan=False))
    return base

def fit(train,cfg):
    x=np.array([v for s in train for v in s["vectors"]],float)
    y=np.array([int(s["properties"]["candidate_class"]=="cultivated") for s in train for v in s["vectors"]],float)
    counts=Counter(s["properties"]["candidate_class"] for s in train)
    weights=np.array([1/(2*counts[s["properties"]["candidate_class"]]*len(s["vectors"])) for s in train for v in s["vectors"]],float)
    mu=x.mean(0);sigma=x.std(0);sigma[sigma<1e-10]=1
    z=(x-mu)/sigma;z=np.column_stack([np.ones(len(z)),z]);w=np.zeros(z.shape[1])
    reg=np.r_[0,np.full(z.shape[1]-1,float(cfg["experiment_l2"])/len(train))]
    for _ in range(60):
        p=1/(1+np.exp(-np.clip(z@w,-35,35)))
        grad=z.T@(weights*(p-y))+reg*w
        h=(z.T*(weights*p*(1-p)))@z+np.diag(reg)+np.eye(len(w))*1e-9
        step=np.linalg.solve(h,grad);w-=step
        if np.max(np.abs(step))<1e-8:break
    coef=w[1:]/sigma;intercept=w[0]-coef@mu
    return coef,float(intercept)
def infer(v,w,b,lo,hi):
    score=float(np.dot(v,w)+b);p=1/(1+math.exp(-max(-700,min(700,score))))
    return ("cultivated" if p>=hi else "noncultivated" if p<=lo else "undetermined"),p
def main():
    a=argparse.ArgumentParser();a.add_argument("--samples",type=Path,required=True);a.add_argument("--pilot",type=Path,required=True);a.add_argument("--out",type=Path,required=True);args=a.parse_args()
    data=load();cfg={r["parameter"]:r["value"] for r in data["cultivation_calibration_parameters"]}
    fs=json.loads(args.samples.read_text())["features"];pilot=json.loads(args.pilot.read_text());dates=pilot["dates"]
    args.out.mkdir(parents=True,exist_ok=True);root=args.out/"external";root.mkdir(exist_ok=True)
    # Exact reference polygon duplicates are excluded; pilot geometry is never changed.
    seen=set();unique=[]
    for f in fs:
        key=(f["properties"]["source"],str(f["properties"]["object_id"]))
        if key not in seen:unique.append(f);seen.add(key)
    with ThreadPoolExecutor(max_workers=int(cfg["experiment_workers"])) as pool:
        samples=list(pool.map(read_sample,[(i,f,data,cfg,dates,root) for i,f in enumerate(unique)]))
    valid=[s for s in samples if s["status"]=="experimental_features"]
    summary={"status":"experimental_only","candidate_count":len(unique),"usable_counts":dict(Counter(s["properties"]["candidate_class"] for s in valid)),"failed_count":len(unique)-len(valid),"date_policy":cfg["date_policy"],"pilot_unchanged":True}
    groups=defaultdict(list)
    for s in valid:groups[tuple(s["block"])].append(s)
    keys=sorted(groups);rng=random.Random(int(cfg["selection_seed"]));fraction=float(cfg["experiment_holdout_fraction"])
    split=None
    for _ in range(300):
        rng.shuffle(keys);n=max(1,round(len(keys)*fraction));test_keys=set(keys[:n])
        train=[s for k in keys if k not in test_keys for s in groups[k]];test=[s for k in keys if k in test_keys for s in groups[k]]
        if all(len(set(s["properties"]["candidate_class"] for s in a))==2 for a in (train,test)):
            split=(train,test);break
    if split:
        train,test=split;w,b=fit(train,cfg);lo=float(cfg["experiment_lower"]);hi=float(cfg["experiment_upper"])
        names=train[0]["feature_names"];matrix=Counter();predictions=[]
        for s in test:
            # One vote per reference polygon; use median pixel probability.
            pp=[infer(v,w,b,lo,hi)[1] for v in s["vectors"]];pr=float(np.median(pp))
            label="cultivated" if pr>=hi else "noncultivated" if pr<=lo else "undetermined"
            expected=s["properties"]["candidate_class"];matrix[expected+"->"+label]+=1
            predictions.append({"id":s["id"],"reference_class":expected,"predicted":label,"probability":pr,"dates":s["dates"],"reference_date_gap_days":s["reference_date_gap_days"],"map_year_gap":s["map_year_gap"],"block":s["block"]})
        totals=defaultdict(float);pixels=[]
        for p in pilot["pixels"]:
            f=p["features"]
            if all(k in f for k in names):label,prob=infer([f[k] for k in names],w,b,lo,hi)
            else:label,prob="undetermined",None
            totals[label]+=p["area_m2"];pixels.append({"row":p["row"],"col":p["col"],"class":label,"probability":prob,"area_m2":p["area_m2"]})
        area=pilot["total_m2"]
        summary.update(train_counts=dict(Counter(s["properties"]["candidate_class"] for s in train)),holdout_counts=dict(Counter(s["properties"]["candidate_class"] for s in test)),holdout_confusion=dict(matrix),
            holdout_reference_agreement=sum(matrix[k+"->"+k] for k in ("cultivated","noncultivated"))/len(test),
            pilot_experimental_areas={k:{"ha":totals[k]/10000,"percent":totals[k]/area*100} for k in ("cultivated","noncultivated","undetermined")},
            spatial_holdout_blocks=[list(k) for k in sorted(set(tuple(s["block"]) for s in test))])
        model={"status":"draft","features":names,"coefficients":w.tolist(),"intercept":b,"lower_probability":lo,"upper_probability":hi,"train_ids":[s["id"] for s in train],"holdout_ids":[s["id"] for s in test],"note":"Agreement with historical reference labels, not current ground truth or production approval."}
        (args.out/"draft-model.json").write_text(json.dumps(model,indent=2))
        (args.out/"holdout-predictions.json").write_text(json.dumps(predictions,indent=2))
        (args.out/"pilot-experimental.json").write_text(json.dumps({"status":"experimental_only","pixels":pixels},indent=2))
    else:summary["reason"]="insufficient usable samples in both spatially separated classes"
    (args.out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))
    print(json.dumps(summary,allow_nan=False))
if __name__=="__main__":main()
