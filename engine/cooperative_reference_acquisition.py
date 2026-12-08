"""Acquire real official Sentinel-2 catalogue evidence for cooperative reference locations.
Reference points are NOT productive polygons; no carbon result is inferred.
"""
import calendar, concurrent.futures, datetime as dt, json, pathlib, time
import requests
ROOT=pathlib.Path(__file__).resolve().parents[1]
CATALOG="https://stac.dataspace.copernicus.eu/v1/search"
def month_row(c,month,cutoff):
    key=f"2026-{month:02d}"
    end=dt.date(2026,month,calendar.monthrange(2026,month)[1])
    row={"cooperative_id":c["id"],"month":key,"cutoff":min(cutoff,end).isoformat(),"partial":cutoff<end,"scope":"reference_point_not_productive_territory","co2_stock_t":None,"status":"reference_missing","scenes":[]}
    p=c.get("reference")
    if not p:return row
    query={"collections":["sentinel-2-l2a"],"intersects":{"type":"Point","coordinates":[p["lon"],p["lat"]]},"datetime":f"{key}-01T00:00:00Z/{row['cutoff']}T23:59:59Z","limit":100}
    row["reference_scope"]=p["scope"]
    row["catalogue"]=CATALOG
    row["query"]=query
    if dt.date(2026,month,1)>cutoff:
        row["status"]="future_period";return row
    for attempt in range(3):
        try:
            response=requests.post(CATALOG,json=query,timeout=45)
            response.raise_for_status()
            d=response.json()
            features=d["features"]
            row["scenes"]=[{"id":f["id"],"date":f.get("properties",{}).get("datetime"),"scene_cloud_percent":f.get("properties",{}).get("eo:cloud_cover")} for f in features]
            row["next_page"]=any(l.get("rel")=="next" for l in d.get("links",[]))
            row["status"]="catalogue_observations_found" if features else "catalogue_empty_at_reference"
            row["retrieved_at"]=dt.datetime.now(dt.timezone.utc).isoformat()
            return row
        except Exception as exc:
            row["status"]="catalogue_error";row["error"]=str(exc)
            time.sleep(2**attempt)
    return row
def main():
    groups=json.loads((ROOT/"data/cooperatives-2026.json").read_text())["cooperatives"]
    assert len(groups)==25 and len({c["id"] for c in groups})==25
    cutoff=dt.datetime.now(dt.timezone.utc).date()
    jobs=[(c,m,cutoff) for c in groups for m in range(1,13)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        rows=list(pool.map(lambda args:month_row(*args),jobs))
    assert len(rows)==300
    out=ROOT/"cooperative-acquisition";out.mkdir(exist_ok=True)
    (out/"reference-catalogue-2026.json").write_text(json.dumps({"source":CATALOG,"cutoff":cutoff.isoformat(),"rows":rows},ensure_ascii=False,indent=2))
    from collections import Counter
    print(json.dumps({"cooperatives":25,"months":300,"catalogue_states":dict(Counter(r["status"] for r in rows)),"carbon_measurements":0}))
if __name__=="__main__":main()
