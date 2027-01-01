"""Observation-driven VPM-inspired GPP. No ESA/biomass labels or regression.
Gross photosynthetic uptake (not net sequestration). C3 and C4 parameter scenarios.
"""
from coverage_gate import require_research_opt_in
import argparse,json,gzip,csv,math,calendar
from pathlib import Path
from collections import defaultdict
from datetime import date,timedelta
import requests,numpy as np,h3
from hexagon_indices import intersections
from evi_quality import controlled
START=date(2021,11,1);END=date(2026,10,31)
DATES=[START+timedelta(days=i) for i in range((END-START).days+1)]
MONTHS=sorted({d.isoformat()[:7] for d in DATES})
# Zhang et al 2017, doi:10.1038/sdata.2017.165; temperature parameters
# Remote Sens. 2023, 15, 2086, Appendix B.1. PAR photons approx 4.57 mol/MJ.
PARAMS={"C3":(.42,-2.5,23.4,44.6),"C4":(.63,7.5,31.3,43.7)}
MAX_GAP=30
def gpp(evi,lswi,lsmax,temp,par_mj,params):
    eff,tmin,topt,tmax=params
    fpar=max(0.,min(1.,1.25*(evi-.1)))
    x=(temp-tmin)*(temp-tmax)
    ts=x/(x-(temp-topt)**2) if tmin<temp<tmax else 0.
    ws=max(0.,min(1.,(1+lswi)/(1+lsmax))) if lsmax>-1 else 0.
    return eff*ts*ws*fpar*par_mj*4.57 # gC/m2/day
def climate(lat,lon):
    u="https://power.larc.nasa.gov/api/temporal/daily/point"
    r=requests.get(u,params={"parameters":"T2M,ALLSKY_SFC_PAR_TOT","community":"AG","latitude":lat,"longitude":lon,"start":"20211101","end":"20261031","format":"JSON","time-standard":"LST"},timeout=180)
    r.raise_for_status();j=r.json();p=j["properties"]["parameter"];units=j["parameters"]
    pu=units["ALLSKY_SFC_PAR_TOT"]["units"].lower().replace(" ","")
    if "mj" in pu:factor=1
    elif "kw" in pu and "hr" in pu:factor=3.6
    elif "w" in pu and "day" not in pu:factor=.0864
    else:raise ValueError("Unexpected PAR unit "+pu)
    return {date(int(k[:4]),int(k[4:6]),int(k[6:])):(float(v),float(p["ALLSKY_SFC_PAR_TOT"][k])*factor) for k,v in p["T2M"].items() if v>-80 and p["ALLSKY_SFC_PAR_TOT"].get(k,-999)>=0}, {"url":r.url,"units":units}
def read(root,units):
    # Keep paired EVI/NDMI from same scene and same hex, no parcel substitutions.
    pairs={};raw=0;valid=0
    for path in sorted(Path(root).rglob("observations.jsonl.gz")):
        with gzip.open(path,"rt") as f:
            for line in f:
                o=json.loads(line);raw+=1;n=o["indicator"]
                if n not in ("EVI","NDMI"):continue
                for c,r in o["hexagons"].items():
                    r=controlled(n,r)
                    k=(o["parcel_id"],c)
                    if k not in units or r["quality"]!="passes_coverage_screen" or r["mean"] is None:continue
                    key=(k,o["datetime"][:10],o["scene"])
                    pairs.setdefault(key,{})[n]=(r["mean"],r["valid_fraction"],r["valid_pixels"])
    best={}
    for (k,d,s),v in pairs.items():
        if len(v)!=2:continue
        rank=(min(v["EVI"][1],v["NDMI"][1]),v["EVI"][2]+v["NDMI"][2],s)
        key=(k,date.fromisoformat(d))
        if key not in best or rank>best[key][0]:best[key]=(rank,v["EVI"][0],v["NDMI"][0],s)
    grouped=defaultdict(list)
    for (k,d),(_,e,l,s) in sorted(best.items()):grouped[k].append((d,e,l,s))
    return grouped,raw,len(best)
