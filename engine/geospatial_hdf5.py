"""Read selected native numerical measurements in existing authorized HDF5 files.

No download, SQL, remote authentication, extrapolation, or automatic quality approval.
Records preserve original file checksum, fields, units, flags, indices and version.
"""
import hashlib
import math
import re
from pathlib import Path

import h5py
import numpy as np
from shapely import intersects_xy
from shapely.geometry import shape
from geospatial_adapters import REGISTRY, _geometry

GEDI_LAYOUTS={
    "GEDI02_A":("","lat_lowestmode","lon_lowestmode",
        ("shot_number","delta_time","rh","elev_lowestmode","elev_highestreturn","quality_flag","degrade_flag","sensitivity")),
    "GEDI02_B":("","geolocation/lat_lowestmode","geolocation/lon_lowestmode",
        ("shot_number","geolocation/delta_time","delta_time","cover","pai","pavd_z","pai_z","fhd_normal","l2a_quality_flag","l2b_quality_flag","degrade_flag","sensitivity")),
}
ATL_LAYOUTS={
    "ATL03":("heights","lat_ph","lon_ph",("delta_time","h_ph","signal_conf_ph","quality_ph")),
    "ATL08":("land_segments","latitude","longitude",
        ("delta_time","segment_id_beg","segment_id_end","canopy/h_canopy","canopy/h_canopy_uncertainty",
         "terrain/h_te_best_fit","msw_flag","cloud_flag_atm","canopy/n_ca_photons")),
}
DIAGONALS={"HHHH","HVHV","VVVV","VHVH","RHRH","RVRV"}
OFF_DIAGONALS={"HHHV","HHVH","HHVV","HVVH","HVVV","VHVV","RHRV"}
ANCILLARY={"numberOfLooks","mask","rtcGammaToSigmaFactor"}

