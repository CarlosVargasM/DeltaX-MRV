"""External candidate samples only. No change to PILOT-10HA or approval of a model."""
import json, random, unicodedata
from pathlib import Path
from urllib.parse import quote
import requests
from concurrent.futures import ThreadPoolExecutor
from shapely.geometry import shape, box, mapping
from shapely.ops import transform
from pyproj import Transformer
from parameters import load

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD",str(s).strip().lower()) if not unicodedata.combining(c))
def get(url,params=None):
    try:
        r=requests.get(url,params=params or {"f":"json"},timeout=30);r.raise_for_status()
        return r.json()
    except Exception as e:return {"error":str(e)[:400]}
def scan(service,cfg):
    url=cfg["marn_root"]+"/"+quote(service,safe="")+"/FeatureServer"
    service_meta=get(url)
    result={"service":url,"metadata":service_meta,"layers":[],"samples":[]}
    labels={norm(label):group for group,values in json.loads(cfg["candidate_labels"]).items() for label in values}
    for layer in service_meta.get("layers",[]):
        layer_url=url+"/"+str(layer["id"]);meta=get(layer_url)
        row={"url":layer_url,"metadata":meta,"queries":[]}
        result["layers"].append(row)
        if meta.get("geometryType")!="esriGeometryPolygon":continue
        fields=[f for f in meta.get("fields",[]) if f.get("type")=="esriFieldTypeString"]
        ranked=sorted(fields,key=lambda f: not any(k in norm(f.get("name","")+" "+f.get("alias","")) for k in ("cobert","uso","clase","clasif","cultivo")))
        for field in ranked[:5]:
            name=field["name"]
            distinct=get(layer_url+"/query",{"f":"json","where":"1=1","outFields":name,"returnGeometry":"false","returnDistinctValues":"true","resultRecordCount":200})
            values=[f.get("attributes",{}).get(name) for f in distinct.get("features",[])]
            renderer=meta.get("drawingInfo",{}).get("renderer",{})
            if renderer.get("field1","").lower()==name.lower():
                values.extend(x.get("value") for x in renderer.get("uniqueValueInfos",[]))
            values=list(dict.fromkeys(v for v in values if v is not None))
            row["queries"].append({"field":name,"distinct":values,"error":distinct.get("error")})
            matches=[v for v in values if v is not None and norm(v) in labels]
            if not matches:continue
            oid=meta.get("objectIdField") or "objectid"
            for label in matches:
                group=labels[norm(label)]
                where=name+" = '"+str(label).replace("'","''")+"'"
                ids=get(layer_url+"/query",{"f":"json","where":where,"returnIdsOnly":"true"}).get("objectIds") or []
                ids=sorted(set(ids));random.Random(int(cfg["selection_seed"])).shuffle(ids)
                n=int(cfg["samples_per_label"])
                if not ids:
                    row["queries"].append({"label":label,"count_available":0,"sample_count":0});continue
                fs=get(layer_url+"/query",{"f":"geojson","objectIds":",".join(map(str,ids[:n*5])),"outFields":oid+","+name,"returnGeometry":"true","outSR":4326})
                chosen=[]
                for f in fs.get("features",[]):
                    if not f.get("geometry"):continue
                    g=shape(f["geometry"])
                    if g.is_empty or not g.is_valid or g.geom_type not in ("Polygon","MultiPolygon"):continue
                    center=g.representative_point();zone=int((center.x+180)//6)+1
                    epsg=32600+zone if center.y>=0 else 32700+zone
                    forward=Transformer.from_crs(4326,epsg,always_xy=True).transform
                    inverse=Transformer.from_crs(epsg,4326,always_xy=True).transform
                    pg=transform(forward,g);half=float(cfg["sample_half_side_m"])
                    inner=pg.buffer(-half*1.42)
                    if inner.is_empty:continue
                    pt=inner.representative_point()
                    square=box(pt.x-half,pt.y-half,pt.x+half,pt.y+half)
                    if not pg.covers(square):continue
                    ident=f.get("properties",{}).get(oid,f.get("id"))
                    if ident is None:continue
                    chosen.append({"source":layer_url,"object_id":ident,"field":name,"original_label":label,"candidate_class":group,
                      "geometry":mapping(transform(inverse,square)),"reference_observation_date":None,"permission_status":"not_yet_verified",
                      "status":"candidate_only","purpose":"external_calibration_not_pilot"})
                    if len(chosen)>=n:break
                result["samples"].extend(chosen)
                row["queries"].append({"label":label,"count_available":len(ids),"sample_count":len(chosen),"error":fs.get("error")})
            break
    return result
def main():
    cfg={r["parameter"]:r["value"] for r in load()["cultivation_calibration_parameters"]}
    with ThreadPoolExecutor(max_workers=4) as pool:
        services=list(pool.map(lambda s:scan(s,cfg),cfg["marn_candidate_services"].split(",")))
    catalog=get(cfg["rdm_catalog"],{"page":1,"pageSize":300})
    # Catalog is not an accepted training dataset; preserve original metadata and provenance.
    collections=catalog.get("items",catalog.get("collections",[])) if isinstance(catalog,dict) else []
    relevant=[]
    for c in collections:
        blob=norm(json.dumps(c,ensure_ascii=False))
        bbox=c.get("extent",{}).get("spatial",{}).get("bbox",[])
        regional=any(len(b)==4 and b[0]<=-87.7 and b[2]>=-90.2 and b[1]<=14.5 and b[3]>=13.1 for b in bbox)
        if regional or any(k in blob for k in ("el salvador","central america","guatemala","honduras","latin america","america central")):relevant.append(c)
    samples=[s for d in services for s in d["samples"]]
    from collections import Counter
    summary={"candidate_counts":dict(Counter(x["candidate_class"] for x in samples)),"service_count":len(services),
      "rdm_relevant_collections":len(relevant),"rdm_catalog_items_returned":len(collections),"rdm_catalog_total":catalog.get("totalCount"),"approved_sample_count":0,"pilot_unchanged":"PILOT-10HA",
      "note":"Candidate geometries only. Dates, reuse permissions and independent holdout must be established before training."}
    out=Path("calibration-evidence");out.mkdir(exist_ok=True)
    (out/"source-metadata.json").write_text(json.dumps({"marn":services,"rdm_catalog":catalog,"rdm_relevant":relevant},ensure_ascii=False,indent=2))
    (out/"candidate-samples.geojson").write_text(json.dumps({"type":"FeatureCollection","features":[{"type":"Feature","geometry":s["geometry"],"properties":{k:v for k,v in s.items() if k!="geometry"}} for s in samples]},ensure_ascii=False,indent=2))
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":main()
