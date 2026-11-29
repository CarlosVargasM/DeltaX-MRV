"""Regional climate context from public NASA POWER daily meteorology.
The native meteorology grid (~0.5 x 0.625 degrees) is not parcel-scale weather.
"""
import argparse,json,csv,math,statistics,time
from datetime import date,timedelta,datetime,timezone
from pathlib import Path
from collections import defaultdict
import requests
from shapely.geometry import shape

API="https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMS=("T2M","T2M_MAX","T2M_MIN","PRECTOTCORR","RH2M","GWETROOT")
def cell(lat,lon):
    # Representative query points on the MERRA-2 nominal meteorology grid.
    return (round(lat/.5)*.5,round(lon/.625)*.625)
def days(a,b):
    if a>b:raise ValueError("Dates reversed")
    return [(a+timedelta(days=i)).strftime("%Y%m%d") for i in range((b-a).days+1)]
def fetch(lat,lon,start,end,session=requests):
    params={"parameters":",".join(PARAMS),"community":"AG","latitude":lat,"longitude":lon,
        "start":start.replace("-",""),"end":end.replace("-",""),"format":"JSON","time-standard":"UTC"}
    response=session.get(API,params=params,timeout=120);response.raise_for_status()
    raw=response.json()
    if not all(p in raw["properties"]["parameter"] for p in PARAMS):raise ValueError("Missing climate parameter")
    return raw,response.url
def monthly(raw,start,end):
    series=raw["properties"]["parameter"];missing=raw.get("header",{}).get("fill_value",-999)
    periods=defaultdict(list)
    for d in days(date.fromisoformat(start),date.fromisoformat(end)):periods[d[:6]].append(d)
    result=[]
    for m,expected in sorted(periods.items()):
        row={"month":m[:4]+"-"+m[4:],"expected_days":len(expected),"valid_days":{}}
        for p in PARAMS:
            values=[]
            for d in expected:
                v=series[p].get(d)
                if isinstance(v,(float,int)) and math.isfinite(v) and v!=missing and v!=-999:values.append(float(v))
            row["valid_days"][p]=len(values)
            # No missing-day imputation. Suppress period statistics unless complete.
            row[p]=None if len(values)!=len(expected) else (sum(values) if p=="PRECTOTCORR" else max(values) if p=="T2M_MAX" else min(values) if p=="T2M_MIN" else statistics.mean(values))
            if p=="PRECTOTCORR":
                row["dry_days_below_1mm"]=sum(v<1 for v in values) if len(values)==len(expected) else None
        result.append(row)
    return result
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--parcels",required=True);p.add_argument("--start",default="2025-01-01");p.add_argument("--end",default="2026-04-30")
    p.add_argument("--out-dir",required=True);a=p.parse_args()
    fs=json.loads(Path(a.parcels).read_text())["features"]
    points=defaultdict(list)
    for f in fs:
        g=shape(f["geometry"]).representative_point();points[cell(g.y,g.x)].append(str(f["id"]))
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    results=[];mapping=[];errors=[]
    for lat,lon in sorted(points):
        key=f"{lat:.3f},{lon:.3f}"
        mapping.extend({"parcel_id":pid,"climate_cell_id":key} for pid in points[(lat,lon)])
        try:
            raw,url=fetch(lat,lon,a.start,a.end)
            result={"climate_cell_id":key,"query_coordinates":[lon,lat],"query_url":url,
                "source_geometry":raw.get("geometry"),"parameters":raw.get("parameters"),"parcel_count":len(points[(lat,lon)]),
                "months":monthly(raw,a.start,a.end)}
            (out/("raw-"+key+".json")).write_text(json.dumps(raw,allow_nan=False))
            results.append(result)
        except Exception as e:errors.append({"climate_cell_id":key,"error":type(e).__name__})
        time.sleep(.5)
    report={"source":"NASA POWER","retrieved_at":datetime.now(timezone.utc).isoformat(),
      "start":a.start,"end":a.end,"parcel_count":len(fs),"grid_cells":len(points),
      "successful_cells":len(results),"cells":results,"parcel_cell_map":mapping,"errors":errors,
      "warning":"Regional gridded estimates, not on-site sensors or unique parcel measurements. Root-zone wetness is a modeled relative index. Monthly max/min are extremes; incomplete parameters suppressed."}
    (out/"climate.json").write_text(json.dumps(report,allow_nan=False))
    with (out/"monthly-climate.csv").open("w",newline="",encoding="utf-8") as f:
        fields=["climate_cell_id","month","expected_days",*PARAMS,"dry_days_below_1mm"]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for c in results:
            for m in c["months"]:w.writerow({"climate_cell_id":c["climate_cell_id"],**{k:m.get(k) for k in fields if k!="climate_cell_id"}})
    print(json.dumps({"parcel_count":len(fs),"grid_cells":len(points),"successful_cells":len(results),
        "errors":errors,"latest_month":[{"cell":c["climate_cell_id"],**c["months"][-1]} for c in results]},allow_nan=False))
    if not results:raise SystemExit("No climate observations")
if __name__=="__main__":main()
