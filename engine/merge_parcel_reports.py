"""Merge exact parcel reports into a quality-aware GeoJSON and CSV."""
import argparse,json,csv
from pathlib import Path
from collections import Counter
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
def merge(parcels, spectral, lidar):
    ids=[str(f["id"]) for f in parcels["features"]]
    def index(paths):
        out={}
        for p in paths:
            for row in json.loads(p.read_text())["results"]:
                k=row["parcel_id"]
                if k in out:raise ValueError("Duplicate parcel report "+k)
                out[k]=row
        if set(out)!=set(ids):raise ValueError("Incomplete or unexpected parcel IDs")
        return out
    s=index(spectral);l=index(lidar);features=[];rows=[]
    counts={n:Counter() for n in NAMES};lc={n:Counter() for n in ("GEDI_L4A_V3","ATL08_V7")}
    for f in parcels["features"]:
        k=str(f["id"]);p=f["properties"];a=s[k];b=l[k]
        row={"parcel_id":k,"selection_order":p["selection_order"],"area_ha":p["computed_area_ha"],"distance_m":p["distance_to_field_m"]}
        for name in NAMES:
            x=a["indices"].get(name,{})
            q=x.get("quality","not_calculated");counts[name][q]+=1
            row.update({name+"_mean":x.get("mean"),name+"_coverage":x.get("valid_fraction"),name+"_quality":q,
                name+"_date":x.get("date"),name+"_scene":x.get("scene"),name+"_valid_pixels":x.get("valid_pixels"),
                name+"_raster":x.get("raster_file")})
        for name in lc:
            x=b["products"].get(name,{})
            q=x.get("status","not_calculated");lc[name][q]+=1
            row.update({name+"_candidates":x.get("candidate_granules"),name+"_status":q,name+"_in_parcel_samples":None})
        features.append({**f,"properties":{**p,**row}});rows.append(row)
    summary={"parcels":len(ids),"union_area_ha":parcels["metadata"]["union_area_ha"],
       "spectral_quality":{k:dict(v) for k,v in counts.items()},"lidar_catalog_status":{k:dict(v) for k,v in lc.items()},
       "warning":"FTW candidates only. Spectral quality is a preliminary screen. LiDAR candidates are not confirmed footprints. No carbon inference."}
    return {"type":"FeatureCollection","features":features,"metadata":{**parcels["metadata"],"analysis":summary}},rows,summary
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--parcels",required=True);p.add_argument("--reports",required=True);p.add_argument("--out-dir",required=True);a=p.parse_args()
    d=Path(a.reports);o=Path(a.out_dir);o.mkdir(parents=True,exist_ok=True)
    data,rows,summary=merge(json.loads(Path(a.parcels).read_text()),sorted(d.rglob("spectral-*.json")),sorted(d.rglob("lidar-*.json")))
    (o/"parcel-indicators.geojson").write_text(json.dumps(data,allow_nan=False))
    (o/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))
    with (o/"parcel-indicators.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps(summary,indent=2))
