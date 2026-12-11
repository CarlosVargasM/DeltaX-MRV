import json, math, pathlib, traceback
import geopandas as gpd
import numpy as np
from shapely.geometry import Point, box, shape
from shapely.affinity import scale
from shapely.ops import unary_union
from ftw_parcels import query
out=pathlib.Path("comparison-data");out.mkdir(exist_ok=True)
center=gpd.GeoSeries([Point(-88.198333,13.77175)],crs=4326).to_crs(32616).iloc[0]
circle=center.buffer(math.sqrt(6000000/math.pi),quad_segs=256)
s=math.sqrt(6000000/circle.area);circle=scale(circle,xfact=s,yfact=s,origin=center)
bbox=gpd.GeoSeries([circle],crs=32616).to_crs(4326).total_bounds.tolist()
result={"area_ha":600,"center":[-88.198333,13.77175],"FTW":None,"DeltaX":None}
def save():
 (out/"comparison.json").write_text(json.dumps(result,indent=2,allow_nan=False))
 print("DATA_RESULT "+json.dumps(result,allow_nan=False),flush=True)
def stats(geoms):
 areas=[g.area/10000 for g in geoms]
 u=unary_union(geoms)
 return {"count":len(areas),"union_ha":u.area/10000,"mean_ha":float(np.mean(areas)) if areas else None,"min_ha":min(areas) if areas else None,"max_ha":max(areas) if areas else None,"areas_ha":areas}
try:
 data=query(bbox,2025,10000)
 if data["metadata"]["truncated"]:raise RuntimeError("Truncated")
 ref=[]
 for f in data["features"]:
  geom=gpd.GeoSeries([shape(f["geometry"])],crs=4326).to_crs(32616).iloc[0].intersection(circle)
  if geom.area>0:ref.append(geom)
 result["FTW"]={"year":2025,**stats(ref),"note":"Published candidate boundaries; comparison only"}
except Exception as e:
 result["FTW_error"]=str(e)
 ref=None