def digest(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def json_value(v):
    if isinstance(v,np.ndarray):return [json_value(x) for x in v.tolist()] if v.ndim else json_value(v.item())
    if isinstance(v,np.generic):return json_value(v.item())
    if isinstance(v,bytes):return v.decode("utf-8",errors="replace")
    if isinstance(v,complex):return {"real":json_value(v.real),"imag":json_value(v.imag)}
    if isinstance(v,float) and not math.isfinite(v):return None
    if isinstance(v,(str,int,float,bool)) or v is None:return v
    if isinstance(v,(list,tuple)):return [json_value(x) for x in v]
    return str(v)

def metadata(ds):
    return {"dtype":str(ds.dtype),"shape":list(ds.shape),
            "attributes":{str(k):json_value(v) for k,v in ds.attrs.items() if k not in ("DIMENSION_LIST","REFERENCE_LIST")},
            "units":json_value(ds.attrs.get("units",ds.attrs.get("unit")))}

def native_value(ds,value):
    # Preserve unscaled raw source values; mark missing/fill separately, no QA inference.
    v=np.asarray(value)
    valid=np.isfinite(v) if v.dtype.kind in "biufc" else np.ones(v.shape,bool)
    for key in ("_FillValue","missing_value"):
        if key in ds.attrs:
            for fill in np.asarray(ds.attrs[key]).ravel():valid &= v!=fill
    return {"raw":json_value(v),"finite_not_fill":json_value(valid)}

def verify_name(path,key,producer_id):
    p=Path(path);spec=REGISTRY[key];name=p.name
    if Path(producer_id).name!=producer_id or "/" in producer_id or "\\" in producer_id:
        raise ValueError("Producer granule ID must be original basename")
    if name not in (producer_id,producer_id+".h5"):raise ValueError("File does not match catalogue producer granule ID")
    c=spec["collection"];v=spec["version"]
    if c.startswith("GEDI02_") and not (name.startswith(c+"_") and name.endswith("_V"+v+".h5")):
        raise ValueError("GEDI version mismatch")
    if c in ATL_LAYOUTS and not (name.startswith(c+"_") and re.search("_"+v+r"_\d+\.h5$",name)):
        raise ValueError("ATL version mismatch")
    if key=="nisar_gcov" and not ("_GCOV_" in name and name.startswith("NISAR_")):raise ValueError("Not NISAR GCOV")
    return spec

def lidar_records(path,key,producer_id,aoi):
    """Footprint/segment/photon centers in AOI, preserving original row indices and raw fields."""
    spec=verify_name(path,key,producer_id);collection=spec["collection"]
    if collection in GEDI_LAYOUTS:
        sub,latkey,lonkey,fields=GEDI_LAYOUTS[collection];pattern=r"BEAM\d{4}"
    elif collection in ATL_LAYOUTS:
        sub,latkey,lonkey,fields=ATL_LAYOUTS[collection];pattern=r"gt[123][lr]"
    else:raise ValueError("Not a supported LiDAR product")
    geom=_geometry(aoi);sha=digest(path)
    with h5py.File(path,"r") as h:
        beams=[b for b in h if re.fullmatch(pattern,b)]
        if not beams:raise ValueError("No native beams")
        for beam in beams:
            g=h[beam][sub] if sub else h[beam]
            lat,lon=g[latkey],g[lonkey]
            if lat.ndim!=1 or lat.shape!=lon.shape:raise ValueError("Invalid coordinate support")
            n=len(lat)
            ds={k:g[k] for k in fields if k in g and isinstance(g[k],h5py.Dataset)}
            if not ds:raise ValueError("No recognized native measurements")
            if any(x.ndim==0 or x.shape[0]!=n for x in ds.values()):raise ValueError("Mismatched measurement support")
            attrs={k:metadata(v) for k,v in {latkey:lat,lonkey:lon,**ds}.items()}
            for start in range(0,n,65536):
                stop=min(n,start+65536);y,x=lat[start:stop],lon[start:stop]
                valid=np.isfinite(x)&np.isfinite(y)&(abs(x)<=180)&(abs(y)<=90)
                for coord,values in ((lat,y),(lon,x)):
                    for flag in ("_FillValue","missing_value"):
                        if flag in coord.attrs:valid &= ~np.isin(values,np.asarray(coord.attrs[flag]).ravel())
                idx=np.flatnonzero(valid)
                idx=idx[intersects_xy(geom,x[idx],y[idx])]
                for i in idx:
                    j=start+int(i)
                    yield {"collection":collection,"version":spec["version"],"producer_id":producer_id,
                           "file_sha256":sha,"beam":beam,"index":j,"lat":float(y[i]),"lon":float(x[i]),
                           "quality":"native_flags_only_not_validated","fields":{k:native_value(v,v[j]) for k,v in ds.items()},
                           "metadata":attrs}

def gcov_records(path,producer_id,aoi):
    """Preserve separate GCOV frequency grids, covariance terms and native ancillary masks."""
    from pyproj import Transformer
    from shapely.ops import transform
    verify_name(path,"nisar_gcov",producer_id);geom=_geometry(aoi);sha=digest(path)
    with h5py.File(path,"r") as h:
        grids=[]
        for sensor in ("LSAR","SSAR"):
            base=f"science/{sensor}/GCOV/grids"
            if base in h:
                grids.extend((sensor,f,h[base][f]) for f in h[base] if re.fullmatch(r"frequency[AB]",f))
        if not grids:raise ValueError("No GCOV frequency grids")
        for sensor,freq,g in grids:
            x=np.asarray(g["xCoordinates"][:]);y=np.asarray(g["yCoordinates"][:]);epsg=int(np.asarray(g["projection"][()]).item())
            if x.ndim!=1 or y.ndim!=1 or not len(x) or not len(y) or not np.all(np.diff(x)>0) or not np.all(np.diff(y)<0):
                raise ValueError("Unrecognized GCOV grid coordinates")
            projected=transform(Transformer.from_crs(4326,epsg,always_xy=True).transform,geom)
            w,s,e,n=projected.bounds
            rows=np.flatnonzero((y>=s)&(y<=n));cols=np.flatnonzero((x>=w)&(x<=e))
            ds={k:g[k] for k in DIAGONALS|OFF_DIAGONALS|ANCILLARY if k in g}
            if not set(ds)&DIAGONALS or any(v.shape!=(len(y),len(x)) for v in ds.values()):
                raise ValueError("Unexpected GCOV covariance support")
            for k,v in ds.items():
                if k in DIAGONALS and v.dtype.kind not in "f":raise ValueError("Diagonal power must be real")
                if k in OFF_DIAGONALS and v.dtype.kind!="c":raise ValueError("Complex covariance representation not verified")
            attrs={k:metadata(v) for k,v in ds.items()}
            for r in rows:
                inside=cols[intersects_xy(projected,x[cols],np.full(len(cols),y[r]))]
                for c in inside:
                    yield {"collection":"NISAR_L2_GCOV_V1","version":"1","producer_id":producer_id,"file_sha256":sha,
                           "sensor":sensor,"frequency":freq,"epsg":epsg,"row":int(r),"col":int(c),
                           "x":float(x[c]),"y":float(y[r]),"quality":"native_mask_only_provisional",
                           "units":{"diagonal":"gamma0_power","off_diagonal":"complex_covariance","mask":"native_code"},
                           "fields":{k:native_value(v,v[r,c]) for k,v in ds.items()},"metadata":attrs}
