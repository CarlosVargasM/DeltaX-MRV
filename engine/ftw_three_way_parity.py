"""Three integrations of the SAME FTW-Q model. No experimental DeltaX restrictions."""
import sys,json,pathlib,hashlib,math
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
report={"status":"running","year":YEAR,"model_sha256":sha,"recipe":stamp["spec"],"arms":["A official FTW-Q","B same FTW-Q plus non-geometric DeltaX spectral attributes","C same FTW-Q invoked separately"],"rows":[],"notes":"Tests equality of three integrations, not three different algorithms. Local window current public model/settings (1536/50%); not a certified reproduction of published global catalog. Reference IDs from original ten samples; cooperative ownership unverified. Official extraction/crop filter/simplification; global water/sea and tile seam processing not included in this local parity test."}
def save():
 pathlib.Path("ftw-parity-results.json").write_text(json.dumps(report,indent=2,allow_nan=False))
 print("PARITY_RESULT "+json.dumps(report,allow_nan=False),flush=True)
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
 outputs=[inference(arr.copy()) for _ in range(3)]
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
  pair={}
  for a,b,name in [(0,1,"A_B"),(0,2,"A_C"),(1,2,"B_C")]:
   ga,gb=matches[a][1],matches[b][1]
   pair[name]=iou(ga,gb) if ga is not None and gb is not None else None
  # Actual DeltaX enrichment on the B output, without changing its geometry.
  bgeom=matches[1][1];ndvi=[]
  if bgeom is not None:
   mask=geometry_mask([bgeom.__geo_interface__],out_shape=arr.shape[1:],transform=tr,invert=True)
   for q in range(4):
    red=arr[q*4].astype(float);nir=arr[q*4+3].astype(float);valid=mask&(red!=-32768)&(nir!=-32768)&(red+nir!=0)
    ndvi.append(float(np.mean((nir[valid]-red[valid])/(nir[valid]+red[valid]))) if valid.any() else None)
  areas=[m[1].area/10000 if m[1] is not None else None for m in matches]
  row={"id":TILE+"-"+ident,"reference_ha":truth.area/10000,"A_ha":areas[0],"B_ha":areas[1],"C_ha":areas[2],"pairwise_geometry_iou_percent":pair,"against_published_FTW_percent":[m[0] for m in matches],"identical_score_arrays":len(set(score_hashes))==1,"identical_label_arrays":len(set(label_hashes))==1,"score_pixel_differences":[int(np.count_nonzero(outputs[0][0]!=o[0])) for o in outputs[1:]],"B_quarterly_NDVI":ndvi,"input_sha256":digest(arr),"score_sha256":score_hashes,"label_sha256":label_hashes}
  report["rows"].append(row)
 save()
assert len(report["rows"])==10
report["status"]="completed"
report["summary"]={"equal_score_arrays":sum(r["identical_score_arrays"] for r in report["rows"]),"equal_label_arrays":sum(r["identical_label_arrays"] for r in report["rows"]),"three_detected_equal_geometry":sum(all(v is not None and abs(v-100)<1e-8 for v in r["pairwise_geometry_iou_percent"].values()) for r in report["rows"]),"missing_geometry":sum(r["A_ha"] is None for r in report["rows"]),"mean_against_published_FTW_percent":[float(np.mean([r["against_published_FTW_percent"][i] for r in report["rows"]])) for i in range(3)]}
save()
