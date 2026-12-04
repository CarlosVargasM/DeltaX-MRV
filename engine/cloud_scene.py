"""Read a scene-matched s2cloudless raster, including the shadow-search halo.
Pilot use: DELTAX_S2CLOUDLESS_MANIFEST points to a JSON manifest keyed by exact STAC scene ID.
Each record: {"scene_id": "...", "datetime": "...", "source": "s2cloudless",
"probability_href": "...", "source_image_id": "..."}.
Probability must be the actual 0..100 product, native 10 m, masked nodata.
"""
import json, math, os
from pathlib import Path
import numpy as np
import rasterio
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling
from affine import Affine
from pyproj import Transformer, Proj
from cloud_quality import config, masks, official_masks
from parameters import ndvi_filter_configuration
from sentinel_ndvi import physical

def enabled():
    return True

def evaluate(item, crs, tr, width, height):
    p=config()
    manifest=os.environ.get("DELTAX_S2CLOUDLESS_MANIFEST")
    _,rules=ndvi_filter_configuration()
    if manifest:
        row=json.loads(Path(manifest).read_text(encoding="utf-8")).get(item["id"])
        if not row or row.get("scene_id")!=item["id"] or row.get("datetime")!=item["properties"]["datetime"] or row.get("source")!="s2cloudless" or not row.get("source_image_id"):
            raise ValueError("No matching s2cloudless image for "+item["id"])
        native_m=10
    else:
        asset=rules["asset"]
        if asset not in item["assets"]:raise ValueError("Missing same-scene cloud probability")
        row={"probability_href":item["assets"][asset]["href"],"source_image_id":item["id"],"source":rules["source"]}
        native_m=float(rules["native_resolution_m"])
    if not crs.is_projected or crs.linear_units.lower() not in ("metre","meter","m") or abs(tr.b)>1e-9 or abs(tr.d)>1e-9 or tr.a<=0 or tr.e>=0 or not math.isclose(tr.a,-tr.e):
        raise ValueError("Cloud QC requires a square north-up metric grid")
    factor=round(tr.a/10)
    if factor not in (1,2) or not math.isclose(tr.a,10*factor):
        raise ValueError("Unsupported cloud QC grid")
    # Compute at 10 m even for 20 m indicators; reject if any child fails.
    halo=math.ceil((p["shadow_projection_distance"]+max(p["cloud_buffer"],p["shadow_buffer"],p["cirrus_buffer"]))/10)+1
    w,h=width*factor+2*halo,height*factor+2*halo
    if w*h>10_000_000:
        raise ValueError("Cloud QC window exceeds safety limit; split cluster")
    t=tr*Affine.scale(1/factor)*Affine.translation(-halo,-halo)
    def read(href, probability=False):
        with rasterio.open(href) as src:
            if probability and (not src.crs or not src.crs.is_projected or src.crs.linear_units.lower() not in ("metre","meter","m") or not math.isclose(abs(src.res[0]),native_m) or not math.isclose(abs(src.res[1]),native_m)):
                raise ValueError("Unexpected native probability resolution")
            options={"src_nodata":-9999} if probability and not manifest and src.nodata==0 else {}
            with WarpedVRT(src,crs=crs,transform=t,width=w,height=h,dtype="float32",nodata=float("nan"),resampling=Resampling.nearest,**options) as vrt:
                return vrt.read(1,masked=True).astype("float64").filled(np.nan)
    prob=read(row["probability_href"],True)
    scl=read(item["assets"]["scl"]["href"])
    nir=physical(read(item["assets"]["nir"]["href"]),item["assets"]["nir"])
    x,y=tr*(width/2,height/2)
    lon,lat=Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform(x,y)
    az=item["properties"].get("view:sun_azimuth")
    if az is None:
        raise ValueError("Missing solar azimuth")
    az=float(az)-Proj(crs).get_factors(lon,lat).meridian_convergence
    m=(masks if manifest else official_masks)(scl,prob,nir,10,az,p)
    cropped={k:v[halo:halo+height*factor,halo:halo+width*factor] for k,v in m.items()}
    if factor==2:
        cropped={k:(v.reshape(height,2,width,2).all(axis=(1,3)) if k=="valid" else v.reshape(height,2,width,2).any(axis=(1,3))) for k,v in cropped.items()}
    return cropped, {"source":row["source"],"source_image_id":row["source_image_id"],"parameter_version":"SQL002/062","native_probability_m":native_m,"halo_m":halo*10,"status":"pilot_applied_not_locally_validated"}
