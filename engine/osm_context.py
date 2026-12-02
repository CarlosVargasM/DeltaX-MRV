"""OSM contextual layer. Never feeds verified cover, biomass or historical truth."""
import argparse,json,math
from datetime import datetime,timezone
from pathlib import Path
from collections import Counter
import requests
from shapely.geometry import Polygon,LineString,Point,box,mapping
from parameters import load

D=load()
P={r["parameter"]:r["value"] for r in D["infrastructure_source_parameters"]}
def query(bbox):
    w,s,e,n=map(float,bbox)
    if not all(map(math.isfinite,(w,s,e,n))) or not (-180<=w<e<=180 and -90<=s<n<=90):
        raise ValueError("Invalid WGS84 bbox")
    if max(e-w,n-s)>float(P["osm_max_bbox_degrees"]):
        raise ValueError("Use smaller public bounding boxes")
    b=f"({s:.7f},{w:.7f},{n:.7f},{e:.7f})"
    selectors=["building","highway","landuse","leisure","amenity","natural","waterway"]
    return '[out:json][timeout:'+P["osm_timeout_s"]+'];('+''.join('way["'+t+'"]'+b+';rel["'+t+'"]'+b+';' for t in selectors)+'node["natural"="tree"]'+b+';);out geom;'

def classify(tags):
    if tags.get("building") not in (None,"no"):return "building_candidate"
    if "highway" in tags:
        return "path_candidate" if tags["highway"] in ("footway","path","steps","bridleway") else "road_candidate"
    if tags.get("amenity")=="parking":return "parking_candidate"
    if tags.get("amenity") in ("school","hospital","clinic","university","townhall"):return "public_facility_candidate"
    if tags.get("landuse") in ("farmland","orchard","vineyard","plant_nursery"):return "crop_landuse_candidate"
    if tags.get("landuse") in ("industrial","commercial","residential"):return "built_landuse_candidate"
    if tags.get("natural")=="tree":return "tree_candidate"
    if tags.get("natural") in ("wood","scrub") or tags.get("landuse")=="forest":return "woody_cover_candidate"
    if tags.get("leisure") in ("park","garden","recreation_ground"):return "green_space_candidate"
    if tags.get("natural")=="water" or tags.get("waterway") in ("river","stream","canal","riverbank"):return "water_candidate"
    return "other_context"

def parse(data,bbox,require_snapshot=True):
    if P["osm_role"]!="complementary_only":raise ValueError("OSM policy missing")
    rows=data.get("elements")
    stamp=data.get("osm3s",{}).get("timestamp_osm_base")
    if data.get("remark") or not isinstance(rows,list) or (require_snapshot and not stamp) or len(rows)>int(P["osm_max_elements"]):
        raise ValueError("Incomplete or oversized OSM snapshot")
    if stamp:datetime.fromisoformat(stamp.replace("Z","+00:00"))
    boundary=box(*bbox);features=[];skipped=Counter();seen=set()
    keys=("building","highway","surface","width","height","building:levels","landuse","leisure","amenity","natural","waterway","area")
    for el in rows:
        typ=el.get("type"); ident=el.get("id")
        if not isinstance(ident,int) or (typ,ident) in seen:continue
        seen.add((typ,ident))
        tags={k:str(el["tags"][k]) for k in keys if k in el.get("tags",{})}
        category=classify(tags)
        if typ=="relation":
            skipped["relation_requires_topology"]+=1;continue
        try:
            if typ=="node":g=Point(float(el["lon"]),float(el["lat"]))
            elif typ=="way":
                coords=[(float(p["lon"]),float(p["lat"])) for p in el.get("geometry",[])]
                if len(coords)<2:raise ValueError("missing geometry")
                if not all(math.isfinite(x) and math.isfinite(y) and abs(x)<=180 and abs(y)<=90 for x,y in coords):raise ValueError("invalid coordinates")
                area=tags.get("area")=="yes" or ("highway" not in tags and "waterway" not in tags and tags.get("area")!="no")
                g=Polygon(coords) if area and len(coords)>=4 and coords[0]==coords[-1] else LineString(coords)
            else:continue
            if not g.is_valid or g.is_empty:raise ValueError("invalid geometry")
            g=g.intersection(boundary)
            if g.is_empty:continue
            features.append({"type":"Feature","geometry":mapping(g),"properties":{"osm_type":typ,"osm_id":ident,"category":category,"tags":tags,"status":"complementary_unverified","width_inferred":False}})
        except (KeyError,TypeError,ValueError):skipped["invalid_geometry"]+=1
    return {"type":"FeatureCollection","source":"OpenStreetMap","attribution":P["osm_attribution"],"license":P["osm_license"],"license_url":"https://www.openstreetmap.org/copyright","snapshot_utc":stamp,"status":"complementary_unverified","historical_evidence":False,"verified_crop_area_m2":None,"verified_biomass_t":None,"feature_counts":dict(Counter(f["properties"]["category"] for f in features)),"skipped":dict(skipped),"features":features}

