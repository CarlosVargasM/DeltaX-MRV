import json, math, pathlib, traceback
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.warp import reproject,Resampling
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from shapely.geometry import Point,box
from pystac_client import Client
import planetary_computer as pc
from scipy.ndimage import gaussian_filter, sobel
from sklearn.metrics import roc_auc_score,balanced_accuracy_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
out=pathlib.Path("learning-data");out.mkdir(exist_ok=True)
report={"status":"starting","training":[],"validation":[]}
def save():
 (out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False))
 print("LEARNING_RESULT "+json.dumps(report,allow_nan=False),flush=True)
save()
p=next(pathlib.Path("reference").rglob("san-carlos-ftw-694ha.geojson"))
g=gpd.read_file(p).to_crs(32616)
center=gpd.GeoSeries([Point(-88.198333,13.77175)],crs=4326).to_crs(32616).iloc[0]
g["distance"]=g.distance(center)
g=g.loc[(g.area>=3000)&(~g.geometry.buffer(-15).is_empty)].sort_values("distance")
# Exactly ten learning parcels and ten separate validation parcels.
g=g.head(60).copy()
if len(g)<20:raise RuntimeError("Not enough resolvable reference samples")
cat=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",modifier=pc.sign_inplace)
names=["B02","B03","B04","B05","B06","B07","B08","B8A","B11","B12"]
def features(geom,periods):
 a,b,c,d=geom.bounds
 a=math.floor((a-140)/10)*10;d=math.ceil((d+140)/10)*10
 w=math.ceil((c+140-a)/10);h=math.ceil((d-b+140)/10)
 tr=from_origin(a,d,10,10)
 bbox=gpd.GeoSeries([box(a,d-h*10,a+w*10,d)],crs=32616).to_crs(4326).total_bounds.tolist()
 def m(g):return geometry_mask([g.__geo_interface__],out_shape=(h,w),transform=tr,invert=True)
 scope=m(geom.buffer(30));valid=np.ones((h,w),bool);layers=[];keys=[];dates=[]
 def read(it,k,nearest=False):
  dst=np.zeros((h,w),dtype=np.float32)
  with rasterio.open(it.assets[k].href) as src:
   reproject(rasterio.band(src,1),dst,src_transform=src.transform,src_crs=src.crs,dst_transform=tr,dst_crs="EPSG:32616",resampling=Resampling.nearest if nearest else Resampling.bilinear,dst_nodata=0)
  return dst
 for j,period in enumerate(periods):
  items=list(cat.search(collections=["sentinel-2-l2a"],bbox=bbox,datetime=period,query={"eo:cloud_cover":{"lt":40}},max_items=50).items())
  chosen=None
  for it in sorted(items,key=lambda x:x.properties.get("eo:cloud_cover",100)):
   try:
    scl=read(it,"SCL",True);ok=~np.isin(scl,[0,1,2,3,7,8,9,10,11])
    if ok[scope].mean()>=.99:chosen=it;break
   except Exception:continue
  if chosen is None:raise RuntimeError("No suitable scene in "+period)
  valid&=ok;dates.append(chosen.properties["datetime"])
  off=-1000 if float(chosen.properties.get("s2:processing_baseline","04.00"))>=4 else 0
  bands={k:np.maximum(read(chosen,k)+off,0)/10000 for k in names}
  def nd(x,y):return (x-y)/np.maximum(x+y,.0001)
  bands.update(NDVI=nd(bands["B08"],bands["B04"]),NDMI=nd(bands["B08"],bands["B11"]),MNDWI=nd(bands["B03"],bands["B11"]))
  for k,x in bands.items():
   y=gaussian_filter(x,.7)
   grad=np.hypot(sobel(y,axis=0),sobel(y,axis=1))/8
   variance=np.maximum(gaussian_filter(x*x,1.2)-gaussian_filter(x,1.2)**2,0)**.5
   for tag,v in [("value",x),("gradient",grad),("texture",variance)]:
    keys.append(f"s{j+1}_{k}_{tag}");layers.append(v)
 return np.stack(layers,axis=-1),valid,tr,dates,keys,m
