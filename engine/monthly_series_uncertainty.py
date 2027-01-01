"""Conditional date-block resampling of the user's positive-NDVI accumulation rule.
Does not validate NDVI-to-biomass or estimate net removals. No ESA, no VPM.
"""
import argparse,gzip,json,csv
from pathlib import Path
from collections import defaultdict
import numpy as np
from shapely.geometry import shape
from hexagon_indices import area
from monthly_h3 import obs_rank
from evi_quality import controlled
START="2025-09";END="2026-10"
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
N=5000
def rule(v):
    b0=v[...,:1]
    growth=100*np.maximum(np.diff(v,axis=-1),0)/b0
    return np.concatenate([np.full_like(b0,100),100+np.cumsum(growth,axis=-1)],axis=-1)
def main():
    p=argparse.ArgumentParser()
    for k in ("observations","parcels","out-dir"):p.add_argument("--"+k,required=True)
    a=p.parse_args();out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    areas={str(f["id"]):area(shape(f["geometry"])) for f in json.loads(Path(a.parcels).read_text())["features"]}
    best={};raw=0
    for path in Path(a.observations).rglob("observations.jsonl.gz"):
        with gzip.open(path,"rt") as f:
            for line in f:
                o=json.loads(line);d=o["datetime"][:10];m=d[:7]
                if not START<=m<=END:continue
                raw+=1;k=(m,o["indicator"],str(o["parcel_id"]),d)
                if k not in best or obs_rank(o,True)>obs_rank(best[k],True):best[k]=o
    groups=defaultdict(dict)
    for (m,n,p,d),o in best.items():
        r=controlled(n,o["parcel"])
        if r["quality"]=="passes_coverage_screen":groups[m,n][p,d]=r["mean"]
    months=sorted({m for m,n in groups});rng=np.random.default_rng(20261130);draws=[];rows=[]
    for m in months:
        v=groups[m,"NDVI"];dates=sorted({d for p,d in v});ps=sorted({p for p,d in v});pi={p:i for i,p in enumerate(ps)};di={d:i for i,d in enumerate(dates)}
        mat=np.full((len(ps),len(dates)),np.nan)
        for (p,d),x in v.items():mat[pi[p],di[d]]=x
        w=np.array([areas[p] for p in ps]);mask=np.isfinite(mat);val=np.nan_to_num(mat);mu=np.average(np.nanmean(mat,axis=1),weights=w)
        # Bayesian bootstrap on acquisition dates, same date weight for all parcels.
        dw=rng.exponential(1,(N,len(dates)));sim=(dw@val.T)/(dw@mask.astype(float).T);samples=np.average(sim,axis=1,weights=w);draws.append(samples)
        row={"month":m,"dates":len(dates),"parcel_days":len(v),"parcels":len(ps),"one_date_parcels":int((mask.sum(axis=1)==1).sum()),"area_ha":float(w.sum()),"ndvi":float(mu),"ndvi_resample_sd":float(samples.std(ddof=1))}
        for n in NAMES[1:]:
            g=defaultdict(list)
            for (p,d),x in groups[m,n].items():g[p].append(x)
            row[n.lower()]=float(np.average([np.mean(v) for v in g.values()],weights=[areas[p] for p in g]))
        rows.append(row)
    base=np.array([r["ndvi"] for r in rows]);b=rule(base);bs=rule(np.array(draws).T);c=b*.47*44/12;cs=bs*.47*44/12
    delta=np.diff(c,prepend=c[0]);ds=np.diff(cs,axis=1,prepend=cs[:,:1])
    for i,r in enumerate(rows):
        q=np.quantile(ds[:,i],[.05,.95]);u=np.quantile(cs[:,i],[.05,.95])
        r.update(biomass_t=float(b[i]),carbon_t=float(b[i]*.47),co2_stock_t=float(c[i]),increment_t=float(delta[i]),increment_resample_sd_t=float(ds[:,i].std(ddof=1)),increment_p05=float(q[0]),increment_p95=float(q[1]),stock_p05=float(u[0]),stock_p95=float(u[1]))
        print(json.dumps(r,allow_nan=False),flush=True)
    net=cs[:,-1]-cs[:,0];q=np.quantile(net,[.05,.95])
    summary={"records":raw,"months":rows,"accumulated_increment_t":float(c[-1]-c[0]),"accumulated_resample_sd_t":float(net.std(ddof=1)),"accumulated_p05":float(q[0]),"accumulated_p95":float(q[1]),"draws":N,"method":"Bayesian bootstrap with common date weights within month, fixed parcel area and accepted observations; independent weights across months; conditional sensitivity to temporal sampling. Not a total measurement/model confidence interval. Positive NDVI changes can double count recovery; baseline and conversion constants fixed."}
    (out/"summary.json").write_text(json.dumps(summary,allow_nan=False))
    with (out/"monthly.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps({k:v for k,v in summary.items() if k!="months"},allow_nan=False),flush=True)
if __name__=="__main__":main()
