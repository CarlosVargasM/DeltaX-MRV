"""C3 gross uptake and climate diagnosis; original observations preserved, no ESA."""
import argparse,csv,gzip,json,calendar
from pathlib import Path
from datetime import date,timedelta
from collections import defaultdict
import requests,numpy as np,h3
from hexagon_indices import intersections
from daily_gpp import read,gpp,PARAMS,MAX_GAP
START=date(2025,9,1);END=date(2026,10,31)
DATES=[START+timedelta(days=i) for i in range((END-START).days+1)]
MONTHS=sorted({d.isoformat()[:7] for d in DATES})
VARS=["temperature_2m_mean","temperature_2m_max","precipitation_sum","shortwave_radiation_sum","relative_humidity_2m_mean","vapour_pressure_deficit_max"]
def fetch(lat,lon):
    p={"latitude":lat,"longitude":lon,"start_date":"2023-01-01","end_date":END.isoformat(),"daily":",".join(VARS),"timezone":"America/El_Salvador","models":"era5"}
    r=requests.get("https://archive-api.open-meteo.com/v1/archive",params=p,timeout=150);r.raise_for_status()
    j=r.json();d=j["daily"];return {date.fromisoformat(day):{v:d[v][i] for v in VARS} for i,day in enumerate(d["time"])},j
