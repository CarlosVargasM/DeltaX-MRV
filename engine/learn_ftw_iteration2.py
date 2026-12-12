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
out=pathlib.Path("learning-v2");out.mkdir(exist_ok=True)
report={"status":"starting","training":[],"validation":[]}
def save():
 (out/"report.json").write_text(json.dumps(report,indent=2,allow_nan=False))
 print("LEARNING_RESULT "+json.dumps(report,allow_nan=False),flush=True)
save()
p=next(pathlib.Path("reference").rglob("san-carlos-ftw-694ha.geojson"))
g=gpd.read_file(p).to_crs(32616)
center=gpd.GeoSeries([Point(-88.198333,13.77175)],crs=4326).to_crs(32616).iloc[0]
g["distance"]=g.distance(center)
all_fields=g.copy()
g=g.loc[(g.area>=3000)&(~g.geometry.buffer(-15).is_empty)].sort_values("distance")
# Exactly ten learning parcels and ten separate validation parcels.
g=g.copy()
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
  import time
  for attempt in range(5):
   try:
    items=list(cat.search(collections=["sentinel-2-l2a"],bbox=bbox,datetime=period,query={"eo:cloud_cover":{"lt":40}},max_items=50).items())
    break
   except Exception:
    if attempt==4:raise
    time.sleep(2**(attempt+1))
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

from sklearn.ensemble import ExtraTreesClassifier,HistGradientBoostingClassifier
from scipy.ndimage import label, distance_transform_edt, maximum_filter
from skimage.segmentation import watershed
from skimage.morphology import remove_small_objects
from shapely.ops import unary_union
from collections import defaultdict,Counter
TRAIN=["5656","5561","5559","5571","5544","5546","5595","5581","5843","5915"]
OLD=["5917","5922","5060","5343","5057","5378","17045","17055","16719","16717"]
g["sid"]=g["source_id"].astype(str)
g=g.set_index("sid",drop=False)
periods=["2025-01-01/2025-05-31","2025-06-01/2025-12-10"]
samples=[]
occupied=[]
report.update(status="learning iteration 2",method="same ten fixed FTW training references; prior holdout and fresh geographically separated holdout; no 600 ha prediction")
def read_sample(r,group):
 x,v,tr,dates,keys,m=features(r.geometry,periods)
 # Original labels for control; revised labels exclude known neighboring FTW parcels from negatives.
 edge=m(r.geometry.buffer(10).difference(r.geometry.buffer(-10)))&v
 core=m(r.geometry.buffer(-20))&v
 outside=m(r.geometry.buffer(40).difference(r.geometry.buffer(25)))&v
 if min(edge.sum(),core.sum(),outside.sum())<3:raise RuntimeError("Insufficient baseline samples")
 candidates=all_fields[all_fields.geometry.intersects(r.geometry.buffer(150))]
 others=candidates[candidates.source_id.astype(str)!=r.sid]
 known=unary_union(others.geometry.tolist()) if len(others) else None
 forbidden=m(known.buffer(10)) if known is not None and not known.is_empty else np.zeros_like(v)
 # Keep only pixels inside this reference, or demonstrably outside known reference fields.
 bg=m(r.geometry.buffer(100).difference(r.geometry.buffer(20)))&v&~forbidden
 inside=m(r.geometry.buffer(-10))&v
 edge2=edge&~forbidden
 if min(bg.sum(),inside.sum(),edge2.sum())<3:raise RuntimeError("Insufficient uncontaminated proxy labels")
 # New features: seasonal reflectance/indices change and local contrast (not absolute location).
 values=[i for i,k in enumerate(keys) if k.startswith("s1_") and k.endswith("_value")]
 extra=[];extra_keys=[]
 for i in values:
  k=keys[i];j=keys.index("s2_"+k[3:])
  extra.append(x[:,:,j]-x[:,:,i]);extra_keys.append("season_delta_"+k[3:])
  for ii in (i,j):
   extra.append(x[:,:,ii]-gaussian_filter(x[:,:,ii],2.0));extra_keys.append("local_contrast_"+keys[ii])
 xx=np.concatenate([x,np.stack(extra,axis=-1)],axis=-1)
 truth=m(r.geometry)
 a={"id":r.sid,"group":group,"ha":float(r.geometry.area/10000),"distance_km":float(r.distance/1000),"dates":dates,"baseline_pixels":[int(q.sum()) for q in (outside,edge,core)],"revised_pixels":[int(q.sum()) for q in (bg,edge2,inside)]}
 report.setdefault(group,[]).append(a)
 return dict(x=x,xx=xx,v=v,truth=truth,old=(outside,edge,core),new=(bg,edge2,inside),id=r.sid,group=group,keys=keys+extra_keys,geometry=r.geometry)
for group,ids in [("fixed_training",TRAIN),("prior_holdout",OLD)]:
 for suffix in ids:
  sid="16PCA_0_0-"+suffix
  s=read_sample(g.loc[sid],group);samples.append(s);occupied.append(s["geometry"]);save()
# Select exactly ten unused reference parcels with non-overlapping buffered neighborhoods.
for sid,r in g.iterrows():
 if len([s for s in samples if s["group"]=="fresh_holdout"])>=10:break
 if any(r.geometry.distance(z)<320 for z in occupied):continue
 try:
  s=read_sample(r,"fresh_holdout");samples.append(s);occupied.append(s["geometry"]);save()
 except Exception as e:report.setdefault("fresh_skipped",[]).append({"id":sid,"reason":str(e)})
