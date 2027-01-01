"""Experimental rebuild of the FTW geometries with the original nearest-prefix algorithm.
It reads the official masters and never writes them; the result is a candidate to compare.
All cooperative identities, reference points and target areas come from the master.
No biomass, carbon, CO2, or satellite calculation is run.
"""
import argparse, base64, gzip, hashlib, json, math, os, re, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from itertools import combinations
from pyproj import CRS, Transformer
from shapely.geometry import shape
from shapely.ops import transform, unary_union
from ftw_parcels import db, query
from select_parcels import select
from optimize_ftw import optimize
from geometry_candidate import isolated

ROOT=Path(__file__).resolve().parents[1]
MASTER=ROOT/"engine/DeltaX-Master-Cooperatives.json"
PREVIOUS=ROOT/"engine/DeltaX-Master-Geometries.json"
SQL=ROOT/"engine/sql/023_ftw_selection.sql"
MASTER_URL="https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json"
def digest(raw): return hashlib.sha256(raw).hexdigest()
def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
def validate_master(rows):
    if not isinstance(rows,list) or not rows: raise ValueError("Invalid master")
    ids=[r["id"] for r in rows]
    if len(ids)!=len(set(ids)) or not all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",i) for i in ids):
        raise ValueError("Invalid or duplicate cooperative ID")
    return {r["id"]:r for r in rows}
def read_master():
    raw=MASTER.read_bytes()
    # Monitoring sites have an official geometry of their own and are not selected from FTW.
    rows=[r for r in json.loads(raw) if r.get("entity_type")!="monitoring_site"]
    geometry=json.loads(PREVIOUS.read_text(encoding="utf-8"))["cooperatives"]
    for row in rows:
        record=geometry.get(row["id"])
        if not record or not record.get("reference"):
            raise ValueError("Register authorized coordinates in geometry master first: "+row["id"])
        row["reference"]=record["reference"]
    return validate_master(rows),digest(raw)
def parameters(connection):
    connection.executescript(SQL.read_text())
    p=dict(connection.execute("SELECT code,value FROM ftw_selection_parameters"))
    if p["selection"]!="whole_fields_nearest_prefix_union" or p["area_target"]!="reported_area_ha" or p["reference"]!="reference" or p["area_method"]!="local WGS84 LAEA union":
        raise ValueError("Unexpected selection policy")
    return p
def config():
    with sqlite3.connect(":memory:") as c:return parameters(c)
def select_cooperative(row,p,lookup=query):
    point=row[p["reference"]]
    target=row[p["area_target"]]
    if not isinstance(target,(int,float)) or isinstance(target,bool) or not math.isfinite(target) or target<=0:raise ValueError("Invalid registered area")
    fc=select(point["lat"],point["lon"],target,int(p["source_year"]),tuple(map(float,p["radii_km"].split(","))),lookup=lookup,relative_tolerance=float(p["relative_tolerance"]),query_limit=int(p["query_limit"]),continue_outside_tolerance=True)
    fc["metadata"].update(scope=row["id"]+"-FTW-CANDIDATES",scope_type="candidate_fields_near_reference",ownership="unverified",scope_status="candidate_only")
    return fc

def area_and_validate(features,point,year):
    assert features and len({f["id"] for f in features})==len(features)
    projection=CRS.from_proj4(f"+proj=laea +lat_0={point['lat']} +lon_0={point['lon']} +datum=WGS84 +units=m")
    project=Transformer.from_crs("EPSG:4326",projection,always_xy=True).transform
    polygons=[]
    for f in features:
        g=shape(f["geometry"])
        assert g.geom_type in ("Polygon","MultiPolygon") and g.is_valid and not g.is_empty
        w,s,e,n=g.bounds
        assert -180<=w<=e<=180 and -90<=s<=n<=90
        assert f["properties"]["source"]=="FTW" and f["properties"]["year"]==year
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


