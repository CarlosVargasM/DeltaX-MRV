"""Recalculate monthly stocks from original B04/B08 evidence and vegetation screen.
No new coefficients, no extrapolation; exclusions are not zero biomass.
"""
import argparse,json,math,sqlite3,hashlib
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from parameters import initialize
from formula_inputs import config,estimate
from formula_engine import calculate
from pixel_audit import CONFIG

def audit_bands(z,entry):
    reflectance={}
    for k in ("red","nir"):
        r=entry["radiometry"][k]
        original=z["source_dn_"+k].astype("float64")
        expected=original*r["scale"]+r["offset"]
        if not np.array_equal(expected,z["reflectance_"+k],equal_nan=True):
            raise ValueError("Radiometric scale/offset mismatch: "+k)
        reflectance[k]=expected
    n,r=reflectance["nir"],reflectance["red"]
    den=n+r
    with np.errstate(divide="ignore",invalid="ignore"):
        ndvi=(n-r)/den
    good=np.isfinite(n)&np.isfinite(r)&(n>=0)&(r>=0)&(den>CONFIG["denominator_min"])&np.isfinite(ndvi)
    return ndvi,good

def complementary_cloud(scene,entry,z,rules,out):
    """Only retrieve missing context for the EXACT archived scene; never select new imagery."""
    import requests, rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import Resampling
    from affine import Affine
    from pyproj import Transformer,Proj
    from cloud_quality import config as cloud_config,masks
    from sentinel_ndvi import STAC,COLLECTION,physical
    meta=json.loads(z["metadata"].item())
    tr=Affine(*meta["affine"]);crs=rasterio.crs.CRS.from_string(meta["crs"])
    height,width=z["inside"].shape
    if not crs.is_projected or tr.a!=10 or tr.e!=-10 or tr.b or tr.d:
        raise ValueError("Unexpected native NDVI grid")
    url=STAC.rsplit("/",1)[0]+"/collections/"+COLLECTION+"/items/"+scene["scene"]
    response=requests.get(url,timeout=60);response.raise_for_status();item=response.json()
    if item["id"]!=scene["scene"] or item["properties"]["datetime"]!=scene["datetime"] or item["collection"]!=COLLECTION:
        raise ValueError("Archive scene identity mismatch")
    assets=item["assets"]
    for k in ("red","nir","scl"):
        if assets[k]["href"]!=entry["assets"][k]:raise ValueError("Archived source asset changed: "+k)
    key=rules["asset"]
    if key not in assets:raise ValueError("Official cloud probability not available for scene")
    p=cloud_config()
    halo=math.ceil((p["shadow_projection_distance"]+max(p["cloud_buffer"],p["shadow_buffer"],p["cirrus_buffer"]))/tr.a)+1
    t=tr*Affine.translation(-halo,-halo);w=width+2*halo;h=height+2*halo
    raster_meta={}
    def read(k):
        with rasterio.open(assets[k]["href"]) as src:
            if k==key and (not src.crs or not src.crs.is_projected or not all(math.isclose(abs(v),float(rules["native_resolution_m"])) for v in src.res)):
                raise ValueError("Unexpected cloud probability resolution")
            raster_meta[k]={"nodata":src.nodata,"mask_flags":[str(v) for v in src.mask_flag_enums[0]],"resolution":list(src.res)}
            options={}
            # CLDPRB 0 is a real probability. If the COG tags 0 as nodata,
            # separate the ambiguity using the same scene's SCL footprint.
            if k==key and src.nodata==0:options["src_nodata"]=-9999
            with WarpedVRT(src,crs=crs,transform=t,width=w,height=h,dtype="float32",nodata=float("nan"),resampling=Resampling.nearest,**options) as vrt:
                return vrt.read(1,masked=True).astype("float64").filled(np.nan)
    with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        prob=read(key);scl=read("scl");nir=physical(read("nir"),assets["nir"])
    sl=np.s_[halo:halo+height,halo:halo+width]
    # Reuse original B08 and SCL inside the saved window, verify that halo source matches.
    if not np.array_equal(nir[sl],z["reflectance_nir"],equal_nan=True) or not np.array_equal(scl[sl],z["scl"],equal_nan=True):
        raise ValueError("Supplemental halo does not reproduce archived NIR/SCL")
    nir[sl]=z["reflectance_nir"];scl[sl]=z["scl"]
    x,y=tr*(width/2,height/2)
    lon,lat=Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform(x,y)
    az=item["properties"].get("view:sun_azimuth")
    if az is None:raise ValueError("Missing solar azimuth")
    az=float(az)-Proj(crs).get_factors(lon,lat).meridian_convergence
    # Cloud probability coverage is defined by valid same-scene SCL, not NIR sign.
    # Dark NIR is only relevant to the shadow test, not cloud source availability.
    prob=np.where(np.isin(scl,range(1,12))&np.isfinite(prob)&(prob>=0)&(prob<=100),prob,np.nan)
    from cloud_quality import dilate,projected_shadow
    known=np.isfinite(prob)&np.isin(scl,range(1,12))
    land=np.isin(scl,[4,5])
    clouds=known&(prob>p["cloud_probability"])
    residual=clouds&land
    edge=dilate(residual,p["cloud_buffer"],tr.a)&land&~residual
    cirrus=dilate(scl==10,p["cirrus_buffer"],tr.a)&land
    projected=projected_shadow(clouds|np.isin(scl,[8,9,10]),az,p["shadow_projection_distance"],tr.a)
    shadow=projected&known&land&np.isfinite(nir)&(nir>=0)&(nir<p["nir_dark_reflectance"])&~clouds
    shadow_edge=dilate(shadow,p["shadow_buffer"],tr.a)&land
    # A missing NIR on water outside the pilot does not invalidate cloud context.
    # Unknown cloud source within the required halo still excludes observations.
    radius=p["shadow_projection_distance"]+max(p["cloud_buffer"],p["shadow_buffer"],p["cirrus_buffer"])
    unknown=dilate(~known,radius,tr.a)
    missing_shadow=projected&land&(~np.isfinite(nir)|(nir<0))
    missing_shadow=dilate(missing_shadow,p["shadow_buffer"],tr.a)&land
    valid=land&known&~unknown&~residual&~edge&~cirrus&~shadow_edge&~missing_shadow
    flags={"valid":valid,"EXC-11":residual,"EXC-12":edge|cirrus,"EXC-13":shadow_edge,"not_evaluated":land&(~known|unknown|missing_shadow)}
    diagnostics={"raster_metadata":raster_meta,"halo_pixels":int(known.size),"known_cloud_pixels":int(known.sum()),"zero_probability_pixels":int((prob==0).sum()),"invalid_nir_pixels":int((~np.isfinite(nir)|(nir<0)).sum()),"unknown_cloud_context_pixels":int(unknown.sum())}
    print("CLOUD_CONTEXT "+json.dumps({"scene":scene["scene"],**diagnostics}),flush=True)
    cropped={k:v[sl] for k,v in flags.items()}
    target=out/(scene["scene"]+"-cloud-context.npz")
    np.savez_compressed(target,probability=prob,scl=scl,nir=nir,**{k.replace("-","_"):v for k,v in flags.items()})
    return cropped,{"source":rules["source"],"scene":scene["scene"],"cloud_asset":assets[key]["href"],"halo_m":halo*tr.a,
        "parameters":p,"diagnostics":diagnostics,"solar_grid_azimuth":az,"evidence":target.name,"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
        "counts":{k:int((z["inside"]&v).sum()) for k,v in cropped.items()},"status":"applied_same_scene_not_independently_calibrated"}

