"""Check alternative catalogs over San Carlos, explicitly not in-field observations."""
import json
from pathlib import Path
from datetime import date,timedelta
from shapely.geometry import shape,mapping,box
from shapely.ops import unary_union
import requests
from urllib.parse import urljoin
from lidar import discover
from master_aoi import parcel_collection
import os

def stac_items(endpoint,body,session=requests):
    """Follow every STAC page; limit is only the provider page size."""
    url,method,items,seen,visited=endpoint,"POST",[],set(),set()
    while True:
        key=(method,url,json.dumps(body,sort_keys=True))
        if key in visited:raise ValueError("Repeated STAC pagination link")
        visited.add(key)
        r=session.request(method,url,json=body if method=="POST" else None,timeout=60);r.raise_for_status();page=r.json()
        for x in page["features"]:
            if x["id"] not in seen:seen.add(x["id"]);items.append(x)
        link=next((x for x in page.get("links",[]) if x.get("rel")=="next"),None)
        if not link:return items
        url=urljoin(url,link["href"]);method=link.get("method","GET").upper()
        body=({**body,**link.get("body",{})} if link.get("merge") else link.get("body",{})) if method=="POST" else {}
def main():
    out=Path("source-pilot");out.mkdir(exist_ok=True)
    fs=parcel_collection(os.environ.get("TERRITORY") or None)["features"]
    u=unary_union([shape(f["geometry"]) for f in fs]);geom=mapping(u)
    target=date(2026,11,30);start=target-timedelta(days=30)
    report={"target":str(target),"start":str(start),"parcel_count":len(fs),"catalogs":{},"note":"Catalog candidates only; no authenticated footprint download or radar pixel validation."}
    for p in ("GEDI_L4A_V3","GEDI_L4A_V2_1","ATL08_V7"):
        try:
            d=discover(geom,str(start),str(target),p)
            report["catalogs"][p]={"status":"catalog_candidates_only","count":d["count"],"latest_start":max((x["start"] for x in d["granules"] if x["start"]),default=None),"query_url":d["query_url"],"granules":d["granules"]}
        except Exception as e:report["catalogs"][p]={"status":"query_failed","error":str(e)[:500]}
    for endpoint,collection in (("https://earth-search.aws.element84.com/v1/search","sentinel-1-grd"),("https://planetarycomputer.microsoft.com/api/stac/v1/search","sentinel-1-grd")):
        try:
            items=stac_items(endpoint,{"collections":[collection],"intersects":mapping(box(*u.bounds)),"datetime":str(start)+"T00:00:00Z/"+str(target)+"T23:59:59Z","limit":100})
            report["catalogs"]["Sentinel-1 "+endpoint]={"status":"catalog_candidates_only","count":len(items),"latest":max((x["properties"].get("datetime") or x["properties"].get("start_datetime") or "" for x in items),default=None),"items":[{"id":x["id"],"datetime":x["properties"].get("datetime"),"collection":x["collection"],"assets":list(x["assets"])} for x in items]}
        except Exception as e:report["catalogs"]["Sentinel-1 "+endpoint]={"status":"query_failed","error":str(e)[:500]}
    (out/"summary.json").write_text(json.dumps(report,indent=2));print(json.dumps({k:{a:b for a,b in v.items() if a not in ("granules","items")} for k,v in report["catalogs"].items()}),flush=True)
if __name__=="__main__":main()
