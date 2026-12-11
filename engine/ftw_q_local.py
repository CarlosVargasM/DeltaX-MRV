"""Local FTW-Q inference using verified official code; comparison to published 2025 catalog."""
import sys, pathlib,json,math,hashlib
import numpy as np
import rasterio
from rasterio.windows import Window
from rasterio.features import shapes
from shapely.geometry import Point,shape
from shapely.ops import transform,unary_union
from pyproj import Transformer,CRS
import onnxruntime as ort
import torch
root=pathlib.Path("official").resolve()
sys.path.insert(0,str(root/"pipeline/inference"))
sys.path.insert(0,str(root/"pipeline/postprocessing"))
from predict import predict_tile
from score_levels import class_map
from production_recipe import configure
from fbp import run_windowed
from ftw_parcels import query
from io_crop_filter import crop_context,measure
import coarsen, shapely
year=2025
tile="16PCA_0_0"
lon,lat=-88.198333,13.77175
laea=CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
to_equal=Transformer.from_crs(4326,laea,always_xy=True).transform
to_geo=Transformer.from_crs(laea,4326,always_xy=True).transform
circle=Point(0,0).buffer(math.sqrt(6000000/math.pi),quad_segs=512)
circle=Point(0,0).buffer(math.sqrt(6000000/math.pi)*math.sqrt(6000000/circle.area),quad_segs=512)
geo=transform(to_geo,circle)
report={"target_area_ha":circle.area/10000,"year":year,"center":[lon,lat],"status":"started"}
def save():
 pathlib.Path("ftw-local-results.json").write_text(json.dumps(report,indent=2,allow_nan=False))
 print("FTW_LOCAL_RESULT "+json.dumps(report,allow_nan=False),flush=True)
def totals(polys):
 parts=[]
 for ident,g in polys:
  p=transform(to_equal,g).intersection(circle)
  if p.area>0:parts.append((ident,p))
 union=unary_union([p for _,p in parts])
 return {"parcel_count":len(parts),"area_ha":union.area/10000,"remaining_ha":(circle.area-union.area)/10000,"parcels":[{"id":str(i),"area_ha":p.area/10000} for i,p in parts],"overlap_ha":(sum(p.area for _,p in parts)-union.area)/10000}
d=query(geo.bounds,year=year,limit=10000)
assert not d["metadata"]["truncated"]
report["published_FTW"]=totals([(f["properties"]["source_id"],shape(f["geometry"])) for f in d["features"]])
save()
base="https://data.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics"
urls=[f"{base}/{year}/{q}/{tile}/{b}.tif" for q in ("Q1","Q2","Q3","Q4") for b in ("B04","B03","B02","B08")]
with rasterio.open(urls[0]) as src:
 crs=src.crs
 to_utm=Transformer.from_crs(4326,crs,always_xy=True).transform
 from_utm=Transformer.from_crs(crs,4326,always_xy=True).transform
 x,y=to_utm(lon,lat)
 r,c=src.index(x,y)
 # Align crop with 192 native-pixel stride of current official settings.
 rr=(r//192-1)*192;cc=(c//192-1)*192
 # 5.76 km context, covering study circle plus halo.
 win=Window(cc,rr,576,576)
 assert rr>=0 and cc>=0 and rr+576<=src.height and cc+576<=src.width
 tr=src.window_transform(win);fulltr=src.transform;fullshape=src.shape
 target=transform(to_utm,geo)
 from shapely.geometry import box
 assert box(*rasterio.windows.bounds(win,fulltr)).covers(target)
arr=[]
for u in urls:
 with rasterio.open(u) as src:
  assert src.crs==crs and src.transform==fulltr and src.shape==fullshape
  arr.append(src.read(1,window=win))
arr=np.stack(arr)
torch.set_num_threads(2)
opt=ort.SessionOptions();opt.intra_op_num_threads=2
sess=ort.InferenceSession("ftw-q.onnx",sess_options=opt,providers=["CPUExecutionProvider"])
stats={}
scores,n=predict_tile(sess,arr,dev="cpu",batch=1,patch=1536,overlap=.5,nodata_fill="window31",stats=stats)
report["inference"]={"model_sha256":hashlib.file_digest(open("ftw-q.onnx","rb"),"sha256").hexdigest(),"tile":tile,"input_shape":list(arr.shape),"output_shape":list(scores.shape),"patches":n,"stats":stats,"settings":"current public FTW-Q 1536/50%, local crop; not certified exact published catalog replay"}
save()
pt=tr*rasterio.Affine.scale(.25)
with rasterio.open("local-scores.tif","w",driver="GTiff",width=scores.shape[2],height=scores.shape[1],count=2,dtype="uint8",crs=crs,transform=pt) as f:f.write(scores)
method,stamp=configure()
seg,prob=class_map(scores)
inst=run_windowed(method,seg,prob,pixel_area_m2=6.25,core=8192,halo=512)
polys=[]
for g,i in shapes(inst.astype("int32"),mask=inst>0,transform=pt,connectivity=4):
 p=shape(g)
 if p.is_valid and 900<=p.area<=5000000 and p.intersects(target):polys.append((int(i),p))
report["raw_local_FTW"]=totals([(i,transform(from_utm,p)) for i,p in polys])
report["extraction_recipe"]=stamp["spec"];save()
# Apply official crop predicate and explicitly identify missing global-stage parity.
sources=[];retained=[]
with crop_context("local-scores.tif",tile,sources) as (src,epsg):
 for i,p in polys:
  cf,kf,decision=measure(p,src,epsg)
  if decision!="remove":retained.append((i,p))
report["crop_filtered_local_FTW"]=totals([(i,transform(from_utm,p)) for i,p in retained])
report["status"]="local inference and official extraction/crop filter done; full tile ownership, water, sea, coverage simplification and seam parity not yet certified"
save()
