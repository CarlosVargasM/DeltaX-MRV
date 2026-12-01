"""Evidence-separated vegetation typology; never verifies species or biomass from proxy classes."""
from collections import Counter
import numpy as np
from parameters import load
D=load()
P={r["parameter"]:r["value"] for r in D["vegetation_type_parameters"]}
RULES={r["vegetation_type"]:r for r in D["vegetation_type_rules"]}
MAP={(r["source"],r["source_class"]):r["vegetation_type"] for r in D["vegetation_reference_classes"]}
def source_type(source,value):
    return MAP.get((source,int(value))) if np.isfinite(value) and float(value).is_integer() else None

def candidate(scl,blocked=False,wc=None,io=None,io_year=None,observation_year=None):
    # Future annual products must never be used in historical observations.
    a=source_type("WC",wc) if wc is not None and observation_year is not None and int(P["worldcover_year"])<observation_year else None
    b=source_type("IO",io) if io is not None and io_year is not None and observation_year is not None and io_year<observation_year else None
    refs={k:v for k,v in (("WC",a),("IO",b)) if v is not None}
    if blocked or not np.isfinite(scl) or scl not in (4,5,6,7,11):
        return "unavailable",refs
    if scl in (6,11):return "nonvegetation_candidate",refs
    if scl==7:return "vegetation_unresolved",refs
    usable={v for v in refs.values() if v!="unavailable"}
    # Rangeland is broad, compatible with grass or shrubs but not a finer diagnosis.
    if "rangeland_unspecified" in usable and usable&{"grassland","shrubland"}:usable.discard("rangeland_unspecified")
    if len(usable)>1:return "vegetation_unresolved",refs
    if not usable:return "vegetation_unresolved",refs
    typ=next(iter(usable))
    if typ=="nonvegetation_candidate" and scl==4:return "vegetation_unresolved",refs
    # Non-vegetated/sparse SCL may coexist with a historical vegetated reference (e.g. dry or harvested crop).
    if scl==5 and typ!="nonvegetation_candidate":return "vegetation_unresolved",refs
    return typ,refs

def type_summary(scl,inside,blocked=None,wc=None,io=None,io_year=None,observation_year=None,mixed=None):
    a=np.asarray(scl);m=np.asarray(inside,bool)
    if a.shape!=m.shape:raise ValueError("Unaligned inputs")
    for x in (blocked,wc,io,mixed):
        if x is not None and x.shape!=a.shape:raise ValueError("Unaligned reference")
    counts=Counter()
    for iy,ix in zip(*np.where(m)):
        t,_=candidate(a[iy,ix],bool(blocked[iy,ix]) if blocked is not None else False,
                      wc[iy,ix] if wc is not None else None,io[iy,ix] if io is not None else None,io_year,observation_year)
        if mixed is not None and mixed[iy,ix] and t!="unavailable":t="vegetation_unresolved"
        counts[t]+=1
    return {"type_required":P["type_required"]=="true","candidate_counts":dict(counts),
            "verified_type_pixels":0,"approved_model":P["model_status"],"status":"blocked_pending_type_evidence_and_model",
            "references":{"worldcover_year":int(P["worldcover_year"]) if wc is not None else None,"io_year":io_year if io is not None else None},
            "living_agb_t":None,"co2_stock_t":None}

def reference_grids(crs,transform,width,height,observation_year):
    """Optional explicitly configured source manifest; failures recorded, never substituted by zeros.
    Historical annual classes are not verified observations. Native support retained in metadata.
    """
    import os,json
    from pathlib import Path
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import Resampling
    source=os.getenv("DELTAX_VEGETATION_REFERENCE_MANIFEST")
    arrays={};meta={}
    if source:
        manifest=json.loads(Path(source).read_text());meta["status"]="configured_manifest"
    else:
        # Automatic reference selection only within the validated pilot access area.
        from rasterio.transform import array_bounds
        from rasterio.warp import transform_bounds
        w,s,e,n=transform_bounds(crs,"EPSG:4326",*array_bounds(height,width,transform))
        bw,bs,be,bn=json.loads(P["san_carlos_reference_bounds"])
        if not (bw<=w and bs<=s and e<=be and n<=bn):return arrays,{"status":"outside_configured_reference_scope"}
        manifest={"WC":{"year":int(P["worldcover_year"]),"href":P["worldcover_url"]},
                  "IO":{"year":int(P["io_tested_year"]),"href":P["io_tested_url"]}}
        meta["status"]="automatic_san_carlos_reference"
    for key in ("WC","IO"):
        row=manifest.get(key)
        if not row:continue
        year=int(row["year"])
        if year>=observation_year or (key=="WC" and year!=int(P["worldcover_year"])):
            meta[key]={"status":"not_temporally_eligible","year":year};continue
        try:
            href=row["href"]
            if key=="IO" and "blob.core.windows.net" in href and "?" not in href:
                import requests
                r=requests.get(P["io_sign_endpoint"],params={"href":href},timeout=30);r.raise_for_status();href=r.json()["href"]
            with rasterio.open(href) as ds:
                if not ds.crs or not ((ds.crs.is_projected and all(abs(x-10)<.01 for x in ds.res)) or (key=="WC" and ds.crs.is_geographic and all(abs(x-1/12000)<1e-7 for x in ds.res))):
                    raise ValueError("Expected projected 10m reference grid")
                # On 20m grid use all four 10m subcenters, retaining mixed class disagreement.
                sub=2 if abs(transform.a)>10.01 else 1
                from affine import Affine
                with WarpedVRT(ds,crs=crs,transform=transform*Affine.scale(1/sub,1/sub),
                    width=width*sub,height=height*sub,dtype="float32",nodata=float("nan"),resampling=Resampling.nearest) as v:
                    a=v.read(1,masked=True).filled(np.nan)
                if sub==2:
                    ch=a.reshape(height,2,width,2).transpose(0,2,1,3).reshape(height,width,4)
                    pure=np.isfinite(ch).all(axis=-1)&(ch.min(axis=-1)==ch.max(axis=-1))
                    mixed=np.isfinite(ch).all(axis=-1)&~pure
                    arrays[key+"_mixed"]=mixed
                    a=np.where(pure,ch[:,:,0],np.nan)
                arrays[key]=a
                meta[key]={"status":"historical_proxy","year":year,"href":row["href"].split("?")[0],"native_resolution_m":10}
        except Exception as e:meta[key]={"status":"unavailable","year":year,"error":type(e).__name__+": "+str(e).split("?")[0][:240]}
    return arrays,meta
