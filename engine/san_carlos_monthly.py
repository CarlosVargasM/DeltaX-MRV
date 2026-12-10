"""Monthly own-model calculation on the authorized FTW candidate union.
Independent from PILOT-10HA; no attribution of land ownership."""
import argparse,calendar,csv,hashlib,json,math,sqlite3
from datetime import date,datetime,timezone
from pathlib import Path
import numpy as np
from shapely.geometry import shape,mapping,GeometryCollection
from shapely.ops import transform, unary_union
from pyproj import Transformer
from rasterio.warp import transform_geom
from parameters import initialize
from formula_inputs import config,estimate
from formula_engine import calculate
from sentinel_ndvi import discover
from sentinel_indices import process,SPECS
from parcel_indices import clusters
from pilot10_formula_execution import read_grid,cell
from missing_data import policy

ROOT=Path(__file__).resolve().parent
def dump(path,obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def setup():
    db=sqlite3.connect(":memory:");initialize(db);policy()
    for n in ("057_pilot10_monthly.sql","058_san_carlos_ftw_scope.sql"):
        db.executescript((ROOT/"sql"/n).read_text())
    p=dict(db.execute("SELECT parameter,value FROM san_carlos_candidate_scope"))
    q=dict(db.execute("SELECT parameter,value FROM pilot10_monthly_parameters"))
    cfg=config(db)
    if not cfg["approved"] or cfg["version"]!="2" or cfg["selected"]!=["NDVI"]:raise ValueError("Unexpected SQL056 configuration")
    return db,p,q,cfg
def groups(features):
    prior=GeometryCollection()
    for key,fs in clusters(features):
        g=unary_union([shape(f["geometry"]) for f in fs])
        remainder=g.difference(prior)
        prior=prior.union(g)
        if remainder.is_empty:continue
        if remainder.geom_type not in ("Polygon","MultiPolygon"):raise ValueError("Nonpolygon support")
        yield str(key),mapping(remainder)
def monthly(month,source,out,territory=None):
    db,p,q,cfg=setup();d=json.loads(Path(source).read_text())
    if territory is None:
        if len(d["features"])!=881 or d["metadata"]["scope"]!=p["scope"] or d["metadata"]["ownership"]!="unverified":raise ValueError("Scope mismatch")
    else:
        metadata = d.get("metadata", {})
        if not d.get("features") or metadata.get("scope") != territory["territory_id"]:
            raise ValueError("Scope mismatch")
        if sha(source) != territory["sha256"]:
            raise ValueError("Geometry digest mismatch")
        scope_type = territory.get("scope_type")
        if not territory.get("source_ref") or not territory.get("version"):
            raise ValueError("Scope provenance missing")
        if scope_type == "candidate_fields_near_reference":
            if (metadata.get("ownership") != "unverified"
                    or metadata.get("source") != "FTW 2e"
                    or metadata.get("scope_type") != scope_type):
                raise ValueError("Candidate scope provenance missing")
        elif scope_type != "documented_productive_territory":
            raise ValueError("Unsupported scope type")
        p = {**p, "scope": territory["territory_id"]}
    if not p["start_month"]<=month<=p["end_month"]:raise ValueError("Period mismatch")
    y,m=map(int,month.split("-"));start=date(y,m,1);end=date(y,m,calendar.monthrange(y,m)[1])
    cutoff=min(end,datetime.now(timezone.utc).date())
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    resultdb=sqlite3.connect(out/"pixels.sqlite")
    resultdb.execute("CREATE TABLE pixels (support TEXT PRIMARY KEY,area REAL NOT NULL,ndvi REAL NOT NULL,b REAL NOT NULL,c REAL NOT NULL,co2 REAL NOT NULL,scene TEXT NOT NULL,day TEXT NOT NULL)")
    evidence=[];alerts=[];areas=[]
    for key,aoi in groups(d["features"]):
        # All parcels are in UTM zone 16N; fixed projected area accounting.
        poly=shape(transform_geom("EPSG:4326","EPSG:32616",aoi))
        area=poly.area/10000;areas.append(area)
        r={"group":key,"area_ha":area,"status":"no_data","attempted":[]}
        evidence.append(r);failed=False
        try:
            items=discover(aoi,start.isoformat(),cutoff.isoformat(),limit=int(q["catalogue_limit"]))
            if len(items)>=int(q["catalogue_limit"]):raise ValueError("Catalogue truncated")
            for item in sorted(items,key=lambda x:x["properties"]["datetime"],reverse=True):
                folder=out/"groups"/key.replace(" ","").replace("(","").replace(")","").replace(",","_")
                scene=process(item,aoi,float(q["min_coverage"]),str(folder/"pixel-evidence"),reference_context=False)
                r["attempted"].append({"scene":scene["scene"],"datetime":scene["datetime"],"errors":scene["errors"],"indicators":scene["indicators"]})
                for n,v in scene["indicators"].items():
                    nr=v["negative_review"]
                    if nr["negative_alert"]:alerts.append({"month":month,"group":key,"scene":scene["scene"],"indicator":n,"percent":nr["negative_percent"]})
                candidate_scope = territory is not None and territory["scope_type"] == "candidate_fields_near_reference"
                audits = [v["pixel_audit"] for v in scene["indicators"].values()]
                if (candidate_scope and set(scene["indicators"]) == set(SPECS)
                        and all(audit["pixels_inside"] > 0 and audit["compared_pixels"] == 0
                                and audit["mask_mismatches"] == 0
                                and audit["calculation_mismatches"] == 0
                                and audit["mathematical_range_violations"] == 0 for audit in audits)
                        and all(error == "Pixel audit failed" for error in scene["errors"].values())):
                    # A scene with no valid support supplies no estimate; keep searching.
                    continue
                if scene["errors"] or set(scene["indicators"])!=set(SPECS) or any(v["pixel_audit"]["status"]!="passed" for v in scene["indicators"].values()):
                    failed=True;continue
                if not all(v["quality"]=="passes_coverage_screen" for v in scene["indicators"].values()):continue
                grid=read_grid(folder,scene,"NDVI")
                native_crs = str(grid["crs"]).upper()
                reproject_cell = None
                if native_crs != "EPSG:32616":
                    if not candidate_scope or native_crs != "EPSG:32615":
                        raise ValueError("Unexpected CRS; do not resample")
                    # Project cell boundaries for area accounting. The raster stays on its native grid.
                    reproject_cell = Transformer.from_crs(native_crs, "EPSG:32616", always_xy=True).transform
                tr=grid["tr"]
                valid=0.;count=0;invalid_model=0
                with resultdb:
                    for rr,cc in np.argwhere(grid["mask"] & np.isfinite(grid["array"]) & (grid["array"]>=0)):
                        rr=int(rr);cc=int(cc)
                        pixel = cell(grid, rr, cc)
                        if reproject_cell is not None:
                            pixel = transform(reproject_cell, pixel)
                        clip = pixel.intersection(poly)
                        ha = clip.area / 10000
                        if ha<=0:continue
                        ndvi=float(grid["array"][rr,cc]);v=estimate(db,{"NDVI":ndvi},ha,cfg)
                        if v["status"]!="calculated":
                            invalid_model+=1;continue
                        x,y=tr*(cc,rr)
                        # Stable absolute native coordinates, same disjoint group across all months.
                        support=f"{key}:{x:.6f}:{y:.6f}:{tr.a:.6f}:{tr.e:.6f}"
                        if reproject_cell is not None:
                            support += ":" + native_crs
                        resultdb.execute("INSERT INTO pixels VALUES (?,?,?,?,?,?,?,?)",(support,ha,ndvi,v["biomass_t"],v["carbon_t"],v["co2_t"],scene["scene"],scene["datetime"]))
                        valid+=ha;count+=1
                if valid>area+1e-6:raise ValueError("Area double count")
                r.update(status="calculated" if count else "no_data",scene=scene["scene"],day=scene["datetime"],valid_ha=valid,pixels=count,invalid_model_pixels=invalid_model,source_sha256=grid["sha256"])
                break
            else:
                if failed:r["status"]="processing_error"
        except Exception as ex:r.update(status="processing_error",error=str(ex))
        print(json.dumps({"month":month,"group":key,"status":r["status"],"valid_ha":r.get("valid_ha")}),flush=True)
    # Do not include partial rows from groups that failed after insertion.
    for r in evidence:
        if r["status"]=="processing_error":resultdb.execute("DELETE FROM pixels WHERE substr(support,1,?)=?",(len(r["group"])+1,r["group"]+":"))
    resultdb.commit()
    a,b,c,co2,count=resultdb.execute("SELECT SUM(area),SUM(b),SUM(c),SUM(co2),COUNT(*) FROM pixels").fetchone()
    resultdb.close()
    total=math.fsum(areas);errors=math.fsum(r["area_ha"] for r in evidence if r["status"]=="processing_error")
    if (a or 0)+errors>total+1e-5:raise ValueError("Area closure")
    result={"month":month,"partial":cutoff<end,"status":"calculated" if count else ("processing_error" if errors else "no_data"),
        "area_ha":total,"area_valid_ha":a or 0,"area_error_ha":errors,"area_missing_ha":max(0,total-(a or 0)-errors),
        "biomass_t":b,"carbon_t":c,"co2_t":co2,"pixels":count,"source_sha256":sha(source),"scope":p["scope"],
        "model":"SQL056 v2","configuration":cfg,"groups":evidence,"negative_alerts":alerts,"cutoff":cutoff.isoformat()}
    dump(out/"summary.json",result)
    print("SAN_CARLOS_MONTH "+json.dumps({k:v for k,v in result.items() if k!="groups"}),flush=True)

def aggregate(root, out, territory=None):
    db,p,q,cfg=setup()
    if territory is not None:
        p = {**p, "scope": territory["territory_id"], "target_area_ha": territory.get("area_ha"), "parcel_count": territory["parcel_count"]}
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    months=[p["start_month"]]+[f"2026-{m:02d}" for m in range(1,13)]
    rows=[];alerts=[];prev=None;expected_sha=territory["sha256"] if territory is not None else None
    for month in months:
        folder=root/f"san-carlos-month-{month}";path=folder/"summary.json"
        row={"month":month,"status":"processing_error","biomass_t":None,"carbon_t":None,"co2_t":None,"area_ha":None,"area_valid_ha":None,"area_missing_ha":None,"area_error_ha":None,"area_common_ha":None,"delta_biomass_t":None,"delta_co2_t":None,"delta_biomass_pct":None,"delta_co2_pct":None}
        if not path.exists():rows.append(row);prev=None;continue
        j=json.loads(path.read_text())
        if j["scope"]!=p["scope"] or j["configuration"]!=cfg:raise ValueError("Configuration mismatch")
        expected_sha=expected_sha or j["source_sha256"]
        if j["source_sha256"]!=expected_sha:raise ValueError("Source mismatch")
        row.update({k:v for k,v in j.items() if k not in ("groups","negative_alerts","configuration")})
        alerts.extend(j["negative_alerts"])
        if prev and (folder/"pixels.sqlite").exists():
            with sqlite3.connect(folder/"pixels.sqlite") as conn:
                conn.execute("ATTACH DATABASE ? AS prev",(str(prev),))
                a,b0,bt,c0,ct,diff=conn.execute("""SELECT SUM(x.area),SUM(x.b),SUM(y.b),SUM(x.co2),SUM(y.co2),MAX(abs(x.area-y.area))
                FROM prev.pixels x JOIN main.pixels y USING(support)""").fetchone()
                if a:
                    if diff>1e-8:raise ValueError("Common support area mismatch")
                    delta_b=calculate("DELTA-B",{"B_t":bt,"B_0":b0},db=db)["value"]
                    delta_c=calculate("DELTA-CO2",{"B_t":bt,"B_0":b0},db=db)["value"]
                    row.update(area_common_ha=a,delta_biomass_t=delta_b,delta_co2_t=delta_c,delta_biomass_pct=100*delta_b/b0 if b0 else None,delta_co2_pct=100*delta_c/c0 if c0 else None)
        prev=folder/"pixels.sqlite" if (folder/"pixels.sqlite").exists() else None
        rows.append(row)
    result={"scope":p["scope"],"ownership":"unverified","target_area_ha":float(p["target_area_ha"]) if p["target_area_ha"] is not None else None,"parcels":p.get("parcel_count",881),"model":"SQL056 v2","months":rows,"negative_alerts":alerts}
    dump(out/"results.json",result)
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with (out/"results.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    print("SAN_CARLOS_RESULTS "+json.dumps(result),flush=True)
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--month");a.add_argument("--source");a.add_argument("--root");a.add_argument("--out",required=True)
    args=a.parse_args()
    if args.month:monthly(args.month,args.source,args.out)
    else:aggregate(args.root,args.out)