def main():
    p=argparse.ArgumentParser();p.add_argument("--observations",required=True);p.add_argument("--parcels",required=True);p.add_argument("--out-dir",required=True);p.add_argument("--experimental",action="store_true",help="Explicitly allow unverified research output only");a=p.parse_args();require_research_opt_in(a.experimental)
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    units={};fs=json.loads(Path(a.parcels).read_text())["features"]
    for f in fs:
        parts,_=intersections(f,10)
        for c,r in parts.items():units[(str(f["id"]),c)]=r["area_ha"]
    area=sum(units.values());obs,raw,paired=read(a.observations,units)
    weather={};sources=[];groups={}
    for k in units:
        lat,lon=h3.cell_to_latlng(k[1]);grid=(round(lat/.5)*.5,round(lon/.625)*.625);groups[k]=grid
    for grid in sorted(set(groups.values())):
        weather[grid],src=climate(*grid);sources.append(src);print("Climate",grid,len(weather[grid]),flush=True)
    totals={m:defaultdict(float) for m in MONTHS};parcels=defaultdict(lambda:defaultdict(float));hexes=defaultdict(lambda:defaultdict(float))
    with gzip.open(out/"daily-gpp.csv.gz","wt",newline="") as f:
        fields=["parcel_id","h3_id","date","area_ha","source","scene_before","scene_after","evi","lswi","temperature_c","par_mj_m2_day","gross_co2_c3_t","gross_co2_c4_t"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for k,oo in obs.items():
            if not oo:continue
            # Reference moisture maximum from historical accepted observations, not annual biomass.
            lsmax=max(o[2] for o in oo);i=0;ha=units[k]
            for d in DATES:
                while i+1<len(oo) and oo[i+1][0]<=d:i+=1
                before=oo[i]
                if before[0]==d:e,l=before[1:3];source="observed";after=before
                elif before[0]<d and i+1<len(oo):
                    after=oo[i+1];gap=(after[0]-before[0]).days
                    if gap>MAX_GAP:continue
                    t=(d-before[0]).days/gap;e=before[1]+t*(after[1]-before[1]);l=before[2]+t*(after[2]-before[2]);source="interpolated"
                else:continue
                cl=weather[groups[k]].get(d)
                if cl is None:continue
                temp,par=cl
                vals={n:gpp(e,l,lsmax,temp,par,v)*ha*.01*44/12 for n,v in PARAMS.items()}
                m=d.isoformat()[:7]
                w.writerow({"parcel_id":k[0],"h3_id":k[1],"date":d.isoformat(),"area_ha":ha,"source":source,"scene_before":before[3],"scene_after":after[3],"evi":e,"lswi":l,"temperature_c":temp,"par_mj_m2_day":par,"gross_co2_c3_t":vals["C3"],"gross_co2_c4_t":vals["C4"]})
                for row in (totals[m],parcels[(m,k[0])],hexes[(m,*k)]):
                    row["gross_co2_c3_t"]+=vals["C3"];row["gross_co2_c4_t"]+=vals["C4"];row["covered_ha_days"]+=ha;row["observed_ha_days"]+=ha if source=="observed" else 0;row["observed_unit_days"]+=int(source=="observed");row["interpolated_unit_days"]+=int(source=="interpolated")
    rows=[]
    for m,v in totals.items():
        y,mo=map(int,m.split("-"));expected=area*calendar.monthrange(y,mo)[1]
        rows.append({"month":m,"gross_co2_c3_t":v.get("gross_co2_c3_t"),"gross_co2_c4_t":v.get("gross_co2_c4_t"),"coverage_area_days":v.get("covered_ha_days",0)/expected,**v})
    report={"method":"VPM v2-style adaptation (Zhang 2017), using Sentinel-2 EVI and NDMI as LSWI; NASA POWER daily PAR and mean temperature","references":["https://doi.org/10.1038/sdata.2017.165","https://doi.org/10.3390/rs15082086"],"raw_indicator_records":raw,"paired_native_hex_observation_days":paired,"hex_units_with_observations":len(obs),"total_hex_units":len(units),"area_ha":area,"parameters":PARAMS,"max_interpolation_gap_days":MAX_GAP,"climate_sources":sources,"monthly":rows,"warning":"Gross uptake only; C3/C4 alternatives are parameter sensitivity, not confidence interval. Not net removals. No ESA input. No parcel proxies. Missing area-days not extrapolated. Mean air temperature and historical LSWI maximum are adaptations; no independently validated local flux uncertainty."}
    (out/"summary.json").write_text(json.dumps(report,allow_nan=False))
    for name,data,keys in [("monthly",{(r["month"],):r for r in rows},["month"]),("parcels",parcels,["month","parcel_id"]),("hexagons",hexes,["month","parcel_id","h3_id"])]:
        with (out/(name+".csv")).open("w",newline="") as f:
            fields=keys+["gross_co2_c3_t","gross_co2_c4_t","covered_ha_days","observed_ha_days","observed_unit_days","interpolated_unit_days"]
            w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore");w.writeheader()
            for k,v in sorted(data.items()):w.writerow({**dict(zip(keys,k)),**v})
    print(json.dumps({k:v for k,v in report.items() if k not in ("monthly","climate_sources")},allow_nan=False),flush=True)
    for r in rows:
        if r["month"].startswith("2026"):print(json.dumps(r,allow_nan=False),flush=True)
    r=[x for x in rows if x["month"].startswith("2026")]
    print(json.dumps({"total_2026_c3":sum(x.get("gross_co2_c3_t") or 0 for x in r),"total_2026_c4":sum(x.get("gross_co2_c4_t") or 0 for x in r),"area_day_coverage":sum(x.get("covered_ha_days",0) for x in r)/(area*304)},allow_nan=False))
if __name__=="__main__":main()