save()
try:
 import rasterio, requests, onnxruntime as ort
 from rasterio.warp import reproject, Resampling
 from rasterio.transform import from_origin
 from rasterio.features import geometry_mask, shapes
 from pystac_client import Client
 import planetary_computer as pc
 a,b,c,d=circle.bounds
 a=math.floor((a-100)/10)*10;d=math.ceil((d+100)/10)*10
 w=math.ceil((c+100-a)/320)*32;h=math.ceil((d-b+100)/320)*32
 transform=from_origin(a,d,10,10)
 extent=gpd.GeoSeries([box(a,d-h*10,a+w*10,d)],crs=32616).to_crs(4326).total_bounds.tolist()
 mask=geometry_mask([circle.__geo_interface__],out_shape=(h,w),transform=transform,invert=True)
 cat=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",modifier=pc.sign_inplace)
 def read(item,key,nearest=False):
  dst=np.zeros((h,w),dtype=np.float32)
  with rasterio.open(item.assets[key].href) as src:
   reproject(rasterio.band(src,1),dst,src_transform=src.transform,src_crs=src.crs,dst_transform=transform,dst_crs="EPSG:32616",resampling=Resampling.nearest if nearest else Resampling.bilinear,dst_nodata=0)
  return dst
 selected=[]
 for period in ["2026-01-01/2026-05-31","2026-06-01/2026-12-10"]:
  items=list(cat.search(collections=["sentinel-2-l2a"],bbox=extent,datetime=period,query={"eo:cloud_cover":{"lt":40}},max_items=150).items())
  for it in sorted(items,key=lambda x:x.properties.get("eo:cloud_cover",100)):
   try:
    scl=read(it,"SCL",True)
    invalid=np.isin(scl,[0,1,2,3,7,8,9,10,11])
    if invalid[mask].mean()<=.01:
     selected.append((it,scl,invalid));break
   except Exception:continue
  else:raise RuntimeError("No scene with local invalid <=1% in "+period)
 result["scenes"]=[{"id":i.id,"date":i.properties["datetime"],"invalid_pct":float(v[mask].mean()*100)} for i,s,v in selected]
 save()
 stack=[];spectral=[]
 for it,scl,invalid in selected:
  bands={k:read(it,k) for k in ["B02","B03","B04","B08","B11","B12"]}
  # PC Sentinel-2 L2A assets are raw DN. Correct processing baseline offset when applicable.
  offset=-1000 if float(it.properties.get("s2:processing_baseline","04.00"))>=4 else 0
  bands={k:np.maximum(v+offset,0) for k,v in bands.items()}
  stack.extend([bands[k] for k in ["B04","B03","B02","B08"]])
  def nd(x,y):return (x-y)/np.maximum(x+y,1)
  spectral.append({"NDVI":nd(bands["B08"],bands["B04"]),"MNDWI":nd(bands["B03"],bands["B11"]),"NDBI":nd(bands["B11"],bands["B08"])})
 result["spectral"]=[{k:float(v[mask&~selected[i][2]].mean()) for k,v in spec.items()} for i,spec in enumerate(spectral)]
 save()
 # Independent image-object segmentation: no cropland mask or FTW model.
 from skimage.segmentation import felzenszwalb
 from scipy.ndimage import gaussian_filter
 from shapely.ops import unary_union
 features=[]
 for j,(it,scl,invalid) in enumerate(selected):
  for key in ["B02","B03","B04","B05","B06","B07","B08","B8A","B11","B12"]:
   x=read(it,key)
   off=-1000 if float(it.properties.get("s2:processing_baseline","04.00"))>=4 else 0
   x=np.maximum(x+off,0)
   valid=mask&~invalid
   lo,hi=np.percentile(x[valid],[2,98])
   x=np.clip((x-lo)/max(hi-lo,1),0,1)
   x[invalid]=np.median(x[valid])
   features.append(x)
  for x in spectral[j].values():
   x=x.copy();x[invalid]=np.median(x[mask&~invalid]);features.append((x+1)/2)
 image=np.stack(features,axis=-1)
 valid=mask&~selected[0][2]&~selected[1][2]
 # Multiple scales are sensitivity tests, not a fixed desired number of plots.
 segs={}
 for scale_value in [100,200,400]:
  label=felzenszwalb(image,scale=scale_value,sigma=0.8,min_size=12,channel_axis=-1)
  objects=[]
  for g,val in shapes(label.astype("int32"),mask=valid,transform=transform,connectivity=4):
   geom=shape(g).intersection(circle)
   if geom.area>0: objects.append((int(val),geom))
  groups={}
  for k,g in objects:groups.setdefault(k,[]).append(g)
  geoms=[unary_union(v) for v in groups.values()]
  segs[scale_value]=(label,geoms)
 # Stability: overlap of each medium-scale object with its best matching object
 # at the finer and coarser scales. Does not establish ownership or crop identity.
 label,geoms=segs[200]
 rows=[]
 for i,g in enumerate(geoms):
  def best(other):
   candidates=[p for p in other if g.intersects(p)]
   return max((g.intersection(p).area/g.union(p).area for p in candidates),default=0)
  stable=min(best(segs[100][1]),best(segs[400][1]))
  rows.append({"unit":i+1,"area_ha":round(g.area/10000,6),"stability_iou":round(stable,4)})
 result["independent_segmentation"]={"method":"multiband graph segmentation without agricultural prefilter; exploratory homogeneous units, NOT validated parcels","scales":{str(k):{"units":len(v[1]),"area_ha":sum(g.area for g in v[1])/10000} for k,v in segs.items()},"medium_scale_units":len(rows),"stable_units_iou_ge_0_5":sum(r["stability_iou"]>=.5 for r in rows),"stable_area_ha":sum(r["area_ha"] for r in rows if r["stability_iou"]>=.5),"units":rows}
 save()
 url="https://huggingface.co/fieldsoftheworld/ftw-prue-ccby/resolve/ffe4452768e1054b1d7c2ab39b84b4170f90c7cf/prue_efnetb3_ccby-b35d59a6.onnx"
 with requests.get(url,stream=True,timeout=180) as r:
  r.raise_for_status()
  with open("model.onnx","wb") as f:
   for chunk in r.iter_content(1024*1024):f.write(chunk)
 session=ort.InferenceSession("model.onnx",providers=["CPUExecutionProvider"])
 logits=session.run(None,{"image":np.stack(stack).astype(np.float32)[None]/3000})[0][0]
 labels=logits.argmax(axis=0)
 valid=mask&~selected[0][2]&~selected[1][2]
 field=(labels==1)&valid
 new=[]
 for geom,val in shapes(field.astype("uint8"),mask=field,transform=transform,connectivity=4):
  g=shape(geom).intersection(circle)
  if g.area>0:new.append(g)
 result["DeltaX"]={"year":2026,**stats(new),"model":"FTW PRUE B3 CC-BY, local inference; not independently trained","note":"Connected field interiors at 10m, provisional, boundaries not assigned; no crop identity confirmed"}
 if ref is not None:
  x=unary_union(new);y=unary_union(ref)
  result["overlap"]={"intersection_ha":x.intersection(y).area/10000,"iou":x.intersection(y).area/x.union(y).area if x.union(y).area else None}
 # Count only exact clipped intersections for exclusive accounting.
 water=(selected[0][1]==6)&(selected[1][1]==6)&valid&~field
 wg=unary_union([shape(g).intersection(circle) for g,v in shapes(water.astype("uint8"),mask=water,transform=transform)])
 fieldha=result["DeltaX"]["union_ha"];waterha=wg.area/10000
 result["cover_ha"]={"field_candidate":fieldha,"persistent_water_candidate":waterha,"unclassified":600-fieldha-waterha,"note":"No defensible forest/coffee/road/building split yet."}
except Exception as e:
 result["DeltaX_error"]=str(e)
 traceback.print_exc()
save()
