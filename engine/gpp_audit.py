"""Audit observed spectral variability and conditional interpolation error; no ESA."""
import argparse,csv,gzip,json,math
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from daily_gpp import read,gpp,PARAMS,MAX_GAP,climate
from hexagon_indices import intersections
import h3
def stats(v):
    if not len(v):return None
    a=np.asarray(v,float)
    return {"n":len(a),"bias":float(a.mean()),"median":float(np.median(a)),"rmse":float(np.sqrt(np.mean(a*a))),"p05":float(np.quantile(a,.05)),"p95":float(np.quantile(a,.95))}
def weighted(v,w):return float(np.average(v,weights=w))
def main():
    p=argparse.ArgumentParser()
    for x in ("observations","parcels","daily","out-dir"):p.add_argument("--"+x,required=True)
    a=p.parse_args();out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    units={}
    for f in json.loads(Path(a.parcels).read_text())["features"]:
        parts,_=intersections(f,10)
        for c,r in parts.items():units[(str(f["id"]),c)]=r["area_ha"]
    obs,raw,paired=read(a.observations,units);area=sum(units.values())
    hist=defaultdict(list);season=defaultdict(list);cv=defaultdict(lambda:defaultdict(list));errors=defaultdict(lambda:defaultdict(list));qa=defaultdict(Counter)
    # All records, including rejected; masks already applied but no class-specific counts.
    for path in Path(a.observations).rglob("observations.jsonl.gz"):
        with gzip.open(path,"rt") as f:
            for line in f:
                o=json.loads(line);m=o["datetime"][:7]
                if o["indicator"] not in ("EVI","NDMI"):continue
                for c,r in o["hexagons"].items():
                    key=(m,o["indicator"]);q=qa[key];q[r["quality"]]+=1;q["aoi_pixels"]+=r.get("aoi_pixels") or 0;q["valid_pixels"]+=r.get("valid_pixels") or 0
    lsmax={k:max(x[2] for x in oo) for k,oo in obs.items()}
    daily=defaultdict(dict);monthly=defaultdict(lambda:defaultdict(float));cells=defaultdict(lambda:defaultdict(lambda:[0.,0.,0.,0.,0.]))
    with gzip.open(a.daily,"rt") as f:
        for r in csv.DictReader(f):
            d=r["date"];m=d[:7];k=(r["parcel_id"],r["h3_id"]);ha=float(r["area_ha"]);e=float(r["evi"]);l=float(r["lswi"]);t=float(r["temperature_c"]);par=float(r["par_mj_m2_day"]);g=float(r["gross_co2_c3_t"])
            if r["source"]=="observed":daily[k][d]=(t,par,ha)
            if not m.startswith("2026"):continue
            x=(t+2.5)*(t-44.6);ts=x/(x-(t-23.4)**2) if -2.5<t<44.6 else 0.
            fp=max(0.,min(1.,1.25*(e-.1)));ws=max(0.,min(1.,(1+l)/(1+lsmax[k])))
            w=monthly[m]
            for key,val in {"area_days":ha,"co2":g,"evi":ha*e,"ndmi":ha*l,"temp":ha*t,"par":ha*par,"fpar":ha*fp,"water":ha*ws,"temperature_scalar":ha*ts,"observed_area_days":ha*(r["source"]=="observed")}.items():w[key]+=val
            z=cells[m][k];z[0]+=ha;z[1]+=g;z[2]+=ha*fp;z[3]+=ha*ws;z[4]+=ha*par
    for k,oo in obs.items():
        mm=defaultdict(list)
        for d,e,l,s in oo:mm[d.isoformat()[:7]].append((e,l))
        for m,v in mm.items():
            e,l=np.mean(v,axis=0);hist[(k,m[5:])].append((m,float(e),float(l)))
        for i in range(1,len(oo)-1):
            b,o,c=oo[i-1:i+2];gap=(c[0]-b[0]).days
            if gap>MAX_GAP:continue
            frac=(o[0]-b[0]).days/gap;e=b[1]+frac*(c[1]-b[1]);l=b[2]+frac*(c[2]-b[2]);de=e-o[1];dl=l-o[2];m=o[0].isoformat()[:7]
            for key in (m,"all"):
                cv[key]["evi"].append(de);cv[key]["ndmi"].append(dl)
            w=daily[k].get(o[0].isoformat())
            if w:
                t,par,ha=w;actual=gpp(o[1],o[2],lsmax[k],t,par,PARAMS["C3"]);pred=gpp(e,l,lsmax[k],t,par,PARAMS["C3"])
                # Residual in tCO2/ha/day; retain spatially shared date and calendar month.
                residual=(pred-actual)*.01*44/12
                for key in (m,"all"):
                    errors[key][o[0].isoformat()].append((residual,ha))
    seasonal_rows=[]
    for (k,month),v in hist.items():
        now=[x for x in v if x[0].startswith("2026")];prev=[x for x in v if not x[0].startswith("2026")]
        if now and prev:
            m,e,l=now[0];pe,pl=np.median([x[1:] for x in prev],axis=0)
            season[m].append((k,units[k],e-float(pe),l-float(pl),len(prev)))
            seasonal_rows.append([m,*k,units[k],e,l,float(pe),float(pl),len(prev)])
    with (out/"same_hex_history.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["month","parcel","hex","area_ha","evi","ndmi","historical_evi_median","historical_ndmi_median","prior_years"]);w.writerows(seasonal_rows)
    report={"raw_records":raw,"paired":paired,"units":len(units),"observed_units":len(obs),"observed_unit_area_ha":sum(units[k] for k in obs),"area_ha":area,"interpolation_all":{k:stats(v) for k,v in cv["all"].items()},"monthly":[]}
    # Date-block residuals preserve spatial correlation; empirical range not total flux CI.
    residual_rows=[]
    for key,dates in errors.items():
        for d,v in dates.items():
            if key=="all":continue
            residual_rows.append([key,d,weighted([x[0] for x in v],[x[1] for x in v]),sum(x[1] for x in v),len(v)])
    with (out/"heldout_date_residuals.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["month","date","error_tco2_ha_day","test_area_ha","units"]);w.writerows(residual_rows)
    for m in sorted(set(monthly)|set(season)):
        v=monthly[m];den=v["area_days"];z=season[m];ha=sum(x[1] for x in z);dres=[weighted([x[0] for x in vs],[x[1] for x in vs]) for vs in errors[m].values()]
        row={"month":m,"co2":v["co2"] if den else None,"area_days":den,"means":{k:v[k]/den for k in ("evi","ndmi","temp","par","fpar","water","temperature_scalar") } if den else None,"matched_units":len(z),"matched_parcels":len({x[0][0] for x in z}),"matched_area_ha":ha,"evi_anomaly":weighted([x[2] for x in z],[x[1] for x in z]) if ha else None,"ndmi_anomaly":weighted([x[3] for x in z],[x[1] for x in z]) if ha else None,"area_share_evi_down":sum(x[1] for x in z if x[2]<0)/ha if ha else None,"interpolation":{k:stats(v) for k,v in cv[m].items()},"date_block_gpp_residual":stats(dres),"qa":{i:dict(qa[(m,i)]) for i in ("EVI","NDMI")}}
        prev=sorted(k for k in monthly if k<m and monthly[k]["area_days"]>0)
        if den and prev:
            pm=prev[-1];common=set(cells[m])&set(cells[pm]);w=[units[k] for k in common];ah=sum(w)
            if ah:
                # same units, area-weighted daily rate; no changing area denominators
                rates=[cells[m][k][1]/cells[m][k][0]-cells[pm][k][1]/cells[pm][k][0] for k in common]
                row["common_previous"]={"month":pm,"area_ha":ah,"units":len(common),"rate_before":weighted([cells[pm][k][1]/cells[pm][k][0] for k in common],w),"rate_after":weighted([cells[m][k][1]/cells[m][k][0] for k in common],w),"area_share_rate_down":sum(units[k] for k,r in zip(common,rates) if r<0)/ah}
        report["monthly"].append(row)
    allres=[weighted([x[0] for x in vs],[x[1] for x in vs]) for vs in errors["all"].values()]
    report["date_block_gpp_residual_all"]=stats(allres);report["limits"]="Held-out EVI/NDMI and conditional GPP interpolation error only, not validation of GPP against independent flux or total uncertainty. Masked pixels not class-labelled in archived observations. No assumed independent hexagons."
    (out/"audit.json").write_text(json.dumps(report,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k!="monthly"}),flush=True)
    for row in report["monthly"]:print(json.dumps(row,allow_nan=False),flush=True)
if __name__=="__main__":main()
