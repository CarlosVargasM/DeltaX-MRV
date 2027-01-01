"""Exploratory single model: individual H3 spectral observations to woody AGB.
Annual ESA labels are weak supervision, not monthly biomass truth.
Annual spatial/temporal holdouts assess annual agreement only.
"""
from coverage_gate import require_research_opt_in
from month_period import months as period
from evi_quality import controlled
import argparse,csv,gzip,json,math
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np,h3
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
CF=.47;CO2=CF*44/12
def features(v):
    # Three native 10m indices required. Optional 20m indices explicitly missing.
    if any(v.get(n) is None for n in NAMES[:3]):return None
    return np.array([v[n] if v.get(n) is not None else np.nan for n in NAMES],float)
def good(r):
    return r.get("mean") if r.get("quality")=="passes_coverage_screen" else None
def read_obs(root,units):
    best={};raw=0
    for p in sorted(Path(root).rglob("observations.jsonl.gz")):
        with gzip.open(p,"rt") as f:
            for l in f:
                o=json.loads(l);raw+=1;pid=o["parcel_id"];n=o["indicator"];day=o["datetime"][:10]
                for c,r in o["hexagons"].items():
                    if (pid,c) not in units:continue
                    r=controlled(n,r);v=good(r);source="hex"
                    if v is None:v=good(controlled(n,o["parcel"]));source="parcel_proxy"
                    if v is None:continue
                    key=(pid,c,day,n);rank=(source=="hex",r.get("valid_pixels",0),o["scene"])
                    if key not in best or rank>best[key][0]:best[key]=(rank,v,source,o["datetime"],o["scene"])
    days=defaultdict(dict)
    for (p,c,d,n),(_,v,s,dt,scene) in best.items():days[p,c,d][n]=(v,s,dt,scene)
    obs=[]
    for (p,c,d),v in sorted(days.items()):
        x=features({n:a[0] for n,a in v.items()})
        if x is not None:obs.append({"key":(p,c),"date":d,"x":x,"proxy":any(a[1]=="parcel_proxy" for a in v.values()),"source":v})
    return obs,raw
def design(x,med):
    x=np.asarray(x);missing=~np.isfinite(x)
    z=np.where(missing,med,x)
    return np.concatenate([z,z*z,missing[...,3:].astype(float)],axis=-1)
def fit(rows,obs_by_year):
    allx=np.concatenate([obs_by_year[k] for k,_,_,_ in rows]);med=np.nanmedian(allx,axis=0);med=np.nan_to_num(med,nan=0.)
    X=np.array([design(obs_by_year[k],med).mean(axis=0) for k,_,_,_ in rows]);y=np.array([v for _,v,_,_ in rows]);w=np.array([a for _,_,a,_ in rows]);w=w/w.sum()
    mu=np.sum(X*w[:,None],axis=0);scale=np.sqrt(np.sum((X-mu)**2*w[:,None],axis=0));scale=np.where(scale<1e-6,1.,scale)
    X=(X-mu)/scale;X=np.column_stack([np.ones(len(X)),X]);reg=np.eye(X.shape[1])*.1;reg[0,0]=0
    beta=np.linalg.solve(X.T@(w[:,None]*X)+reg,X.T@(w*y))
    return med,mu,scale,beta,float(np.sum(w*y))
def predict(model,x):
    med,mu,scale,beta,_=model
    z=(design(x,med)-mu)/scale
    return np.maximum(0,beta[0]+z@beta[1:])
def metrics(rows,pred,base):
    y=np.array([x[1] for x in rows]);w=np.array([x[2] for x in rows]);e=np.asarray(pred)-y;be=np.asarray(base)-y
    return {"n":len(rows),"area_weighted_mae_mg_ha":float(np.average(abs(e),weights=w)),"area_weighted_rmse_mg_ha":float(np.sqrt(np.average(e*e,weights=w))),"baseline_rmse_mg_ha":float(np.sqrt(np.average(be*be,weights=w))),"bias_mg_ha":float(np.average(e,weights=w)),"r2_weighted":float(1-np.sum(w*e*e)/np.sum(w*(y-np.average(y,weights=w))**2)) if np.var(y)>0 else None}