X=[];Y=[];G=[];Y3=[];windows=[]
periods=["2025-01-01/2025-05-31","2025-06-01/2025-12-10"]
for candidate,(_,r) in enumerate(g.iterrows()):
 i=len(report['training'])+len(report['validation'])
 if i>=20:break
 try:
  x,v,tr,dates,keys,m=features(r.geometry,periods)
  edge=m(r.geometry.buffer(10).difference(r.geometry.buffer(-10)))&v
  interior=m(r.geometry.buffer(-20))&v
  outside=m(r.geometry.buffer(40).difference(r.geometry.buffer(25)))&v
  if min(edge.sum(),interior.sum(),outside.sum())<3:raise RuntimeError("Insufficient valid pixels")
  y=np.r_[np.ones(edge.sum(),int),np.zeros(interior.sum()+outside.sum(),int)]
  a=np.concatenate([x[edge],x[interior],x[outside]])
  X.append(a);Y.append(y);G.append(np.full(len(y),i))
  Y3.append(np.r_[np.ones(edge.sum(),int),np.full(interior.sum(),2,int),np.zeros(outside.sum(),int)])
  windows.append((x,v,tr,r.geometry,m(r.geometry)))
  dif=np.abs(np.median(x[edge],axis=0)-np.median(x[interior],axis=0))
  top=np.argsort(dif)[-5:][::-1]
  row={"id":str(r.get("source_id",r.get("candidate_id",i))),"area_ha":r.geometry.area/10000,"distance_km":r.distance/1000,"dates":dates,"edge_pixels":int(edge.sum()),"interior_pixels":int(interior.sum()),"outside_pixels":int(outside.sum()),"top_contrasts":{keys[k]:float(dif[k]) for k in top}}
  report["training" if i<10 else "validation"].append(row)
 except Exception as e:
  report.setdefault("errors",[]).append({"candidate":candidate,"error":str(e)})
 save()
if len(report["training"])!=10 or len(report["validation"])!=10:
 report["status"]="incomplete sample coverage";save();raise SystemExit(1)
x=np.concatenate(X);y=np.concatenate(Y);groups=np.concatenate(G);train=groups<10;test=~train
def evaluate(cols):
 model=RandomForestClassifier(n_estimators=150,min_samples_leaf=5,class_weight="balanced",random_state=31,n_jobs=-1)
 model.fit(x[train][:,cols],y[train]);p=model.predict_proba(x[test][:,cols])[:,1]
 return model,{"auc":float(roc_auc_score(y[test],p)),"balanced_accuracy":float(balanced_accuracy_score(y[test],p>=.5))}
# Rank by training parcel group cross-validation rather than by holdout.
auc=[]
for j,k in enumerate(keys):
 scores=[]
 for tr,va in GroupKFold(5).split(x[train],y[train],groups[train]):
  z=x[train][va,j];yy=y[train][va]
  train_z=x[train][tr,j];train_y=y[train][tr];direction=1 if roc_auc_score(train_y,train_z)>=.5 else -1
  score=roc_auc_score(yy,direction*z);scores.append(score)
 auc.append(np.mean(scores))
cols=np.argsort(auc)[-15:]
model,metrics=evaluate(cols)
_,allmetrics=evaluate(np.arange(len(keys)))
report.update(status="reference learning complete; boundary classifier only",criteria=[{"feature":keys[j],"training_group_auc":float(auc[j])} for j in cols[::-1]],heldout_reduced=metrics,heldout_all=allmetrics,limitations="FTW pseudolabels only; outer ring may include other fields; boundary discrimination is not parcel identification. No 600-ha extrapolation before validation.")
save()

