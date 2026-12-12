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

def context_areas(geometry,crs):
    """Exact intersection of the original AOI and official undated polygon references.
    Reference class areas only: no current land cover or shade inference.
    """
    from collections import defaultdict
    from shapely.ops import unary_union
    from pyproj import CRS
    target=CRS.from_user_input(crs)
    if not target.is_projected or any(abs(a.unit_conversion_factor-1)>1e-9 for a in target.axis_info[:2]):
        raise ValueError("Projected metric CRS required")
    g=shape(geometry)
    if g.is_empty or not g.is_valid or g.area<=0:raise ValueError("Invalid AOI")
    inv=Transformer.from_crs(crs,"EPSG:4326",always_xy=True)
    w,s,e,n=transform(inv.transform,g).bounds
    bw,bs,be,bn=json.loads(P["san_carlos_reference_bounds"])
    if not (bw<=w and bs<=s and e<=be and n<=bn):return {"status":"outside_pilot_scope"}
    step=float(P["marn_window_degrees"])
    try:
        features={}
        for x in range(math.floor(w/step),math.ceil(e/step)):
            for y in range(math.floor(s/step),math.ceil(n/step)):
                for f in polygons((x*step,y*step,(x+1)*step,(y+1)*step)):
                    features[f["properties"]["objectid"]]=f
        forward=Transformer.from_crs("EPSG:4326",crs,always_xy=True)
        groups=defaultdict(list);rejected=0;used=[]
        for f in features.values():
            if not f.get("geometry"):rejected+=1;continue
            h=shape(f["geometry"])
            if not h.is_valid or h.is_empty or h.geom_type not in ("Polygon","MultiPolygon"):
                rejected+=1;continue
            clip=g.intersection(transform(forward.transform,h))
            if clip.area<=0:continue
            label=f["properties"].get("cobertura") or "unmapped"
            groups[label].append(clip)
            used.append({"objectid":f["properties"]["objectid"],"label":label})
        dissolved={k:unary_union(v) for k,v in groups.items()}
        total=float(g.area)
        union=unary_union(list(dissolved.values())) if dissolved else None
        rows=[]
        for k,h in sorted(dissolved.items()):
            others=[v for j,v in dissolved.items() if j!=k]
            a=float(h.difference(unary_union(others)).area if others else h.area)
            rows.append({"original_label":k,"mapped_type":mapped_type(k),"m2":a,"ha":a/10000,"percent":a/total*100})
        mapped=float(union.area) if union is not None else 0.
        conflict=max(0,mapped-sum(r["m2"] for r in rows))
        unknown=max(0,total-mapped)
        return {"status":"undated_context_only","source":P["marn_ecosystem_url"],"reference_date":None,
                "total_m2":total,"classes":rows,"conflicting_m2":conflict,"outside_reference_m2":unknown,
                "rejected_features":rejected,"source_features":used,"crs":target.to_string(),
                "closure_residual_m2":abs(total-sum(r["m2"] for r in rows)-conflict-unknown),
                "note":"Official undated reference only. No verified cultivation, shade, infrastructure or current coverage."}
    except Exception as ex:return {"status":"unavailable","error":type(ex).__name__}