def main():
    p=argparse.ArgumentParser();p.add_argument("--observations",required=True);p.add_argument("--labels",required=True);p.add_argument("--out-dir",required=True);p.add_argument("--experimental",action="store_true",help="Explicitly allow unverified research output only");a=p.parse_args();require_research_opt_in(a.experimental)
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    labels=json.loads(Path(a.labels).read_text())["results"];units={(r["parcel_id"],r["h3_id"]):r for r in labels};area=sum(r["area_ha"] for r in labels)
    obs,raw=read_obs(a.observations,units);by=defaultdict(list)
    for o in obs:by[o["key"]+(o["date"][:4],)].append(o["x"])
    by={k:np.array(v) for k,v in by.items()}
    train=[]
    for k,r in units.items():
        for y in ("2023","2024"):
            q=k+(y,);b=r["stock"][y]
            if q in by and len(by[q])>=12 and b["biomass_t"] is not None and b["covered_ha"]>=.99*r["area_ha"]:
                train.append((q,b["biomass_t"]/b["covered_ha"],r["area_ha"],h3.cell_to_parent(k[1],6)))
    if len(train)<20:raise ValueError("Insufficient annual labels")
    validation={}
    for y in ("2023","2024"):
        tr=[r for r in train if r[0][-1]!=y];te=[r for r in train if r[0][-1]==y];m=fit(tr,by)
        validation["year_holdout_"+y]=metrics(te,[predict(m,by[r[0]]).mean() for r in te],[m[-1]]*len(te))
    groups=sorted({r[3] for r in train});pred=[];base=[];test=[]
    for g in groups:
        tr=[r for r in train if r[3]!=g];te=[r for r in train if r[3]==g]
        if not tr:continue
        m=fit(tr,by);test.extend(te);pred.extend(predict(m,by[r[0]]).mean() for r in te);base.extend([m[-1]]*len(te))
    validation["spatial_block_holdout"]=metrics(test,pred,base) if test else None
    model=fit(train,by)
    monthly=defaultdict(list);daily=defaultdict(dict)
    with gzip.open(out/"co2-observations.jsonl.gz","wt") as f:
        for o in obs:
            k=o["key"];area0=units[k]["area_ha"];agb=float(predict(model,o["x"]));co2=agb*area0*CO2
            r={"status":"experimental_unverified","parcel_id":k[0],"h3_id":k[1],"date":o["date"],"area_ha":area0,"agb_mg_ha":agb,"co2_stock_t":co2,"parcel_proxy":o["proxy"],"sources":o["source"]}
            f.write(json.dumps(r,allow_nan=False)+"\n");monthly[k+(o["date"][:7],)].append(r);daily[o["date"]][k]=r
    seen=sorted({k[2] for k in monthly});months=period(seen[0],seen[-1])
    rows=[];parcels=[];hexes=[];previous={};previous_month=None;yearly=defaultdict(list)
    for month in months:
        current={};parcel_groups=defaultdict(list)
        for k,r in units.items():
            oo=monthly.get(k+(month,),[])
            if not oo:continue
            last=max(oo,key=lambda x:x["date"]);current[k]=last
            h={"month":month,"parcel_id":k[0],"h3_id":k[1],"area_ha":r["area_ha"],"observation_days":len(oo),"proxy_days":sum(x["parcel_proxy"] for x in oo),"mean_stock_tco2":float(np.mean([x["co2_stock_t"] for x in oo])),"last_stock_tco2":last["co2_stock_t"],"last_date":last["date"]}
            hexes.append(h);parcel_groups[k[0]].append(h)
        for pid,hs in parcel_groups.items():parcels.append({"month":month,"parcel_id":pid,"covered_ha":sum(h["area_ha"] for h in hs),"mean_stock_tco2":sum(h["mean_stock_tco2"] for h in hs),"last_stock_tco2":sum(h["last_stock_tco2"] for h in hs),"hex_units":len(hs)})
        common=set(current)&set(previous);delta=[current[k]["co2_stock_t"]-previous[k]["co2_stock_t"] for k in common]
        rr={"month":month,"covered_ha":sum(units[k]["area_ha"] for k in current),"coverage_fraction":sum(units[k]["area_ha"] for k in current)/area,"units":len(current),"parcel_count":len(parcel_groups),"observation_days":sum(len(monthly[k+(month,)]) for k in current),"proxy_days":sum(sum(x["parcel_proxy"] for x in monthly[k+(month,)]) for k in current),"mean_stock_tco2":sum(float(np.mean([x["co2_stock_t"] for x in monthly[k+(month,)]])) for k in current) if current else None,"last_stock_tco2":sum(x["co2_stock_t"] for x in current.values()) if current else None,"last_observation_min":min((r["date"] for r in current.values()),default=None),"last_observation_max":max((r["date"] for r in current.values()),default=None),"common_ha":sum(units[k]["area_ha"] for k in common),"change_tco2":sum(delta) if common else None,"increase_tco2":sum(max(0,x) for x in delta) if common else None,"decrease_tco2":sum(min(0,x) for x in delta) if common else None,"previous_month":previous_month,"validated_monthly_uncertainty":None}
        rows.append(rr);yearly[month[:4]].append(rr);previous=current;previous_month=month
    report={"status":"experimental_annual_label_model","raw_indicator_records":raw,"daily_hex_observations":len(obs),"training_annual_labels":len(train),"spatial_blocks":len(groups),"area_ha":area,"validation":validation,"monthly":rows,"assumptions":["Annual ESA AGB label approximated by mean of individual predicted daily stocks; ESA annual label is not a dated ground truth.","Ridge regression, nonnegative daily predictions; annual-label calibration cannot establish monthly carbon accuracy.","Parcel proxies used for missing or low-quality H3 indices and flagged; optional 20m indices imputed from training median with missingness flags.","Monthly last stock uses last available date per unit, not synchronized month-end; changes use common units only.","No valid monthly 90% confidence interval or standards-adjusted amount can be derived from annual label agreement alone.","Woody aboveground biomass stock only, no net atmospheric removal or credits."]}
    (out/"summary.json").write_text(json.dumps(report,allow_nan=False))
    for name,data in (("monthly",rows),("parcels",parcels),("hexagons",hexes)):
        with (out/(name+".csv")).open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    print(json.dumps({k:v for k,v in report.items() if k!="monthly"},allow_nan=False),flush=True)
    for r in rows:
        if r["month"].startswith("2026"):print(json.dumps(r,allow_nan=False),flush=True)
if __name__=="__main__":main()
