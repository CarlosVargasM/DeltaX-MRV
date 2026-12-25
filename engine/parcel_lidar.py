"""Find NASA GEDI and ICESat-2 catalog candidates per FTW field.
A granule bounding box is not proof of actual in-field shots."""
import argparse,json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import datetime,timezone
from lidar import discover

PRODUCTS=("GEDI_L4A_V3","ATL08_V7")
def check(f,start,end):
    row={"parcel_id":str(f["id"]),"selection_order":f["properties"].get("selection_order"),
        "area_ha":f["properties"].get("computed_area_ha"),"products":{}}
    for product in PRODUCTS:
        try:
            d=discover(f["geometry"],start,end,product)
            row["products"][product]={"candidate_granules":d["count"],"query_url":d["query_url"],
               "granule_ids":[x["id"] for x in d["granules"]],"first_page_only":False,"catalog_truncated":d["truncated"],
               "in_parcel_samples":None,"status":"catalog_candidates_only" if d["count"] else "no_candidates_returned"}
        except Exception as ex:
            row["products"][product]={"status":"query_failed","error":str(ex),"candidate_granules":None,"in_parcel_samples":None}
    return row
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--parcels",required=True);p.add_argument("--start",required=True);p.add_argument("--end",required=True)
    p.add_argument("--out",required=True);p.add_argument("--shard",type=int,default=0);p.add_argument("--shards",type=int,default=1)
    a=p.parse_args();features=json.loads(Path(a.parcels).read_text())["features"]
    selected=features[a.shard::a.shards]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(lambda f:check(f,a.start,a.end),selected))
    r={"source":"NASA CMR","start":a.start,"end":a.end,"retrieved_at":datetime.now(timezone.utc).isoformat(),
        "results":rows,"warning":"Catalog intersection only; HDF5 quality and in-field samples not established."}
    Path(a.out).write_text(json.dumps(r,allow_nan=False))
    print(json.dumps({"parcels":len(rows),"counts":{p:sum((r["products"][p]["candidate_granules"] or 0)>0 for r in rows) for p in PRODUCTS}}))
if __name__=="__main__":main()