assert len(samples)==30,"Need 10 fresh samples"
# Spatial grouping: linked training windows are kept in the same fold when possible.
groups=list(range(10))
for i in range(10):
 for j in range(i):
  if samples[i]["geometry"].distance(samples[j]["geometry"])<300:
   a,b=groups[i],groups[j];groups=[b if t==a else t for t in groups]
report["training_spatial_groups"]=groups
# Keep previous baseline, then test feature ablations and revised background.
def fit(ids,mode,kind):
 X=[];Y=[]
 for i in ids:
  s=samples[i];arr=s["x"] if mode=="baseline" else s["xx"]
  if mode=="indices":arr=arr[:,:,[j for j,k in enumerate(s["keys"]) if any(t in k for t in ["NDVI","NDMI","MNDWI"])]]
  for k,mask in enumerate(s["old"] if mode=="baseline" else s["new"]):
   X.append(arr[mask]);Y.append(np.full(mask.sum(),k))
 model=(ExtraTreesClassifier if kind=="ET" else RandomForestClassifier)(n_estimators=160,min_samples_leaf=5,class_weight="balanced",random_state=31,n_jobs=2)
 return model.fit(np.concatenate(X),np.concatenate(Y))
def predict(model,s,mode):
 a=s["x"] if mode=="baseline" else s["xx"]
 if mode=="indices":a=a[:,:,[j for j,k in enumerate(s["keys"]) if any(t in k for t in ["NDVI","NDMI","MNDWI"])]]
 p=model.predict_proba(a.reshape(-1,a.shape[-1])).reshape(*s["v"].shape,3)
 return np.stack([gaussian_filter(p[:,:,k],.65) for k in range(3)],axis=-1)
def segment(p,v,seed,extent,method):
 support=(p[:,:,2]+p[:,:,1]*.5>=extent)&v
 if method=="original":
  seeds=remove_small_objects((p[:,:,2]>=seed)&support,min_size=3)
 else:
  dist=distance_transform_edt(support);score=gaussian_filter(dist*p[:,:,2],.8)
  seeds=(score==maximum_filter(score,size=5))&(p[:,:,2]>=seed)&support&(dist>=1)
 markers,n=label(seeds)
 if not n:return np.zeros(v.shape,np.int32)
 return watershed(p[:,:,1]+p[:,:,0]-(.12*distance_transform_edt(support) if method=="distance" else 0),markers,mask=support,watershed_line=True)
def match(l,s):
 t=s["truth"]&s["v"];ids=np.unique(l[t]);best={"iou":0.,"recall":0.,"precision":0.,"area_ratio":None}
 for i in ids[ids>0]:
  z=l==i;inter=int((z&t).sum());iou=inter/int((z|t).sum())
  if iou>best["iou"]:best={"iou":iou,"recall":inter/int(t.sum()),"precision":inter/int(z.sum()),"area_ratio":int(z.sum())/int(t.sum())}
 return {"id":s["id"],**best,"candidate_objects":int(len(np.unique(l[l>0])))}
# Fit all alternatives only on training folds. Fresh holdout is never used for selection.
nfold=min(5,len(set(groups)))
if nfold<2:raise RuntimeError("Training parcels too spatially connected for validation")
ranking=defaultdict(list)
for tr,va in GroupKFold(nfold).split(np.arange(10),groups=groups):
 for mode in ["baseline","revised","indices"]:
  for kind in ["ET","RF"]:
   mdl=fit(tr,mode,kind)
   for i in va:
    s=samples[i];p=predict(mdl,s,mode)
    for seed in [.3,.4,.5]:
     for extent in [.3,.4,.5]:
      for method in ["original","distance"]:
       key=(mode,kind,seed,extent,method)
       ranking[key].append(match(segment(p,s["v"],seed,extent,method),s)["iou"])
rank=sorted(ranking,key=lambda k:np.mean(ranking[k]),reverse=True)
best=rank[0];baseline=("baseline","ET",.4,.4,"original")
report["training_ranking"]=[{"parameters":list(k),"mean_iou":float(np.mean(ranking[k]))} for k in rank]
def evaluate(k):
 mode,kind,seed,extent,method=k;mdl=fit(range(10),mode,kind);out={}
 for group in ["prior_holdout","fresh_holdout"]:
  tests=[match(segment(predict(mdl,s,mode),s["v"],seed,extent,method),s) for s in samples if s["group"]==group]
  # Cumulative counts at each authorized coincidence level, not a pass/fail threshold.
  levels=range(10,101,10)
  counts=[sum(t["iou"]>=level/100 for t in tests) for level in levels]
  for t in tests:
   t["coincidence_percent"]=100*t["iou"]
  out[group]={"mean_iou":float(np.mean([t["iou"] for t in tests])),"coincidence_thresholds":[{"percent":level,"count":count,"sample_percent":100*count/len(tests)} for level,count in zip(levels,counts)],"omitted":sum(t["iou"]==0 for t in tests),"objects":tests}
 return {"parameters":list(k),"results":out}
report["control"]=evaluate(baseline);report["improved"]=evaluate(best)
report["status"]="iteration 2 evaluated; no territorial extrapolation"
report["limitations"]="Proxy labels from FTW, not confirmed cooperative ownership. Fresh heldout parcels geographically separated from training windows. IoU against FTW, not verified ground truth. No assertion of agricultural cover from these scores."
save()