def parse_map_xml(payload,bbox):
    """Public OSM map API response; retrieval time is not a snapshot date."""
    from xml.etree import ElementTree as ET
    root=ET.fromstring(payload)
    if root.tag!="osm":raise ValueError("Unexpected OSM XML root")
    if len(root)>int(P["osm_max_elements"]):raise ValueError("Oversized OSM map response")
    nodes={};rows=[]
    def tags(el):return {t.attrib["k"]:t.attrib["v"] for t in el.findall("tag")}
    for el in root.findall("node"):
        ident=int(el.attrib["id"]);coords={"lat":float(el.attrib["lat"]),"lon":float(el.attrib["lon"])}
        nodes[ident]=coords
        t=tags(el)
        if t.get("natural")=="tree":rows.append({"type":"node","id":ident,**coords,"tags":t})
    for el in root.findall("way"):
        t=tags(el)
        if not any(k in t for k in ("building","highway","landuse","leisure","amenity","natural","waterway")):continue
        refs=[int(nd.attrib["ref"]) for nd in el.findall("nd")]
        coords=[nodes[k] for k in refs] if all(k in nodes for k in refs) else []
        rows.append({"type":"way","id":int(el.attrib["id"]),"geometry":coords,"tags":t})
    for el in root.findall("relation"):
        rows.append({"type":"relation","id":int(el.attrib["id"]),"tags":tags(el)})
    result=parse({"elements":rows},bbox,require_snapshot=False)
    result["snapshot_utc"]=None
    result["snapshot_date_status"]="unknown_map_api_no_snapshot_timestamp"
    return result

def diagnostic(endpoint,e):
    response=getattr(e,"response",None)
    return {"endpoint":endpoint,"error":type(e).__name__,"http_status":response.status_code if response is not None else None}

def fetch(bbox):
    q=query(bbox);errors=[]
    for key in ("overpass_primary","overpass_secondary","osm_map"):
        try:
            if key=="osm_map":
                r=requests.get(P[key],params={"bbox":",".join(map(str,bbox))},timeout=int(P["osm_timeout_s"])+10)
                r.raise_for_status()
                result=parse_map_xml(r.content,bbox)
            else:
                r=requests.post(P[key],data={"data":q},timeout=int(P["osm_timeout_s"])+10)
                r.raise_for_status()
                result=parse(r.json(),bbox)
            result["endpoint"]=P[key];result["retrieved_utc"]=datetime.now(timezone.utc).isoformat()
            result["prior_errors"]=errors
            return result
        except (requests.RequestException,ValueError,KeyError,SyntaxError) as e:errors.append(diagnostic(P[key],e))
    return {"type":"FeatureCollection","features":[],"source":"OpenStreetMap","attribution":P["osm_attribution"],"status":"unavailable_not_absent","errors":errors}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--bbox",required=True,help="west,south,east,north public area only")
    p.add_argument("--public-area",action="store_true",help="Explicit consent to send this public bbox to Overpass")
    p.add_argument("--out",default="osm-context.geojson")
    a=p.parse_args()
    if not a.public_area:p.error("Explicit public-area confirmation required")
    report=fetch(tuple(map(float,a.bbox.split(","))))
    Path(a.out).write_text(json.dumps(report,ensure_ascii=False,allow_nan=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="features"},ensure_ascii=False))
    if report["status"]!="complementary_unverified":raise SystemExit(1)
if __name__=="__main__":main()
