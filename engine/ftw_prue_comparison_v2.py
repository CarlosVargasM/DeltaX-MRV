"""PRUE CC-BY B3/B5/B7 versus FTW-Q on the ten fixed reference parcels."""
import sys,json,pathlib,hashlib,math,time
from pystac_client import Client
import planetary_computer as pc
from rasterio.warp import reproject,Resampling
import numpy as np
import geopandas as gpd
import rasterio
from rasterio.windows import Window
from rasterio.features import shapes,geometry_mask
from shapely.geometry import shape,box
from shapely.ops import unary_union
import shapely
import torch,onnxruntime as ort
root=pathlib.Path("official").resolve()
sys.path[:0]=[str(root/"pipeline/inference"),str(root/"pipeline/postprocessing")]
from predict import predict_tile
from nodata import fill_nodata
from scipy.special import softmax
from torch.nn.functional import interpolate
from score_levels import class_map
from production_recipe import configure
from fbp import run_windowed
from io_crop_filter import crop_context,measure
from polygons import simplify_coverage
IDS=["5656","5561","5559","5571","5544","5546","5595","5581","5843","5915"]
TILE="16PCA_0_0";YEAR=2025
g=gpd.read_file(next(pathlib.Path("reference").rglob("san-carlos-ftw-694ha.geojson"))).to_crs(32616)
g=g.set_index(g.source_id.astype(str))
refs=[(i,g.loc[TILE+"-"+i].geometry) for i in IDS]
base="https://data.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics"
urls=[f"{base}/{YEAR}/{q}/{TILE}/{b}.tif" for q in ("Q1","Q2","Q3","Q4") for b in ("B04","B03","B02","B08")]
model=pathlib.Path("ftw-q.onnx")
sha=hashlib.file_digest(model.open("rb"),"sha256").hexdigest()
assert sha=="d14285f91870a79833aac3529650f385afec605ed415acdf2227a02a0a88d036"
torch.set_num_threads(2)
opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
method,stamp=configure()
report={"status":"running","year":YEAR,"baseline_sha256":sha,"recipe":stamp["spec"],"arms":["FTW-Q","PRUE-B3-mosaics-x2","PRUE-B5-mosaics-x2","PRUE-B7-mosaics-x2","PRUE-B3-scenes-x2","PRUE-B5-scenes-x2","PRUE-B7-scenes-x2"],"notes":"Controlled second trial: correct input resize to 2x before forward pass per official CLI. Mosaics Q1/Q3 and actual Sentinel-2 L2A scenes assessed separately. Same FTW-Q baseline and common extraction grid/recipe; not exact official PRUE polygonization. Scenes use known January/November dates from earlier study; not asserted local crop calendar. No additional rejection thresholds. FTW published geometries are proxy references." ,"rows":[]}
def save():
 pathlib.Path("prue-v2-results.json").write_text(json.dumps(report,indent=2,allow_nan=False))
 print("PRUE_V2_RESULT "+json.dumps(report,allow_nan=False),flush=True)
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def iou(a,b):
 u=a.union(b).area
 return 100*a.intersection(b).area/u if u else None
def best_match(polys,truth):
 matches=[(iou(p,truth),p) for p in polys if p.intersects(truth) and p.area>0]
 return max(matches,key=lambda x:x[0]) if matches else (0,None)
def inference(arr):
 # Separate model session for every arm; same data, implementation and settings.
 sess=ort.InferenceSession(str(model),sess_options=opt,providers=["CPUExecutionProvider"])
 scores,n=predict_tile(sess,arr,dev="cpu",batch=1,patch=1536,overlap=.5,nodata_fill="window31")
 seg,prob=class_map(scores)
 labels=run_windowed(method,seg,prob,pixel_area_m2=6.25,core=8192,halo=512)
 return scores,labels,n
