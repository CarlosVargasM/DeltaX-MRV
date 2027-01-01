"""Step 13: provider catalogue expansion. Metadata only; never invent observations."""
import argparse, collections, datetime, gzip, json
from pathlib import Path
import requests
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.prepared import prep
from step13_cdse_catalogue import get_geometries, query, canonical, BEGIN, END

CMR="https://cmr.earthdata.nasa.gov/search"
# Exact short names from the research, candidate discovery (all returned versions retained).
# Not an exhaustive inventory. Verify platform attribution against returned collection metadata.
PRODUCTS={
 "GEDI":["GEDI01_B","GEDI02_A","GEDI02_B","GEDI04_A"],
 "ICESat-2":["ATL03","ATL08"],
 "Terra":["MOD13Q1","MOD11A1"],
 "Aqua":["MYD13Q1","MYD11A1"],
 "Terra/Aqua":["MCD12Q1"],
 "Suomi NPP":["VNP13A1","VNP21A1D"],
 "NOAA-20":["VJ113A1","VJ121A1D","VJ121A1N"],
 "NOAA-21":["VJ213A1","VJ221A1D"],
 "SMAP":["SPL3SMP_E"],
 "GPM/IMERG":["GPM_3IMERGHH"],
 "GRACE-FO":["TELLUS_GRAC-GRFO_MASCON_CRI_GRID_RL06.3_V4"],
 "OCO-2":["OCO2_L2_Lite_FP"],
 "OCO-3":["OCO3_L2_Lite_FP"],
 "ECOSTRESS":["ECO_L2_LSTE","ECO_L2G_LSTE"],
}
def get(session,url,params):
    r=session.get(url,params=params,timeout=90,headers={"Client-Id":"DeltaX-step13"})
    r.raise_for_status()
    return r
def nasa(out,bounds,start=BEGIN,end=END):
    end_inclusive=(datetime.date.fromisoformat(end)-datetime.timedelta(days=1)).isoformat()
    session=requests.Session()
    result=[]
    errors=[]
    with gzip.open(out/"cmr-collections.jsonl.gz","wt",encoding="utf8") as stream:
        for family,names in PRODUCTS.items():
            for name in names:
                try:
                    entries=[]
                    page=1
                    while True:
                        r=get(session,CMR+"/collections.umm_json",{"short_name":name,"page_size":100,"page_num":page})
                        items=r.json()["items"]
                        entries.extend(items)
                        if len(items)<100:break
                        page+=1
                    if not entries:
                        result.append({"family":family,"short_name":name,"status":"no_collection_match"})
                    for item in entries:
                        # CMR-Hits is a catalogue count for the bounding box, not exact parcel intersections.
                        cid=item["meta"]["concept-id"]
                        r=get(session,CMR+"/granules.umm_json",{"collection_concept_id":cid,"bounding_box":",".join(map(str,bounds)),
                          "temporal":start+"T00:00:00Z,"+end_inclusive+"T23:59:59.999Z","page_size":1})
                        hits=r.headers.get("CMR-Hits")
                        if hits is None:raise RuntimeError("Missing CMR-Hits")
                        row={"family":family,"short_name":name,"concept_id":cid,
                             "version":item["umm"].get("Version"),"bbox_granules":int(hits),"status":"counted"}
                        result.append(row)
                        stream.write(canonical({"summary":row,"collection":item})+"\n")
                except Exception as e:
                    errors.append({"family":family,"short_name":name,"error":str(e)})
    return {"queries":sum(map(len,PRODUCTS.values())),"results":result,"errors":errors,"native_measurements_loaded":0,
            "scope":"bounding box candidate counts; versions may overlap; not exact geometry counts"}
def s5p(out,start,end,geoms,bounds):
    session=requests.Session()
    prepared={i:prep(g) for i,g in geoms.items()}
    seen=set();counts=collections.Counter();territories=collections.Counter();errors=[]
    with gzip.open(out/"s5p-products.jsonl.gz","wt",encoding="utf8") as stream:
        try:
            for p in query(session,"SENTINEL-5P",start,end,bounds):
                if p["Id"] in seen:continue
                seen.add(p["Id"])
                if not p.get("GeoFootprint"):
                    counts["missing_footprint"]+=1
                    continue
                g=shape(p["GeoFootprint"])
                intersects=[i for i,pg in prepared.items() if pg.intersects(g)]
                if not intersects:continue
                stream.write(canonical({"territories":intersects,"product":p})+"\n")
                counts["products"]+=1
                territories.update(intersects)
        except Exception as e:errors.append(str(e))
    return {"start":start,"end_exclusive":end,"counts":dict(counts),"by_territory":dict(territories),"errors":errors,"native_measurements_loaded":0}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=["nasa","s5p"],required=True)
    p.add_argument("--start",default=BEGIN)
    p.add_argument("--end",default=END)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    assert BEGIN<=a.start<a.end<=END
    a.output.mkdir(parents=True,exist_ok=False)
    h,geoms=get_geometries()
    bounds=unary_union(list(geoms.values())).bounds
    report=nasa(a.output,bounds,a.start,a.end) if a.mode=="nasa" else s5p(a.output,a.start,a.end,geoms,bounds)
    report.update({"geometry_master_sha256":h,"territories":len(geoms),"bounds":bounds})
    (a.output/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps(report,ensure_ascii=False))
    if report["errors"]:raise RuntimeError("Partial provider response; see report")
