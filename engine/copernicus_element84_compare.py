"""Independent COG read for expanded SAFE comparison; no production writes.

The six historical formulas use sentinel_indices.calculate; expanded formulas
use the scalar catalog evaluator, independent of SAFE's vectorized implementation.
This tests SCL-based pixel equivalence, not optional cloud-model or monthly gates.
"""
import math
from contextlib import ExitStack
import numpy as np
from spectral_catalog import INDICES, CORE, evaluate, BAND_RESOLUTION
from copernicus_candidates import ProviderError

ASSET_KEYS={"B02":"blue","B03":"green","B04":"red","B05":"rededge1",
            "B06":"rededge2","B07":"rededge3","B08":"nir","B8A":"nir08",
            "B11":"swir16","B12":"swir22","SCL":"scl"}

def scalar_pixels(name,bands,scl,inside):
    result=np.full(inside.shape,np.nan,dtype=np.float32)
    keys=INDICES[name]["bands"]
    for y,x in zip(*np.nonzero(inside & np.isin(scl,INDICES[name]["scl"]))):
        value=evaluate(name,{k:float(bands[k][y,x]) for k in keys},int(scl[y,x]))
        if value is not None:
            with np.errstate(over="ignore",invalid="ignore"):
                result[y,x]=value
    result[~np.isfinite(result)]=np.nan
    return result

def core_pixels(name,bands,scl,inside):
    from sentinel_indices import calculate
    _,pixels=calculate(name,{ASSET_KEYS[k]:bands[k] for k in INDICES[name]["bands"]},
                       scl,inside,return_pixels=True)
    return pixels

def measure_cogs(item,feature,names,max_pixels,pixel_digest):
    import rasterio
    from rasterio.features import geometry_window,geometry_mask
    from rasterio.warp import transform_geom,Resampling
    from rasterio.vrt import WarpedVRT
    from sentinel_ndvi import physical,COLLECTION
    if item.get("collection")!=COLLECTION:raise ProviderError("unexpected_element84_collection")
    captured={};errors={}
    assets=item["assets"]
    with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_HTTP_MAX_RETRY="0",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_PAM_ENABLED="NO"):
        for res in sorted({INDICES[n]["resolution_m"] for n in names}):
            group=[n for n in names if INDICES[n]["resolution_m"]==res]
            ref_band="B04" if res==10 else "B05"
            required=sorted({b for n in group for b in INDICES[n]["bands"]}|{"SCL",ref_band})
            try:
                with ExitStack() as stack:
                    sources={};bad={}
                    for band in required:
                        try:
                            asset=assets[ASSET_KEYS[band]]
                            sources[band]=stack.enter_context(rasterio.open(asset["href"]))
                        except Exception as ex:bad[band]=type(ex).__name__
                    if ref_band not in sources or "SCL" not in sources:
                        raise ProviderError("element84_required_grid_or_scl_missing")
                    ref=sources[ref_band]
                    if ref.crs is None or not math.isclose(ref.transform.a,res,abs_tol=1e-6) or not math.isclose(ref.transform.e,-res,abs_tol=1e-6) or ref.transform.b!=0 or ref.transform.d!=0:
                        raise ProviderError("element84_native_grid_mismatch")
                    geom=transform_geom("EPSG:4326",ref.crs,feature["geometry"])
                    win=geometry_window(ref,[geom],boundless=True)
                    w,h=int(win.width),int(win.height)
                    if min(w,h)<1 or w*h>max_pixels:raise ProviderError("explicit_pixel_budget_exhausted")
                    tr=ref.window_transform(win)
                    inside=geometry_mask([geom],out_shape=(h,w),transform=tr,invert=True)
                    bands={}
                    for k,src in sources.items():
                        try:
                            native_res=20 if k=="SCL" else BAND_RESOLUTION[k]
                            if src.crs!=ref.crs or not math.isclose(src.transform.a,native_res,abs_tol=1e-6) or not math.isclose(src.transform.e,-native_res,abs_tol=1e-6) or src.transform.b!=0 or src.transform.d!=0:
                                raise ProviderError("element84_band_grid_mismatch")
                            with WarpedVRT(src,crs=ref.crs,transform=tr,width=w,height=h,dtype="float32",nodata=float("nan"),resampling=Resampling.nearest) as vrt:
                                raw=vrt.read(1,masked=True).astype("float64").filled(np.nan)
                            if k=="SCL":bands[k]=raw;continue
                            asset=assets[ASSET_KEYS[k]]
                            b=asset["raster:bands"][0]
                            scale,offset=float(b["scale"]),float(b["offset"])
                            hs,ho=float(src.scales[0]),float(src.offsets[0])
                            if not math.isfinite(scale) or scale<=0 or not math.isfinite(offset):
                                raise ProviderError("element84_invalid_radiometry")
                            if (hs!=1 or ho!=0) and (not math.isclose(hs,scale,abs_tol=1e-10) or not math.isclose(ho,offset,abs_tol=1e-8)):
                                raise ProviderError("element84_radiometry_conflict")
                            bands[k]=physical(raw,asset)
                        except Exception as ex:bad[k]=ex.code if isinstance(ex,ProviderError) else type(ex).__name__
                    for name in group:
                        missing={k:bad.get(k,"missing") for k in (*INDICES[name]["bands"],"SCL") if k not in bands}
                        if missing:errors[name]={"missing_bands":missing};continue
                        try:
                            values=core_pixels(name,bands,bands["SCL"],inside) if name in CORE else scalar_pixels(name,bands,bands["SCL"],inside)
                            valid=np.isfinite(values)
                            count=int(valid.sum())
                            captured[name]={"grid":{"crs":str(ref.crs),"transform":list(tr),"shape":list(inside.shape)},
                                "pixel_sha256":pixel_digest(values,inside,tr,ref.crs),
                                "parcel":{"aoi_pixels":int(inside.sum()),"valid_pixels":count,
                                          "mean":float(np.nansum(values,dtype="float64")/count) if count else None},
                                "formula_engine":"existing_native_calculate" if name in CORE else "scalar_registry_evaluate"}
                        except Exception as ex:errors[name]={"failure":ex.code if isinstance(ex,ProviderError) else type(ex).__name__}
            except Exception as ex:
                for name in group:errors[name]={"failure":ex.code if isinstance(ex,ProviderError) else type(ex).__name__}
    return captured,errors