# Three-class segmentation: field interior, boundary, surrounding background proxy.
# Local FTW-derived labels, not independently verified ground truth.
from sklearn.ensemble import ExtraTreesClassifier
from skimage.segmentation import watershed
from skimage.morphology import remove_small_objects
from scipy.ndimage import label as cc_label
from collections import defaultdict
y3=np.concatenate(Y3)
def fit_model(kind,indices):
 cls=RandomForestClassifier if kind=="RF" else ExtraTreesClassifier
 model=cls(n_estimators=160,min_samples_leaf=5,class_weight="balanced",random_state=31,n_jobs=-1)
 model.fit(x[indices],y3[indices])
 return model
def probabilities(model,window):
 arr,valid,transform,geom,truth=window
 p=model.predict_proba(arr.reshape(-1,arr.shape[-1])).reshape(*valid.shape,3)
 return np.stack([gaussian_filter(p[:,:,k],.65) for k in range(3)],axis=-1),valid
def objects(p,valid,seed,extent):
 support=(p[:,:,2]+p[:,:,1]*.5>=extent)&valid
 seeds=remove_small_objects((p[:,:,2]>=seed)&support,min_size=3)
 markers,n=cc_label(seeds)
 if not n:return np.zeros(valid.shape,dtype=np.int32)
 return watershed(p[:,:,1]+p[:,:,0],markers,mask=support,watershed_line=True)
def match(labels,truth,valid):
 target=truth&valid
 ids=np.unique(labels[target]);ids=ids[ids>0]
 best={"iou":0.0,"area_ratio":None,"recall":0.0,"precision":0.0}
 for i in ids:
  z=labels==i; inter=int((z&target).sum());union=int((z|target).sum())
  score=inter/union if union else 0
  if score>best["iou"]:
   best={"iou":score,"area_ratio":float(z.sum()/target.sum()),"recall":float(inter/target.sum()),"precision":float(inter/z.sum())}
 return best
scores=defaultdict(list)
for tr,va in GroupKFold(5).split(x[train],y3[train],groups[train]):
 idx=np.flatnonzero(train)[tr]
 ids=np.unique(groups[train][va])
 for kind in ["RF","ExtraTrees"]:
  mdl=fit_model(kind,idx)
  for i in ids:
   p,v=probabilities(mdl,windows[i])
   truth=windows[i][4]
   for seed in [.4,.5,.6,.7]:
    for extent in [.3,.4,.5]:
     seg=objects(p,v,seed,extent)
     scores[(kind,seed,extent)].append(match(seg,truth,v)["iou"])
rank=sorted(scores,key=lambda k:np.mean(scores[k]),reverse=True)
kind,seed,extent=rank[0]
mdl=fit_model(kind,np.flatnonzero(train))
tests=[]
for i in range(10,20):
 p,v=probabilities(mdl,windows[i])
 seg=objects(p,v,seed,extent)
 tests.append({"id":report["validation"][i-10]["id"],**match(seg,windows[i][4],v),"candidate_objects":int(len(np.unique(seg[seg>0])))})
report["object_reconstruction"]={"selected_model":kind,"seed_threshold":seed,"extent_threshold":extent,"training_oof_mean_iou":float(np.mean(scores[rank[0]])),"training_trials":[{"model":k[0],"seed":k[1],"extent":k[2],"mean_iou":float(np.mean(scores[k]))} for k in rank],"heldout_mean_iou":float(np.mean([t["iou"] for t in tests])),"heldout_median_iou":float(np.median([t["iou"] for t in tests])),"heldout_matches_iou_ge_0_5":sum(t["iou"]>=.5 for t in tests),"heldout_objects":tests,"note":"Best matching object per reference; no truth provided to segmentation. Local reference-centered windows; other objects not verified. Same ten validation references, not new independent field truth. Outside ring can contain fields."}
report["status"]="three-class polygon reconstruction evaluated"
save()
