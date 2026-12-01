"""Undated official MARN contextual labels. No model verification or inferred shade regime."""
import math,json
from functools import lru_cache
import numpy as np,requests
from shapely.geometry import shape,mapping
from shapely.ops import transform
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.enums import MergeAlg
from rasterio.transform import array_bounds
from rasterio.warp import transform_bounds
from parameters import load
D=load();P={r["parameter"]:r["value"] for r in D["vegetation_type_parameters"]}
ROWS=[r for r in D["vegetation_vector_classes"] if r["source"]=="MARN"]
LABEL_TO_ID={r["original_label"]:i+1 for i,r in enumerate(ROWS)}
ID_TO_TYPE={i+1:r["vegetation_type"] for i,r in enumerate(ROWS)}
ID_TO_LABEL={i+1:r["original_label"] for i,r in enumerate(ROWS)}
def get(url,params):
    r=requests.get(url,params=params,timeout=40);r.raise_for_status();d=r.json()
    if d.get("error"):raise RuntimeError(str(d["error"])[:250])
    return d
@lru_cache(maxsize=64)
def polygons(bbox):
    base=P["marn_ecosystem_url"]+"/query";w,s,e,n=bbox
    geom=json.dumps({"xmin":w,"ymin":s,"xmax":e,"ymax":n,"spatialReference":{"wkid":4326}})
    ids=get(base,{"f":"json","where":"1=1","geometry":geom,"geometryType":"esriGeometryEnvelope","inSR":4326,"spatialRel":"esriSpatialRelIntersects","returnIdsOnly":"true"}).get("objectIds") or []
    if len(ids)>int(P["marn_max_polygons"]):raise ValueError("MARN window exceeds polygon limit")
    fs=[];size=int(P["marn_batch_size"])
    for i in range(0,len(ids),size):
        r=get(base,{"f":"geojson","objectIds":",".join(map(str,ids[i:i+size])),"outFields":"objectid,cobertura,clasifecosistema,clasifunesco","returnGeometry":"true","outSR":4326})
        if r.get("exceededTransferLimit"):raise ValueError("Incomplete MARN query")
        fs.extend(r.get("features",[]))
    if len(fs)!=len(ids):raise ValueError("MARN object count differs from response")
    return fs
def marn_grid(crs,tr,w,h):
    """Rasterized center labels only; overlap conflicts remain unknown."""
    bbox=transform_bounds(crs,"EPSG:4326",*array_bounds(h,w,tr))
    bw,bs,be,bn=json.loads(P["san_carlos_reference_bounds"])
    if not(bw<=bbox[0] and bs<=bbox[1] and bbox[2]<=be and bbox[3]<=bn):return None,{"status":"outside_pilot_scope"}
    step=float(P["marn_window_degrees"]);x0=math.floor(bbox[0]/step);y0=math.floor(bbox[1]/step);x1=math.ceil(bbox[2]/step);y1=math.ceil(bbox[3]/step)
    try:
        features={}
        for x in range(x0,x1):
            for y in range(y0,y1):
                for f in polygons((x*step,y*step,(x+1)*step,(y+1)*step)):features[f["properties"]["objectid"]]=f
        tf=Transformer.from_crs("EPSG:4326",crs,always_xy=True)
        shapes=[]
        for f in features.values():
            if f.get("geometry") is None:continue
            g=shape(f["geometry"])
            if not g.is_valid or g.is_empty:continue
            label=f["properties"].get("cobertura")
            shapes.append((mapping(transform(tf.transform,g)),LABEL_TO_ID.get(label,-1)))
        a=np.zeros((h,w),np.int16)
        if shapes:
            a=rasterize(shapes,out_shape=(h,w),transform=tr,fill=0,dtype="int16")
            count=rasterize([(g,1) for g,_ in shapes],out_shape=(h,w),transform=tr,fill=0,dtype="int32",merge_alg=MergeAlg.add)
            a[count>1]=-2
        return a,{"status":"undated_context_only","source":P["marn_ecosystem_url"],"reference_date":None,"polygon_count":len(features),"support":"pixel center of official polygon; source scale unknown"}
    except Exception as e:return None,{"status":"unavailable","reason":str(e)[:250]}
def summarize_marn(a,inside):
    from collections import Counter
    if a is None:return {}
    if a.shape!=inside.shape:raise ValueError("Unaligned MARN labels")
    return dict(Counter(ID_TO_LABEL.get(int(x),"overlap_unresolved" if x==-2 else "unknown") for x in a[inside]))
def mapped_type(label):
    return ID_TO_TYPE.get(LABEL_TO_ID.get(label),"vegetation_unresolved")