models=["prue_efnetb3_ccby-b35d59a6.onnx","prue_efnetb5_ccby-4fd92b24.onnx","prue_efnetb7_ccby-4bfbbbde.onnx"]
report["prue_model_sha256"]={name:hashlib.file_digest(open(name,"rb"),"sha256").hexdigest() for name in models}
def prue_inference(x,name):
 # Official input scale: factor 2 before inference; predictions returned to native grid.
 x=torch.from_numpy(x.astype(np.float32)[None]/3000.)
 x=interpolate(x,scale_factor=2,mode="bilinear",align_corners=False)
 sess=ort.InferenceSession(name,sess_options=opt,providers=["CPUExecutionProvider"])
 logits=sess.run(None,{sess.get_inputs()[0].name:x.numpy()})[0]
 probs=torch.from_numpy(softmax(logits,axis=1)[:,1:])
 probs=interpolate(probs,size=(x.shape[2]//2,x.shape[3]//2),mode="nearest")
 scores=interpolate(probs,scale_factor=4,mode="bilinear",align_corners=False)[0]
 scores=torch.round(scores*255).clamp(0,255).to(torch.uint8).numpy()
 seg,prob=class_map(scores)
 labels=run_windowed(method,seg,prob,pixel_area_m2=6.25,core=8192,halo=512)
 return scores,labels,1
def actual_scenes(tr,shape2):
 bounds=rasterio.transform.array_bounds(*shape2,tr)
 bbox=gpd.GeoSeries([box(*bounds)],crs=32616).to_crs(4326).total_bounds.tolist()
 client=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",modifier=pc.sign_inplace)
 arrays=[];meta=[]
 for date in ("2025-01-10","2025-11-21"):
  for attempt in range(5):
   try:
    items=list(client.search(collections=["sentinel-2-l2a"],bbox=bbox,datetime=date).items());break
   except Exception:
    if attempt==4:raise
    time.sleep(2**attempt)
  candidates=[]
  def read(item,key,nearest=False):
   dst=np.zeros(shape2,np.float32)
   with rasterio.open(item.assets[key].href) as ds:
    reproject(rasterio.band(ds,1),dst,src_transform=ds.transform,src_crs=ds.crs,dst_transform=tr,dst_crs="EPSG:32616",resampling=Resampling.nearest if nearest else Resampling.bilinear,dst_nodata=0)
   return dst
  for item in items:
   if not all(k in item.assets for k in ["B04","B03","B02","B08","SCL"]):continue
   scl=read(item,"SCL",True)
   coverage=float(np.mean(~np.isin(scl,[0,1,2,3,7,8,9,10,11])))
   candidates.append((coverage,item))
  if not candidates:raise RuntimeError("No scene available for "+date)
  coverage,item=max(candidates,key=lambda x:x[0])
  offset=1000 if float(item.properties.get("s2:processing_baseline","04.00"))>=4 else 0
  arrays.extend(np.maximum(read(item,k)-offset,0) for k in ["B04","B03","B02","B08"])
  meta.append({"date":date,"id":item.id,"clear_fraction":coverage,"offset":offset})
 return np.stack(arrays),meta
with rasterio.open(urls[0]) as ds:
 assert ds.crs.to_epsg()==32616
 grid=ds.transform;fullshape=ds.shape
 # Same official patch grid. Each sample is kept inside a complete patch with context.
 windows={}
 for ident,geom in refs:
  r,c=ds.index(geom.centroid.x,geom.centroid.y)
  rr=max(0,min((r//192-1)*192,ds.height-576))
  cc=max(0,min((c//192-1)*192,ds.width-576))
  key=(cc,rr)
  win=Window(cc,rr,576,576)
  assert box(*rasterio.windows.bounds(win,grid)).covers(geom)
  windows.setdefault(key,[]).append((ident,geom))
report["window_count"]=len(windows);save()
for (cc,rr),targets in windows.items():
 win=Window(cc,rr,576,576);tr=rasterio.windows.transform(win,grid);pt=tr*rasterio.Affine.scale(.25)
 arrays=[]
 for url in urls:
  with rasterio.open(url) as ds:
   assert ds.transform==grid and ds.shape==fullshape and ds.crs.to_epsg()==32616
   arrays.append(ds.read(1,window=win))
 arr=np.stack(arrays);arr.flags.writeable=False
 # predict_tile makes its own tensor copy. Keep a writeable copy for torch conversion.
 filled=fill_nodata(torch.from_numpy(arr.copy())).numpy()
 mosaic=filled[[0,1,2,3,8,9,10,11]]
 scenes,scene_meta=actual_scenes(tr,arr.shape[1:])
 outputs=[inference(arr.copy())]+[prue_inference(mosaic,name) for name in models]+[prue_inference(scenes,name) for name in models]
 score_hashes=[digest(o[0]) for o in outputs]
 label_hashes=[digest(o[1]) for o in outputs]
 h,w=outputs[0][0].shape[1:]
 with rasterio.open("parity-context.tif","w",driver="GTiff",height=h,width=w,count=2,dtype="uint8",crs="EPSG:32616",transform=pt) as ds:ds.write(outputs[0][0])
 def polygons(labels,src,epsg):
  ps=[]
  for raw,ident in shapes(labels.astype("int32"),mask=labels>0,transform=pt,connectivity=4):
   p=shape(raw)
   if not p.is_valid:p=shapely.make_valid(p)
   if p.geom_type not in ("Polygon","MultiPolygon") or not 900<=p.area<=5000000:continue
   _,_,decision=measure(p,src,epsg)
   if decision!="remove":ps.append(p)
  return [p for p in simplify_coverage(np.array(ps,dtype=object),5.0) if not p.is_empty]
 with crop_context("parity-context.tif",TILE,[]) as (src,epsg):
  arms=[polygons(o[1],src,epsg) for o in outputs]
 for ident,truth in targets:
  matches=[best_match(ps,truth) for ps in arms]
  row={"id":TILE+"-"+ident,"reference_ha":truth.area/10000,"scenes":scene_meta,"models":{}}
  for name,(score,geom),output in zip(report["arms"],matches,outputs):
   row["models"][name]={"iou_percent":score,"area_ha":geom.area/10000 if geom is not None else None,"score_sha256":digest(output[0]),"delta_vs_FTW_Q_pp":score-matches[0][0]}
  report["rows"].append(row)
 save()
assert len(report["rows"])==10
report["status"]="completed"
report["summary"]={}
for name in report["arms"]:
 rows=[r["models"][name] for r in report["rows"]]
 report["summary"][name]={"mean_iou_percent":float(np.mean([r["iou_percent"] for r in rows])),"detected":sum(r["area_ha"] is not None for r in rows),"improved_vs_baseline":sum(r["delta_vs_FTW_Q_pp"]>1e-8 for r in rows),"worse_vs_baseline":sum(r["delta_vs_FTW_Q_pp"]<-1e-8 for r in rows),"unchanged":sum(abs(r["delta_vs_FTW_Q_pp"])<=1e-8 for r in rows)}
save()