def avg(a,w):return float(np.average(a,weights=w))
def main():
    p=argparse.ArgumentParser()
    for k in ("observations","parcels","out-dir"):p.add_argument("--"+k,required=True)
    a=p.parse_args();out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    units={}
    for f in json.loads(Path(a.parcels).read_text())["features"]:
        parts,_=intersections(f,10)
        for c,r in parts.items():units[(str(f["id"]),c)]=r["area_ha"]
    area=sum(units.values());obs,raw,paired=read(a.observations,units)
    groups={};weather={};group_area=defaultdict(float)
    for k,ha in units.items():
        lat,lon=h3.cell_to_latlng(k[1]);grid=(round(lat*4)/4,round(lon*4)/4);groups[k]=grid;group_area[grid]+=ha
    for grid in sorted(group_area):
        weather[grid],j=fetch(*grid);(out/("weather-"+str(grid[0])+"_"+str(grid[1])+".json")).write_text(json.dumps(j));print("ERA5",grid,len(weather[grid]),flush=True)
    climat=defaultdict(dict)
    for grid,dd in weather.items():
        mm=defaultdict(list)
        for d,v in dd.items():mm[d.isoformat()[:7]].append(v)
        for m,vs in mm.items():
            if len(vs)!=calendar.monthrange(*map(int,m.split("-")))[1]:continue
            if any(r.get(v) is None for r in vs for v in VARS):continue
            climat[m][grid]={v:float(sum(r[v] for r in vs) if v=="precipitation_sum" else np.mean([r[v] for r in vs])) for v in VARS}
    cell_month=defaultdict(lambda:defaultdict(lambda:np.zeros(7)));direct=defaultdict(lambda:defaultdict(list));cv=defaultdict(lambda:defaultdict(list))
    for k,oo in obs.items():
        ha=units[k];lsmax=max(v[2] for v in oo);dd=weather[groups[k]]
        for d,e,l,s in oo:direct[d.isoformat()[:7]][k].append((e,l))
        for i in range(1,len(oo)-1):
            b,o,c=oo[i-1:i+2];gap=(c[0]-b[0]).days
            if gap>MAX_GAP or o[0]<START or o[0]>END:continue
            w=dd.get(o[0]);m=o[0].isoformat()[:7]
            if not w or w["temperature_2m_mean"] is None or w["shortwave_radiation_sum"] is None:continue
            t=w["temperature_2m_mean"];par=w["shortwave_radiation_sum"]*.45;f=(o[0]-b[0]).days/gap
            e=b[1]+f*(c[1]-b[1]);l=b[2]+f*(c[2]-b[2]);err=(gpp(e,l,lsmax,t,par,PARAMS["C3"])-gpp(o[1],o[2],lsmax,t,par,PARAMS["C3"]))* .01*44/12
            cv[m][o[0].isoformat()].append((err,ha))
        i=0
        for d in DATES:
            while i+1<len(oo) and oo[i+1][0]<=d:i+=1
            b=oo[i];observed=b[0]==d
            if observed:e,l=b[1:3]
            elif b[0]<d and i+1<len(oo):
                c=oo[i+1];gap=(c[0]-b[0]).days
                if gap>MAX_GAP:continue
                f=(d-b[0]).days/gap;e=b[1]+f*(c[1]-b[1]);l=b[2]+f*(c[2]-b[2])
            else:continue
            w=dd.get(d)
            if not w or w["temperature_2m_mean"] is None or w["shortwave_radiation_sum"] is None:continue
            t=w["temperature_2m_mean"];par=w["shortwave_radiation_sum"]*.45
            co2=gpp(e,l,lsmax,t,par,PARAMS["C3"])*ha*.01*44/12
            cell_month[d.isoformat()[:7]][k]+=np.array([ha,co2,ha*observed,ha*e,ha*l,ha*par,ha*t])
    rows=[]
    for m in MONTHS:
        vals=cell_month[m];z=sum(vals.values(),np.zeros(7));den=z[0];n=calendar.monthrange(*map(int,m.split("-")))[1]
        cl=climat[m];met={v:avg([cl[k][v] for k in cl],[group_area[k] for k in cl]) for v in VARS} if len(cl)==len(group_area) else {}
        prev=[x for x in climat if x<m and x[5:]==m[5:] and len(climat[x])==len(group_area)]
        baseline={v:float(np.median([avg([climat[x][k][v] for k in climat[x]],[group_area[k] for k in climat[x]]) for x in prev])) for v in VARS} if prev else {}
        md=direct[m];hist=[]
        for k,vs in md.items():
            past=[np.mean(d[k],axis=0) for mm,d in direct.items() if mm<m and mm[5:]==m[5:] and k in d]
            if past:hist.append((units[k],*(np.mean(vs,axis=0)-np.median(past,axis=0))))
        resid=[avg([e for e,h in v],[h for e,h in v]) for v in cv[m].values()];rmse=float(np.sqrt(np.mean(np.square(resid)))) if resid else None
        r={"month":m,"co2_t":float(z[1]) if den else None,"covered_area_days":float(den),"coverage":float(den/(area*n)),"observed_share":float(z[2]/den) if den else None,"evi":float(z[3]/den) if den else None,"ndmi":float(z[4]/den) if den else None,"par":float(z[5]/den) if den else None,"temperature":float(z[6]/den) if den else None,"climate":met,"same_month_climate_median":baseline,"historical_matched_area_ha":sum(v[0] for v in hist),"historical_evi_anomaly":avg([v[1] for v in hist],[v[0] for v in hist]) if hist else None,"historical_ndmi_anomaly":avg([v[2] for v in hist],[v[0] for v in hist]) if hist else None,"interpolation_error_scale_t":float(rmse*(den-z[2])) if rmse is not None and den else None,"heldout_dates":len(resid)}
        if rows:
            pm=rows[-1]["month"];common=set(vals)&set(cell_month[pm]);w=[units[k] for k in common]
            if common:
                before=avg([cell_month[pm][k][1]/cell_month[pm][k][0] for k in common],w);after=avg([vals[k][1]/vals[k][0] for k in common],w)
                r.update(common_area_ha=sum(w),common_rate_before=before,common_rate_after=after,common_rate_change_pct=(after/before-1)*100 if before else None)
        rows.append(r);print(json.dumps(r,allow_nan=False),flush=True)
    with (out/"monthly-hex.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(["month","parcel_id","h3_id","covered_ha_days","gross_co2_t","observed_ha_days","evi_area_day_sum","ndmi_area_day_sum","par_area_day_sum","temperature_area_day_sum"])
        for m,vs in sorted(cell_month.items()):
            for k,z in sorted(vs.items()):w.writerow([m,*k,*z])
    report={"area_ha":area,"raw_records":raw,"paired":paired,"units_with_pairs":len(obs),"monthly":rows,"total_gross_t":sum(r["co2_t"] or 0 for r in rows),"sum_interpolation_error_scale_t":sum(r["interpolation_error_scale_t"] or 0 for r in rows),"latest_observation":max(o[-1][0] for o in obs.values()).isoformat(),"warning":"ERA5 regional climate; PAR approximated at 45% shortwave; generic C3 not calibrated coffee/forest separately; only covered area-days; no missing-as-zero; interpolation error sensitivity, not full confidence interval."}
    (out/"summary.json").write_text(json.dumps(report,allow_nan=False));print(json.dumps({k:v for k,v in report.items() if k!="monthly"}),flush=True)
if __name__=="__main__":main()
