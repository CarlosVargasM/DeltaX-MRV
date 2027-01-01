"""MRV-first daily agroclimate; complement only absent variables, on the same UTC date basis."""
import argparse,csv,hashlib,json,math,statistics,urllib.parse,urllib.request
from pathlib import Path
from datetime import date,timedelta
BASE=("T2M","T2M_MAX","T2M_MIN","PRECTOTCORR","RH2M","GWETROOT")
EXTRA=("ALLSKY_SFC_SW_DWN","WS2M","PS")
def load(p):return json.loads(p.read_text())
def valid(v,fill):return isinstance(v,(int,float)) and math.isfinite(v) and v not in (fill,-999)
def get_extra(lat,lon,start,end):
    q=urllib.parse.urlencode({"parameters":",".join(EXTRA),"community":"AG","latitude":lat,"longitude":lon,"start":start.replace("-",""),"end":end.replace("-",""),"format":"JSON","time-standard":"UTC"})
    url="https://power.larc.nasa.gov/api/temporal/daily/point?"+q
    with urllib.request.urlopen(url,timeout=90) as r:raw=json.load(r)
    return raw,url
def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    archive=Path(a.archive);out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    report=load(next(archive.rglob("climate.json")))
    master=load(Path("engine/DeltaX-Master-Geometries.json"))["cooperatives"]["SV-05"]
    start,end=report["start"],report["end"]
    d0,d1=map(date.fromisoformat,(start,end));days=[(d0+timedelta(days=i)).strftime("%Y%m%d") for i in range((d1-d0).days+1)]
    cases={}
    for role in ("reference","candidate_reference"):
        point=master[role];lat=round(point["lat"]/.5)*.5;lon=round(point["lon"]/.625)*.625
        key=f"{lat:.3f},{lon:.3f}"
        case=cases.setdefault(key,{"roles":[],"point_references":[],"coordinates":[lon,lat]})
        case["roles"].append(role);case["point_references"].append(point)
    summary={"territory":"SV-05","period":[start,end],"time_standard":"UTC","source_archive":{"repo":"CarlosVargasM/DeltaX-MRV","run_id":46325112423,"artifact_id":15334739337},"days":len(days),"primary_variables":list(BASE),"complementary_variables":list(EXTRA),"scenarios":[],"scope":"Regional weather scenarios selected by canonical reference points. No assumption of parcel ownership or cooperative-wide mean."}
    for key,case in cases.items():
        file=next(archive.rglob("raw-"+key+".json"))
        base=load(file); bp=base["properties"]["parameter"]; bf=base.get("header",{}).get("fill_value",-999)
        assert all(k in bp for k in BASE)
        assert all(set(days)<=set(bp[k]) and all(valid(bp[k][d],bf) for d in days) for k in BASE),"Missing existing MRV data: do not silently replace"
        lon,lat=case["coordinates"];extra,url=get_extra(lat,lon,start,end);ep=extra["properties"]["parameter"];ef=extra.get("header",{}).get("fill_value",-999)
        assert set(ep)==set(EXTRA),"Unexpected complement variables"
        assert all(all(valid(ep[k].get(d),ef) for d in days) for k in EXTRA),"Incomplete complementary data"
        (out/("nasa-power-extra-"+key+".json")).write_text(json.dumps(extra,allow_nan=False))
        daily=out/("sv05-weather-"+key+".csv")
        with daily.open("w",newline="") as f:
            w=csv.writer(f);w.writerow(["date",*BASE,*EXTRA])
            for d in days:w.writerow([date(int(d[:4]),int(d[4:6]),int(d[6:])).isoformat(),*[bp[k][d] for k in BASE],*[ep[k][d] for k in EXTRA]])
        units={k:base.get("parameters",{}).get(k,{}).get("units") for k in BASE}
        units.update({k:extra.get("parameters",{}).get(k,{}).get("units") for k in EXTRA})
        stats={k:{"mean":statistics.mean((bp if k in BASE else ep)[k][d] for d in days),"valid_days":len(days),"unit":units[k],"source":"MRV archive" if k in BASE else "NASA POWER complement"} for k in BASE+EXTRA}
        case.update({"cell":key,"base_sha256":hashlib.sha256(file.read_bytes()).hexdigest(),"daily_sha256":hashlib.sha256(daily.read_bytes()).hexdigest(),"complement_url":url,"daily_file":daily.name,"variables":stats,"source_geometry_mrv":base.get("geometry"),"source_geometry_complement":extra.get("geometry")})
        summary["scenarios"].append(case)
    (out/"sv05-weather-provenance.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False))
    print("SV05_MRV_MERGE",json.dumps(summary,allow_nan=False))
if __name__=="__main__":main()
