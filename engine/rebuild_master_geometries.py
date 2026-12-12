"""Re-run original FTW scope extraction only; no carbon or satellite calculations."""
import argparse
import base64
import gzip
import hashlib
import json
import os
import sqlite3
from pathlib import Path

from pyproj import CRS, Transformer
from shapely.geometry import Point, Polygon, mapping, shape
from shapely.ops import transform, unary_union
from shapely.validation import make_valid
import h3
from ftw_parcels import db, query
from select_parcels import select

YEAR=2025
RESOLUTION=10
ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"engine/DeltaX-Master-Cooperatives.json"
MASTER_URL="https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json"
IDS=[f"SV-{i:02d}" for i in range(1,26)]
def digest(raw): return hashlib.sha256(raw).hexdigest()
def read_master():
    raw=MASTER.read_bytes()
    rows=json.loads(raw)
    assert len(rows)==25 and {r["id"] for r in rows}==set(IDS)
    return {r["id"]:r for r in rows},digest(raw)
def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
def retrieve(cooperative,radius_m,connection):
    # Original cooperative-parcel-maps and retry procedures; same parameters and H3 acceptance.
    point=cooperative["reference"]
    lat,lon=point["lat"],point["lon"]
    local=CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
    to_local=Transformer.from_crs("EPSG:4326",local,always_xy=True)
    to_geo=Transformer.from_crs(local,"EPSG:4326",always_xy=True)
    bounds=to_geo.transform_bounds(-radius_m,-radius_m,radius_m,radius_m)
    catalogue=query(bounds,year=YEAR,limit=10000,connection=connection)
    if catalogue["metadata"]["truncated"]: raise ValueError("FTW query truncated")
    parcels,cells=[],[]
    search=Point(0,0).buffer(radius_m)
    for feature in catalogue["features"]:
        field=shape(feature["geometry"])
        if not transform(to_local.transform,field).intersects(search):continue
        parcels.append(feature)
        components=[field] if field.geom_type=="Polygon" else list(field.geoms)
        indexes=set()
        for component in components:
            geometry=h3.geo_to_h3shape(mapping(component))
            indexes.update(h3.h3shape_to_cells_experimental(geometry,RESOLUTION,contain="overlap"))
        for index in sorted(indexes):
            hexagon=Polygon([(x,y) for y,x in h3.cell_to_boundary(index)])
            clipped=make_valid(field.intersection(hexagon))
            polygons=list(clipped.geoms) if hasattr(clipped,"geoms") else [clipped]
            for polygon in polygons:
                if polygon.geom_type!="Polygon" or polygon.is_empty or polygon.area<=0:continue
                assert polygon.difference(field).area<1e-15
                cells.append({"type":"Feature","geometry":mapping(polygon),"properties":{"parcel_id":feature["id"],"h3":index}})
    return {"cooperative_id":cooperative["id"],"reference":point,"scope":"candidate_fields_near_reference",
            "radius_m":radius_m,"year":YEAR,"resolution":RESOLUTION,"source":catalogue["metadata"],
            "status":"ok" if parcels and cells else "no_candidates" if not parcels else "error","parcels":parcels,"hex":cells}

def area_and_validate(features,point):
    assert features and len({f["id"] for f in features})==len(features)
    projection=CRS.from_proj4(f"+proj=laea +lat_0={point['lat']} +lon_0={point['lon']} +datum=WGS84 +units=m")
    project=Transformer.from_crs("EPSG:4326",projection,always_xy=True).transform
    polygons=[]
    for f in features:
        g=shape(f["geometry"])
        assert g.geom_type in ("Polygon","MultiPolygon") and g.is_valid and not g.is_empty
        w,s,e,n=g.bounds
        assert -180<=w<=e<=180 and -90<=s<=n<=90
        assert f["properties"]["source"]=="FTW" and f["properties"]["year"]==YEAR
        polygons.append(transform(project,g))
    union=unary_union(polygons)
    assert union.is_valid and union.area>0
    return round(union.area/10000,6)

def compare(current,old_record):
    raw=gzip.decompress(base64.b64decode(old_record["geometry_gzip"],validate=True))
    assert digest(raw)==old_record["sha256"]
    old=json.loads(raw)
    a={str(f["id"]):f for f in old["features"]}
    b={str(f["id"]):f for f in current["features"]}
    common=set(a)&set(b)
    same=sum(shape(a[k]["geometry"]).equals(shape(b[k]["geometry"])) for k in common)
    return {"previous_sha256":old_record["sha256"],"previous_parcels":len(a),"new_parcels":len(b),
      "same_ids":len(common),"same_geometries":same,"removed_ids":sorted(set(a)-set(b)),
      "added_ids":sorted(set(b)-set(a)),"identical_geometries":len(a)==len(b)==same,
      "previous_scope":old["metadata"]["scope"]}

