"""Step 13: USGS native catalogue and GEDI L4A collection resolution.
No image download, no resampling. Provider metadata is not measurement data.
"""
import argparse, collections, gzip, json, time
from pathlib import Path
import requests
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.prepared import prep
from step13_cdse_catalogue import get_geometries, canonical, BEGIN, END

STAC="https://landsatlook.usgs.gov/stac-server/search"
CMR="https://cmr.earthdata.nasa.gov/search"
COLLECTIONS=["landsat-c2l1","landsat-c2l2-sr","landsat-c2l2-st"]
# Retain independent product levels, never combine into a fictitious acquisition.
MISSION={"landsat-7":"L7","landsat-8":"L8","landsat-9":"L9"}

def request(session,method,url,**kwargs):
    for attempt in range(5):
        r=session.request(method,url,timeout=90,**kwargs)
        if r.status_code not in (429,500,502,503,504):
            r.raise_for_status();return r
        time.sleep(2**attempt)
    r.raise_for_status()

def landsat(out,geoms,start,end):
    session=requests.Session()
    bounds=list(unary_union(list(geoms.values())).bounds)
    prepared={i:prep(g) for i,g in geoms.items()}
    counts=collections.Counter(); per=collections.Counter(); errors=[]
    with gzip.open(out/"landsat-items.jsonl.gz","wt",encoding="utf-8") as f:
        for collection in COLLECTIONS:
            seen=set()
            try:
                method="GET";url=STAC
                kwargs={"params":{"collections":collection,"bbox":",".join(map(str,bounds)),
                          "datetime":start+"T00:00:00Z/"+end+"T00:00:00Z","limit":100}}
                pages=set()
                while url:
                    key=canonical([method,url,kwargs])
                    if key in pages:raise RuntimeError("repeated STAC page")
                    pages.add(key)
                    data=request(session,method,url,**kwargs).json()
                    for item in data["features"]:
                        if item["id"] in seen:continue
                        seen.add(item["id"])
                        properties=item["properties"]
                        dt=properties.get("datetime") or properties.get("start_datetime")
                        if not dt:raise RuntimeError("missing acquisition date")
                        if not start<=dt[:10]<end:continue
                        platform=MISSION.get(str(properties.get("platform","")).strip().lower().replace("_","-"))
                        if platform is None:
                            # USGS product IDs carry official mission prefixes; retain source property unchanged.
                            prefix=item["id"][:4].upper()
                            platform={"LE07":"L7","LC08":"L8","LC09":"L9","LO08":"L8","LO09":"L9","LT08":"L8","LT09":"L9"}.get(prefix)
                        if not platform:
                            counts["other_platform"]+=1
                            counts["unmapped:"+str(properties.get("platform",""))+":"+item["id"][:4]]+=1
                            continue
                        if not item.get("geometry"):
                            counts["missing_footprint"]+=1;continue
                        footprint=shape(item["geometry"])
                        matches=[i for i,g in prepared.items() if g.intersects(footprint)]
                        if not matches:continue
                        f.write(canonical({"platform":platform,"territories":matches,"collection":collection,"item":item})+"\n")
                        counts[platform+":"+collection]+=1
                        per.update(matches)
                    next_link=next((l for l in data.get("links",[]) if l.get("rel")=="next"),None)
                    if not next_link:break
                    url=next_link["href"];method=next_link.get("method","GET").upper()
                    kwargs={"json":next_link.get("body",{})} if method=="POST" else {}
                counts["complete:"+collection]=1
            except Exception as e:errors.append({"collection":collection,"error":str(e)})
    return {"counts":dict(counts),"by_territory":dict(per),"errors":errors,"native_measurements_loaded":0,
            "start":start,"end_exclusive":end,"scope":"STAC items intersecting protected geometries; levels counted separately"}

def gedi(out,geoms):
    session=requests.Session()
    bounds=",".join(map(str,unary_union(list(geoms.values())).bounds))
    queries=[{"doi":"10.3334/ORNLDAAC/2508"},{"short_name":"GEDI_L4A_AGB_Density_V3"},
             {"keyword":"GEDI L4A Footprint Level Aboveground Biomass Density"}]
    discovered={};errors=[];results=[]
    for q in queries:
        try:
            page=1
            while True:
                r=request(session,"GET",CMR+"/collections.umm_json",params={**q,"page_size":100,"page_num":page})
                items=r.json()["items"]
                for item in items:
                    u=item["umm"]
                    title=u.get("EntryTitle","")
                    if "GEDI" in title and "L4A" in title and "Footprint" in title:
                        discovered[item["meta"]["concept-id"]]=item
                if len(items)<100:break
                page+=1
        except Exception as e:errors.append({"query":q,"error":str(e)})
    with gzip.open(out/"gedi-l4a-collections.jsonl.gz","wt",encoding="utf-8") as f:
        for cid,item in sorted(discovered.items()):
            try:
                r=request(session,"GET",CMR+"/granules.umm_json",params={"collection_concept_id":cid,
                    "bounding_box":bounds,"temporal":BEGIN+"T00:00:00Z,2025-05-31T23:59:59.999Z","page_size":1})
                n=r.headers.get("CMR-Hits")
                if n is None:raise RuntimeError("missing CMR-Hits")
                row={"concept_id":cid,"short_name":item["umm"].get("ShortName"),"version":item["umm"].get("Version"),
                     "title":item["umm"].get("EntryTitle"),"bbox_granules":int(n)}
                results.append(row)
                f.write(canonical({"summary":row,"collection":item})+"\n")
            except Exception as e:errors.append({"collection":cid,"error":str(e)})
    if not discovered:errors.append({"reason":"No L4A collections resolved; not evidence of absent observations"})
    return {"results":results,"errors":errors,"native_measurements_loaded":0,"scope":"CMR bounding-box candidates only"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--mode",choices=["landsat","gedi"],required=True)
    p.add_argument("--start",default=BEGIN);p.add_argument("--end",default=END)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    assert BEGIN<=a.start<a.end<=END
    a.output.mkdir(parents=True,exist_ok=False)
    h,geoms=get_geometries()
    report=landsat(a.output,geoms,a.start,a.end) if a.mode=="landsat" else gedi(a.output,geoms)
    report.update({"geometry_master_sha256":h,"territories":len(geoms)})
    (a.output/"report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    if report["errors"]:raise SystemExit(1)
