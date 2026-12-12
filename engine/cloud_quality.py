"""Complementary cloud QC for a matched s2cloudless probability raster.
Pure array operations; probability is 0..100, NIR is physical reflectance.
No external-data fallback. Only new cloud/shadow detections are buffered.
"""
import math
import numpy as np
from scipy.ndimage import distance_transform_edt
from parameters import load

def config():
    return {r["parameter"]: float(r["value"]) for r in load()["cloud_filter_parameters"]}

def dilate(mask, radius, pixel_m):
    if not mask.any():
        return mask.copy()
    return distance_transform_edt(~mask, sampling=pixel_m) <= radius

def shift(mask, dy, dx):
    h,w=mask.shape
    out=np.zeros_like(mask)
    if abs(dy)>=h or abs(dx)>=w:
        return out
    y0,y1=max(0,-dy),min(h,h-dy)
    x0,x1=max(0,-dx),min(w,w-dx)
    out[y0+dy:y1+dy,x0+dx:x1+dx]=mask[y0:y1,x0:x1]
    return out

def projected_shadow(cloud, sun_grid_azimuth, distance, pixel_m):
    # Azimuth clockwise from grid north; shadows run opposite the sun.
    a=math.radians(sun_grid_azimuth)
    out=np.zeros_like(cloud)
    offsets={(round(d*math.cos(a)/pixel_m), round(-d*math.sin(a)/pixel_m))
             for d in np.linspace(0,distance,max(2,math.ceil(2*distance/pixel_m)+1))}
    for dy,dx in offsets:
        if (dy or dx) and math.hypot(dy,dx)*pixel_m <= distance:
            out |= shift(cloud,dy,dx)
    return out

def masks(scl, probability, nir, pixel_m, sun_grid_azimuth, params=None):
    if scl.ndim!=2 or scl.shape!=probability.shape or scl.shape!=nir.shape:
        raise ValueError("Cloud inputs must be aligned 2D arrays")
    if pixel_m<=0 or not math.isfinite(sun_grid_azimuth):
        raise ValueError("Invalid metric grid or solar azimuth")
    p=config() if params is None else params
    known=np.isfinite(probability)&(probability>=0)&(probability<=100)&np.isfinite(nir)&(nir>=0)&np.isin(scl,range(1,12))
    land=np.isin(scl,[4,5])
    clouds=known & (probability>p["cloud_probability"])
    residual=clouds & land
    # SCL already contains its processing dilation; do not expand existing opaque clouds/shadows twice.
    edge=dilate(residual,p["cloud_buffer"],pixel_m)&land&~residual
    # The 20 m cirrus buffer is an internal DeltaX parameter, not a Sen2Cor requirement.
    cirrus_edge=dilate(scl==10,p["cirrus_buffer"],pixel_m)&land
    shadow=projected_shadow(clouds|np.isin(scl,[8,9,10]),sun_grid_azimuth,p["shadow_projection_distance"],pixel_m)
    shadow &= known & land & (nir<p["nir_dark_reflectance"]) & ~clouds
    shadow_edge=dilate(shadow,p["shadow_buffer"],pixel_m)&land
    # Missing context cannot be declared cloud-free. Caller supplies a halo around AOI.
    radius=p["shadow_projection_distance"]+max(p["cloud_buffer"],p["shadow_buffer"],p["cirrus_buffer"])
    unknown=dilate(~known,radius,pixel_m)
    valid=land&known&~unknown&~residual&~edge&~cirrus_edge&~shadow_edge
    return {"valid":valid,"EXC-11":residual,"EXC-12":edge|cirrus_edge,
            "EXC-13":shadow_edge,"not_evaluated":land&(~known|unknown)}

def official_masks(scl,prob,nir,pixel_m,az,p=None):
    """Same-scene CLDPRB: valid zero probability and separate shadow-band validity."""
    if scl.ndim!=2 or scl.shape!=prob.shape or scl.shape!=nir.shape or pixel_m<=0 or not math.isfinite(az):
        raise ValueError("Invalid cloud input grid")
    p=config() if p is None else p
    # Cloud probability coverage is defined by valid same-scene SCL, not NIR sign.
    # Dark NIR is only relevant to the shadow test, not cloud source availability.
    prob=np.where(np.isin(scl,range(1,12))&np.isfinite(prob)&(prob>=0)&(prob<=100),prob,np.nan)
    known=np.isfinite(prob)&np.isin(scl,range(1,12))
    land=np.isin(scl,[4,5])
    clouds=known&(prob>p["cloud_probability"])
    residual=clouds&land
    edge=dilate(residual,p["cloud_buffer"],pixel_m)&land&~residual
    cirrus=dilate(scl==10,p["cirrus_buffer"],pixel_m)&land
    projected=projected_shadow(clouds|np.isin(scl,[8,9,10]),az,p["shadow_projection_distance"],pixel_m)
    shadow=projected&known&land&np.isfinite(nir)&(nir>=0)&(nir<p["nir_dark_reflectance"])&~clouds
    shadow_edge=dilate(shadow,p["shadow_buffer"],pixel_m)&land
    # A missing NIR on water outside the pilot does not invalidate cloud context.
    # Unknown cloud source within the required halo still excludes observations.
    radius=p["shadow_projection_distance"]+max(p["cloud_buffer"],p["shadow_buffer"],p["cirrus_buffer"])
    unknown=dilate(~known,radius,pixel_m)
    missing_shadow=projected&land&(~np.isfinite(nir)|(nir<0))
    missing_shadow=dilate(missing_shadow,p["shadow_buffer"],pixel_m)&land
    valid=land&known&~unknown&~residual&~edge&~cirrus&~shadow_edge&~missing_shadow
    flags={"valid":valid,"EXC-11":residual,"EXC-12":edge|cirrus,"EXC-13":shadow_edge,"not_evaluated":land&(~known|unknown|missing_shadow)}
    return flags