def extract(group,groups,out):
    master,sha=read_master();p=config();year=int(p["source_year"]);tolerance=float(p["relative_tolerance"])
    old=json.loads(PREVIOUS.read_text(encoding="utf-8"))["cooperatives"] if PREVIOUS.exists() else {}
    old_fc={}
    for k,v in old.items():
        if v.get("geometry_gzip"):
            raw=gzip.decompress(base64.b64decode(v["geometry_gzip"],validate=True))
            assert digest(raw)==v["sha256"]
            old_fc[k]=json.loads(raw)
    old_ids={k:{str(f["id"]) for f in fc["features"]} for k,fc in old_fc.items()}
    for ident in sorted(master)[group::groups]:
        row=master[ident];point=row.get(p["reference"]) or {};target=row.get(p["area_target"])
        result={"cooperative_id":ident,"master_sha256":sha,"status":"error","source":"FTW 2e","source_year":year,
            "target_ha":target,"reference":point,"geometry_gzip":None,"sha256":None,"parcel_count":0,"union_area_ha":None,
            "difference_ha":None,"within_tolerance":False,"attempts":[]}
        try:
            previous=old.get(ident,{})
            compatible=(ident in old_fc and previous.get("status")=="validated" and previous.get("target_ha")==target
                        and previous.get("reference",{}).get("lat")==point.get("lat") and previous.get("reference",{}).get("lon")==point.get("lon")
                        and previous.get("source_year")==year)
            if compatible and abs(previous["union_area_ha"]-target)<=target*tolerance:
                # Preserve exact previous GeoJSON bytes for the 11 compliant records.
                result=dict(previous)
                result.update(master_sha256=sha,optimization_status="preserved_within_tolerance")
                (out/"geojson").mkdir(parents=True,exist_ok=True)
                (out/"geojson"/(ident+".geojson")).write_bytes(gzip.decompress(base64.b64decode(result["geometry_gzip"])))
                dump(out/"records"/(ident+".json"),result)
                print("FTW",ident,"preserved",target,result["union_area_ha"],flush=True)
                continue
            conn=db()
            try:
                def lookup(bounds,year,limit):return query(bounds,year=year,limit=limit,connection=conn)
                fc=old_fc[ident] if compatible else select_cooperative(row,p,lookup)
                if fc["features"] and abs(area_and_validate(fc["features"],point,year)-target)>target*tolerance:
                    reserved=set().union(*(ids for k,ids in old_ids.items() if k!=ident))
                    fc=optimize(point["lat"],point["lon"],target,year,tuple(map(float,p["radii_km"].split(","))),
                        tolerance,int(p["query_limit"]),lookup,fc,reserved,
                        units=int(p["optimizer_area_units"]),passes=int(p["optimizer_overlap_passes"]))
                result["optimization_status"]="evaluated" if "optimization_history" in fc["metadata"] else "initial_selection"
            finally:conn.close()
            result["attempts"]=fc["metadata"]["search_history"]+fc["metadata"].get("optimization_history",[])
            result["optimization_stop_reason"]=fc["metadata"].get("optimization_stop_reason")
            result["optimization_improved"]=fc["metadata"].get("optimization_improved",False)
            result["selected_radius_km"]=fc["metadata"]["selected_radius_km"]
            result["stop_reason"]=fc["metadata"]["stop_reason"]
            if fc["metadata"]["search_truncated"]:raise ValueError("FTW query truncated")
            if not fc["features"]:raise ValueError("No candidate fields recovered")
            area=area_and_validate(fc["features"],point,year)
            diff=area-target
            within=abs(diff)<=target*tolerance
            raw=json.dumps(fc,allow_nan=False).encode()
            zipped=base64.b64encode(gzip.compress(raw,mtime=0)).decode()
            assert gzip.decompress(base64.b64decode(zipped,validate=True))==raw
            if ident in old and old[ident].get("geometry_gzip"):
                result["comparison"]=compare(fc,old[ident])
            result.update(status="validated",geometry_gzip=zipped,sha256=digest(raw),parcel_count=len(fc["features"]),
                          union_area_ha=area,difference_ha=round(diff,6),within_tolerance=within,
                          relative_difference_pct=round(100*diff/target,6))
            (out/"geojson").mkdir(parents=True,exist_ok=True)
            (out/"geojson"/(ident+".geojson")).write_bytes(raw)
        except Exception as e:  # The record keeps the cause; consolidation reports it and the comparison fails.
            result["error"]=type(e).__name__+": "+str(e)
        dump(out/"records"/(ident+".json"),result)
        print("FTW",ident,result["status"],"target",target,"area",result["union_area_ha"],"within",result["within_tolerance"],result.get("error",""),flush=True)

