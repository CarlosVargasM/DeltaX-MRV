"""Three arms: untouched FTW official CLI, FTW + DeltaX features, DeltaX alone."""
import runpy, pathlib, json, subprocess
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.warp import reproject,Resampling
from shapely.geometry import box
from sklearn.ensemble import RandomForestClassifier,ExtraTreesClassifier
from sklearn.model_selection import GroupKFold
from scipy.ndimage import gaussian_filter
ns=runpy.run_path("engine/learn_ftw_reference.py")
windows=ns["windows"];groups=ns["groups"];y3=ns["y3"];train=ns["train"]
out=pathlib.Path("three-methods");out.mkdir(exist_ok=True)
result={"year":2025,"learning_references":10,"validation_references":10,"A_FTW_original":[],"B_FTW_plus_DeltaX":None,"C_DeltaX":ns["report"].get("object_reconstruction"),"GEDI":"excluded from independent DeltaX method","note":"Official CLI workflow, not a claim of exact reproduction of the separately published global 2E catalog. Same reference windows and year; scene dates may differ due to official selection."}
def save():
 (out/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False))
 print("THREE_METHODS "+json.dumps(result,allow_nan=False),flush=True)
save()
aug=[]
for i,(arr,valid,tr,geom,truth) in enumerate(windows):
 try:
  h,w=valid.shape
  extent=box(tr.c,tr.f-h*10,tr.c+w*10,tr.f)
  cx,cy=extent.centroid.x,extent.centroid.y
  inference_extent=box(cx-1500,cy-1500,cx+1500,cy+1500)
  bounds=gpd.GeoSeries([inference_extent],crs=32616).to_crs(4326).total_bounds.tolist()
  dest=out/f"ftw-{i:02d}";dest.mkdir(exist_ok=True)
  subprocess.run(["ftw","inference","all","--bbox",",".join(map(str,bounds)),"--year","2025","--out",str(dest),"--model","FTW_PRUE_EFNET_B5_CCBY","--gpu","-1","--overwrite"],check=True)
  poly=gpd.read_parquet(dest/"polygons.parquet").to_crs(32616)
  poly=poly.loc[poly.intersects(extent)].copy()
  target=geom.intersection(extent)
  best=0.0
  for p in poly.geometry.make_valid():
   p=p.intersection(extent)
   if p.area>0 and p.intersects(target):
    best=max(best,p.intersection(target).area/p.union(target).area)
  result["A_FTW_original"].append({"reference_index":i,"best_iou":best,"polygons_in_window":len(poly)})
  with rasterio.open(dest/"inference_output.tif") as src:
   raw=[]
   for band in range(1,src.count+1):
    z=np.zeros((h,w),np.float32)
    reproject(rasterio.band(src,band),z,src_transform=src.transform,src_crs=src.crs,dst_transform=tr,dst_crs="EPSG:32616",resampling=Resampling.nearest)
    raw.append(z)
  if len(raw)==1:
   raw=[(raw[0]==k).astype(np.float32) for k in [0,1,2]]
  ext=np.concatenate([arr,np.stack(raw,axis=-1)],axis=-1)
  aug.append((ext,valid,tr,geom,truth))
 except Exception as e:
  result["A_FTW_original"].append({"reference_index":i,"error":str(e)})
  aug.append(None)
 save()
if len(aug)!=20 or any(a is None for a in aug):
 result["B_FTW_plus_DeltaX"]={"status":"blocked by incomplete official outputs"}
 save();raise SystemExit(1)
from rasterio.features import geometry_mask
def sample(window):
 arr,v,tr,g,t=window
 def m(p):return geometry_mask([p.__geo_interface__],out_shape=v.shape,transform=tr,invert=True)
 return np.concatenate([arr[m(g.buffer(10).difference(g.buffer(-10)))&v],arr[m(g.buffer(-20))&v],arr[m(g.buffer(40).difference(g.buffer(25)))&v]])
X=np.concatenate([sample(a) for a in aug])
assert len(X)==len(y3)
def model(kind,idx):
 cls=RandomForestClassifier if kind=="RF" else ExtraTreesClassifier
 mdl=cls(n_estimators=160,min_samples_leaf=5,class_weight="balanced",random_state=31,n_jobs=-1)
 mdl.fit(X[idx],y3[idx]);return mdl
from collections import defaultdict
scores=defaultdict(list)
for tr,va in GroupKFold(5).split(X[train],y3[train],groups[train]):
 idx=np.flatnonzero(train)[tr]
 for kind in ["RF","ExtraTrees"]:
  mdl=model(kind,idx)
  for i in np.unique(groups[train][va]):
   p,v=ns["probabilities"](mdl,aug[i])
   for seed in [.4,.5,.6,.7]:
    for extent in [.3,.4,.5]:
     z=ns["objects"](p,v,seed,extent)
     scores[(kind,seed,extent)].append(ns["match"](z,aug[i][4],v)["iou"])
kind,seed,extent=max(scores,key=lambda k:np.mean(scores[k]))
mdl=model(kind,np.flatnonzero(train))
tests=[]
for i in range(10,20):
 p,v=ns["probabilities"](mdl,aug[i])
 z=ns["objects"](p,v,seed,extent)
 tests.append({"reference_index":i,**ns["match"](z,aug[i][4],v)})
result["B_FTW_plus_DeltaX"]={"mean_iou":float(np.mean([t["iou"] for t in tests])),"matches_iou_ge_0_5":sum(t["iou"]>=.5 for t in tests),"validation":tests,"model":kind,"seed":seed,"extent":extent,"note":"Official FTW predictions plus additional Sentinel spectral bands, indices, texture and gradients; supervised fusion. No GEDI yet."}
a=[r["best_iou"] for r in result["A_FTW_original"] if r["reference_index"]>=10 and "best_iou" in r]
result["A_validation_summary"]={"mean_iou":float(np.mean(a)),"matches_iou_ge_0_5":sum(v>=.5 for v in a)}
save()