def extract(group,groups,original_dir,old_scopes,baseline,out):
    master,master_sha=read_master()
    old=json.loads(Path(old_scopes).read_text())
    for ident in IDS[group::groups]:
        r=master[ident];point=r["reference"];result={"cooperative_id":ident,"master_sha256":master_sha,"status":"error",
            "source":"FTW 2e","source_year":YEAR,"geometry_gzip":None,"sha256":None,"parcel_count":0,"union_area_ha":None}
        attempts=[]
        try:
            if ident=="SV-05":
                conn=sqlite3.connect(":memory:")
                conn.executescript((Path(original_dir)/"engine/sql/058_san_carlos_ftw_scope.sql").read_text())
                p=dict(conn.execute("SELECT parameter,value FROM san_carlos_candidate_scope"));conn.close()
                assert float(p["latitude"])==point["lat"] and float(p["longitude"])==point["lon"]
                prior=json.loads(Path(baseline).read_text())
                assert len(prior["features"])==247 and abs(prior["metadata"]["union_area_ha"]-199.2949)<0.0001
                fc=select(point["lat"],point["lon"],float(p["target_area_ha"]),int(p["year"]),tuple(map(int,p["radii_km"].split(","))))
                ids={str(f["id"]) for f in fc["features"]};previous={str(f["id"]) for f in prior["features"]}
                fc["metadata"].update(baseline_retained=len(ids&previous),baseline_missing=sorted(previous-ids),
                  scope=p["scope"],ownership="unverified",scope_status="candidate_only")
                attempts=fc["metadata"]["search_history"]
                result["san_carlos_original_target_ha"]=float(p["target_area_ha"])
                result["san_carlos_target_reached_within_one_percent"]=fc["metadata"]["within_one_percent"]
                if fc["metadata"]["search_truncated"]:raise ValueError("FTW query truncated")
                if not fc["features"]:raise ValueError("No candidate fields recovered")
            else:
                connection=db()
                try:
                    for radius in (2000,5000,10000,20000):
                        layer=retrieve(r,radius,connection)
                        attempts.append({"radius_m":radius,"status":layer["status"],"parcels":len(layer["parcels"]),"h3_cells":len(layer["hex"])})
                        if layer["status"]!="no_candidates":break
                finally:connection.close()
                if layer["status"]!="ok":raise ValueError("Original scope result: "+layer["status"])
                fc={"type":"FeatureCollection","features":layer["parcels"],"metadata":{"source":"FTW 2e",
                    "scope":ident+"-FTW-CANDIDATES","scope_type":"candidate_fields_near_reference",
                    "ownership":"unverified","reference":layer["reference"],"radius_m":layer["radius_m"],"source_year":layer["year"]}}
                result["radius_m"]=layer["radius_m"]
                result["source_partitions"]=layer["source"]["partitions"]
            area=area_and_validate(fc["features"],point)
            raw=json.dumps(fc,allow_nan=False).encode()
            zipped=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
            assert gzip.decompress(base64.b64decode(zipped,validate=True))==raw
            if ident in old:
                result["comparison"]=compare(fc,old[ident])
                result["comparison"]["identical_bytes"]=digest(raw)==old[ident]["sha256"]
            result.update(status="validated",geometry_gzip=zipped,sha256=digest(raw),parcel_count=len(fc["features"]),union_area_ha=area)
            (out/"geojson").mkdir(parents=True,exist_ok=True)
            (out/"geojson"/(ident+".geojson")).write_bytes(raw)
        except Exception as e:
            result["error"]=type(e).__name__+": "+str(e)
            if ident in old:result["previous_geometry_preserved_in_earthengine"]=True
        result["attempts"]=attempts
        dump(out/"records"/(ident+".json"),result)
        print("FTW",ident,result["status"],result["parcel_count"],result["union_area_ha"],result.get("error",""),flush=True)

def consolidate(indir,out):
    master,sha=read_master()
    records={}
    for ident in IDS:
        path=indir/"records"/(ident+".json")
        if not path.exists():
            records[ident]={"cooperative_id":ident,"status":"error","error":"Extraction job did not produce record","geometry_gzip":None,"sha256":None,"parcel_count":0,"union_area_ha":None}
            continue
        r=json.loads(path.read_text());assert r["cooperative_id"]==ident and r["master_sha256"]==sha
        if r["status"]=="validated":
            raw=gzip.decompress(base64.b64decode(r["geometry_gzip"],validate=True))
            assert digest(raw)==r["sha256"] and raw==(indir/"geojson"/(ident+".geojson")).read_bytes()
            fc=json.loads(raw)
            assert len(fc["features"])==r["parcel_count"]
            assert area_and_validate(fc["features"],master[ident]["reference"])==r["union_area_ha"]
        records[ident]=r
    n=sum(r["status"]=="validated" for r in records.values())
    result={"master_url":MASTER_URL,"master_sha256":sha,"source":"FTW 2e","source_year":YEAR,
      "scope":"candidate agricultural fields, not cooperative ownership or boundary",
      "run_url":f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}",
      "validated":n,"total":25,"cooperatives":records}
    dump(out/"DeltaX-Master-Geometries.json",result)
    report=[{"id":k,**{f:r.get(f) for f in ("status","parcel_count","union_area_ha","radius_m","sha256","error","comparison","attempts")}} for k,r in records.items()]
    dump(out/"validation.json",report)
    print("FTW_TOTAL",n,25,flush=True)
    for r in report:print("FTW_RESULT",json.dumps(r,ensure_ascii=False),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["extract","consolidate"]);p.add_argument("--group",type=int,default=0);p.add_argument("--groups",type=int,default=6)
    p.add_argument("--original-dir",default="original");p.add_argument("--old-scopes",default="earthengine/pilots/gee-cooperative-scopes.json");p.add_argument("--baseline",default="baseline/selected-parcels.geojson");p.add_argument("--input",default="extracted");p.add_argument("--output",default="results")
    a=p.parse_args()
    if a.mode=="extract":extract(a.group,a.groups,a.original_dir,a.old_scopes,a.baseline,Path(a.output))
    else:consolidate(Path(a.input),Path(a.output))