def consolidate(indir,out):
    master,sha=read_master();p=config();year=int(p["source_year"]);tolerance=float(p["relative_tolerance"])
    records={};parcels={};out.mkdir(parents=True,exist_ok=True)
    run=os.environ.get("GITHUB_RUN_ID","local")+"-"+os.environ.get("GITHUB_RUN_ATTEMPT","1")
    url=f"https://github.com/{os.environ.get('GITHUB_REPOSITORY','CarlosVargasM/DeltaX-MRV')}/actions/runs/{os.environ.get('GITHUB_RUN_ID','local')}"
    started=datetime.now(timezone.utc).isoformat()
    for ident,row in sorted(master.items()):
        path=indir/"records"/(ident+".json")
        if not path.exists():
            records[ident]={"cooperative_id":ident,"target_ha":row.get(p["area_target"]),"reference":row.get(p["reference"],{}),"status":"error","error":"Extraction job did not produce record","geometry_gzip":None,"sha256":None,"parcel_count":0,"union_area_ha":None,"within_tolerance":False,"attempts":[]}
            continue
        r=json.loads(path.read_text());assert r["cooperative_id"]==ident and r["master_sha256"]==sha
        if r["status"]=="validated":
            raw=gzip.decompress(base64.b64decode(r["geometry_gzip"],validate=True))
            assert digest(raw)==r["sha256"] and raw==(indir/"geojson"/(ident+".geojson")).read_bytes()
            fc=json.loads(raw);assert len(fc["features"])==r["parcel_count"]
            assert area_and_validate(fc["features"],row[p["reference"]],year)==r["union_area_ha"]
            assert r["target_ha"]==row[p["area_target"]]
            assert r["within_tolerance"]==(abs(r["union_area_ha"]-r["target_ha"])<=r["target_ha"]*tolerance)
            parcels[ident]={f["id"] for f in fc["features"]}
        records[ident]=r
    overlaps=[{"cooperatives":[a,b],"shared_parcels":len(parcels[a]&parcels[b])} for a,b in combinations(parcels,2) if parcels[a]&parcels[b]]
    n=sum(r["status"]=="validated" for r in records.values());matched=sum(r["within_tolerance"] for r in records.values())
    result={"master_url":MASTER_URL,"master_sha256":sha,"source":"FTW 2e","source_year":year,
      "scope":"candidate agricultural fields, not cooperative ownership or boundary",
      "run_url":url,"validated":n,"within_tolerance":matched,"total":len(master),"parameters":p,
      "shared_parcel_pairs":overlaps,"cooperatives":records}
    # The sites and the owner's approval are not part of the FTW extraction. An approval stays
    # valid only for the territories whose polygon did not change (scope_approvals checks the digest).
    published=json.loads(PREVIOUS.read_text(encoding="utf-8")) if PREVIOUS.exists() else {}
    if "additional_sites" in published:result["additional_sites"]=published["additional_sites"]
    approved=published.get("cooperatives",{})
    for ident,record in records.items():
        approval=approved.get(ident,{}).get("scope_approval")
        if approval and approval.get("geometry_sha256")==record.get("sha256"):record["scope_approval"]=approval
    if "scope_approval" in published and all("scope_approval" in r for r in records.values()):
        result["scope_approval"]=published["scope_approval"]
    dump(out/"DeltaX-Master-Geometries.json",result)
    report=[{"id":k,**{f:r.get(f) for f in ("status","target_ha","parcel_count","union_area_ha","difference_ha","relative_difference_pct","within_tolerance","sha256","error","comparison","attempts","optimization_status","optimization_stop_reason","optimization_improved")}} for k,r in records.items()]
    dump(out/"validation.json",{"run":run,"master_sha256":sha,"parameters":p,"validated":n,"within_tolerance":matched,"total":len(master),"shared_parcel_pairs":overlaps,"rows":report})
    with sqlite3.connect(out/"ftw-geometry-run.sqlite") as c:
        c.execute("PRAGMA foreign_keys=ON");parameters(c)
        c.execute("INSERT INTO ftw_geometry_runs VALUES (?,?,?,?,?,?)",(run,sha,started,json.dumps(p),os.environ.get("GITHUB_SHA","local"),url))
        for k,r in records.items():
            point=r.get("reference") or {}
            c.execute("INSERT INTO ftw_geometry_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(run,k,r.get("target_ha"),point.get("lat"),point.get("lon"),r.get("union_area_ha"),r.get("difference_ha"),int(r["within_tolerance"]),r["parcel_count"],r.get("sha256"),r["status"],json.dumps(r.get("attempts",[])),r.get("error")))
        assert c.execute("SELECT count(*) FROM ftw_geometry_results").fetchone()[0]==len(master)
    print("FTW_TOTAL",n,len(master),"WITHIN_TOLERANCE",matched,flush=True)
    for r in report: print("FTW_RESULT",json.dumps({k:v for k,v in r.items() if k not in ("comparison","attempts")},ensure_ascii=False),flush=True)
    print("FTW_SHARED",json.dumps(overlaps),flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("mode",choices=["extract","consolidate"]);parser.add_argument("--group",type=int,default=0);parser.add_argument("--groups",type=int,default=6);parser.add_argument("--input",default="extracted");parser.add_argument("--output",default="results")
    a=parser.parse_args();output=isolated(a.output)
    if a.mode=="extract":extract(a.group,a.groups,output)
    else:consolidate(Path(a.input),output)