def main():
    p=argparse.ArgumentParser();p.add_argument("--monthly",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    root=Path(a.monthly);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    source=json.loads((root/"spectral-territorial-report.json").read_text())
    monthly=json.loads((root/"pilot10-monthly-results.json").read_text())
    original=sqlite3.connect(root/"pilot10-monthly.sqlite");original.row_factory=sqlite3.Row
    db=sqlite3.connect(":memory:");initialize(db)
    db.executescript((Path(__file__).parent/"sql/061_ndvi_correction.sql").read_text())
    rules=dict(db.execute("SELECT parameter,value FROM ndvi_correction_rules"))
    db.executescript((Path(__file__).parent/"sql/062_ndvi_cloud_source.sql").read_text())
    cloud_rules=dict(db.execute("SELECT parameter,value FROM ndvi_cloud_source_rules"))
    cfg=config(db)
    if cfg["selected"]!=["NDVI"]:raise ValueError("Unexpected model")
    scenes={s["datetime"][:7]:s for s in source["results"]}
    runs={r["observation_datetime"][:7]:dict(r) for r in original.execute("SELECT * FROM biomass_runs")}
    output=[];previous={};prev_month=None
    evidence=sqlite3.connect(out/"ndvi-corrected-pixels.sqlite")
    evidence.execute("CREATE TABLE pixels(month TEXT,support TEXT,row INTEGER,col INTEGER,area REAL,scl INTEGER,ndvi REAL,status TEXT,biomass REAL,carbon REAL,co2 REAL,PRIMARY KEY(month,support))")
    for baseline in monthly["months"]:
        m=baseline["month"];row={"month":m,"status":"no_data","biomass_t":None,"carbon_t":None,"co2_t":None,"delta_biomass_t":None,"delta_co2_t":None,"common_area_ha":None,"original_co2_t":baseline["co2_t"]}
        current={};output.append(row)
        if m not in runs or m not in scenes:
            previous={};prev_month=m;continue
        scene=scenes[m];entry=scene["indicators"]["NDVI"];proof=entry["pixel_audit"];file=root/"pixel-evidence"/proof["file"]
        if hashlib.sha256(file.read_bytes()).hexdigest()!=proof["sha256"]:raise ValueError("Evidence hash mismatch")
        with np.load(file,allow_pickle=False) as z:
            ndvi,good=audit_bands(z,entry);scl=z["scl"];inside=z["inside"];saved=z["actual"];cloud=z["cloud_valid"] if "cloud_valid" in z.files else None
            old_mask=inside&np.isin(scl,[4,5])&good
            if cloud is not None:old_mask &= cloud
            mismatch=int(np.count_nonzero(np.isfinite(saved)!=old_mask))
            errors=int(np.count_nonzero(old_mask & (np.abs(saved-ndvi)>CONFIG["recalculation_tolerance"])))
            if mismatch or errors:raise ValueError("NDVI original evidence discrepancy")
            try:
                q,cloud_report=complementary_cloud(scene,entry,z,cloud_rules,out)
            except Exception as exc:
                row.update(status="processing_error",scene=scene["scene"],error=str(exc),additional_cloud_mask_available=False)
                previous={};prev_month=m
                print("CLOUD_FILTER_ERROR "+json.dumps(row),flush=True)
                continue
            # Filter before operational NDVI evaluation; unmasked calculation above is evidence audit only.
            eligible=inside&(scl==int(rules["eligible_scl"]))&good&q["valid"]
            if cloud is not None:eligible &= cloud
            operational=np.full(inside.shape,np.nan)
            n=z["reflectance_nir"];red=z["reflectance_red"]
            operational[eligible]=((n[eligible]-red[eligible])/(n[eligible]+red[eligible])).astype(np.float32)
            areas=defaultdict(float);counts=Counter()
            for r in original.execute("SELECT * FROM biomass_pixel_results WHERE run_id=?",(runs[m]["run_id"],)):
                y,x=r["row_index"],r["col_index"];ha=r["area_ha"];support=r["support_id"];cls=int(scl[y,x]) if np.isfinite(scl[y,x]) else None
                value=float(operational[y,x]) if np.isfinite(operational[y,x]) else None
                if not inside[y,x]:status="boundary_unobserved"
                elif cls in map(int,rules["cloud_scl"].split(",")):status="cloud"
                elif cls in map(int,rules["shadow_scl"].split(",")):status="shadow"
                elif cls==int(rules["water_scl"]):status="water"
                elif cloud is not None and not cloud[y,x]:status="additional_cloud_quality"
                elif cls==int(rules["nonvegetated_scl"]):status="nonvegetated_candidate_excluded"
                elif cls!=int(rules["eligible_scl"]):status="other_unavailable"
                elif q["EXC-11"][y,x]:status="residual_cloud"
                elif q["EXC-12"][y,x]:status="cloud_or_cirrus_edge"
                elif q["EXC-13"][y,x]:status="projected_shadow"
                elif q["not_evaluated"][y,x]:status="cloud_context_unavailable"
                elif not q["valid"][y,x]:status="additional_cloud_quality"
                elif value is None:status="invalid_reflectance"
                elif value<CONFIG["calculation_minimum"]:status="excluded_negative"
                else:status="eligible"
                v={}
                if status=="eligible":
                    v=estimate(db,{"NDVI":value},ha,cfg);status=v["status"]
                    if status=="calculated":current[support]=(ha,v["biomass_t"],v["carbon_t"],v["co2_t"])
                areas[status]+=ha;counts[status]+=1
                evidence.execute("INSERT INTO pixels VALUES (?,?,?,?,?,?,?,?,?,?,?)",(m,support,y,x,ha,cls,value,status,v.get("biomass_t"),v.get("carbon_t"),v.get("co2_t")))
            row.update(scene=scene["scene"],radiometric_mismatches=mismatch,ndvi_mismatches=errors,additional_cloud_mask_available=True,cloud_filters=cloud_report,area_by_status=dict(areas),pixels_by_status=dict(counts),area_total_ha=sum(areas.values()),area_valid_ha=areas.get("calculated",0),infrastructure_specific_verification="not_available")
            if not math.isclose(sum(areas.values()),baseline["area_valid_ha"]+baseline["area_missing_ha"],abs_tol=1e-7):raise ValueError("Area closure failed")
            if current:
                row.update(status="calculated",biomass_t=math.fsum(v[1] for v in current.values()),carbon_t=math.fsum(v[2] for v in current.values()),co2_t=math.fsum(v[3] for v in current.values()))
                row["stock_difference_vs_original_t"]=row["co2_t"]-baseline["co2_t"]
            common=current.keys()&previous.keys()
            if common:
                if any(not math.isclose(current[k][0],previous[k][0],abs_tol=1e-8) for k in common):raise ValueError("Common area mismatch")
                row["common_area_ha"]=math.fsum(current[k][0] for k in common)
                row["delta_biomass_t"]=calculate("DELTA-B",{"B_t":math.fsum(current[k][1] for k in common),"B_0":math.fsum(previous[k][1] for k in common)},db=db)["value"]
                row["delta_co2_t"]=calculate("DELTA-CO2-STOCK",{"CO2_t":math.fsum(current[k][3] for k in common),"CO2_0":math.fsum(previous[k][3] for k in common)},db=db)["value"]
        previous=current;prev_month=m
    evidence.commit();evidence.close()
    result={"pilot":"PILOT-10HA","model":cfg,"months":output,"note":"Same archived B04/B08, SCL and official same-scene probability plus halo. No replacement scenes. Sen2Cor thresholds not independently calibrated. Specific roads/roofs and seasonal adjustment remain unverified. No zero substitution."}
    (out/"ndvi-corrected-results.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("NDVI_CORRECTED "+json.dumps(result,allow_nan=False),flush=True)
    if any(r["status"]=="processing_error" for r in output):raise SystemExit("Incomplete cloud source processing; evidence retained")
if __name__=="__main__":main()
