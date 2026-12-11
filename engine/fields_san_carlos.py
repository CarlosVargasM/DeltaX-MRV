import os, json, pathlib, math, subprocess
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from shapely.geometry import box
from pystac_client import Client
import planetary_computer as pc

out=pathlib.Path("fields-output")
out.mkdir(exist_ok=True)
# Reference is used only for geographic extent and comparison, never as model input.
matches=[]
for p in pathlib.Path("fields-reference").rglob("*"):
    if p.suffix.lower() not in (".geojson",".json",".gpkg",".parquet",".fgb"): continue
    try:
        g=gpd.read_parquet(p) if p.suffix==".parquet" else gpd.read_file(p)
        if len(g)!=881 or g.crs is None: continue
        g=g.to_crs(32616)
        g.geometry=g.geometry.make_valid()
        u=g.geometry.union_all()
        if 680 < u.area/10000 < 710: matches.append((p,g,u))
    except Exception as e: print(p, str(e)[:150])
if not matches: raise RuntimeError("No exact candidate reference with 881 features and about 694 ha; no substitute geometry allowed.")
p,g,ref=matches[0]
g.to_crs(4326).to_file(out/"reference-ftw.geojson",driver="GeoJSON")
a,b,c,d=ref.bounds
# A contiguous study envelope includes gaps and avoids constraining detection to old polygons.
a,b,c,d=[math.floor((a-100)/10)*10,math.floor((b-100)/10)*10,math.ceil((c+100)/10)*10,math.ceil((d+100)/10)*10]
w,h=int((c-a)/10),int((d-b)/10)
transform=from_origin(a,d,10,10)
extent=gpd.GeoSeries([box(a,b,c,d)],crs=32616).to_crs(4326)
bbox=extent.total_bounds.tolist()
extent.to_file(out/"study-envelope.geojson",driver="GeoJSON")
audit={"reference_file":str(p),"reference_count":len(g),"reference_union_ha":ref.area/10000,"study_envelope_ha":(c-a)*(d-b)/10000,"bbox":bbox,"model":"FTW_PRUE_EFNET_B3_CCBY","scenes":[],"status":"selecting imagery"}
def save(): (out/"audit.json").write_text(json.dumps(audit,indent=2))
save()
catalog=Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",modifier=pc.sign_inplace)
selected=[]
for dates in ("2026-01-01/2026-05-31","2026-06-01/2026-12-10"):
    items=list(catalog.search(collections=["sentinel-2-l2a"],bbox=bbox,datetime=dates,query={"eo:cloud_cover":{"lt":40}},max_items=120).items())
    items.sort(key=lambda x:x.properties.get("eo:cloud_cover",100))
    best=None
    for item in items:
        try:
            dest=np.zeros((h,w),dtype="uint8")
            with rasterio.open(item.assets["SCL"].href) as src:
                reproject(source=rasterio.band(src,1),destination=dest,src_transform=src.transform,src_crs=src.crs,dst_transform=transform,dst_crs="EPSG:32616",resampling=Resampling.nearest,dst_nodata=0)
            fractions={str(k):float((dest==k).mean()) for k in np.unique(dest)}
            invalid=float(np.isin(dest,[0,1,2,3,6,7,8,9,10,11]).mean())
            record={"id":item.id,"datetime":item.properties["datetime"],"local_invalid_pct":100*invalid,"scl_fractions":fractions}
            if best is None or invalid<best[0]: best=(invalid,record)
            if invalid<=.01:
                selected.append(item.id)
                audit["scenes"].append(record)
                save()
                break
        except Exception as e: print(item.id,str(e)[:200])
    else:
        audit["status"]="blocked: local invalid coverage exceeds 1% or no readable scene"
        audit["best_rejected"]=best
        save()
        raise RuntimeError(audit["status"])
def run(*args): subprocess.run(args,check=True)
run("ftw","inference","download","--win_a",selected[0],"--win_b",selected[1],"--bbox",",".join(map(str,bbox)),"--out",str(out/"imagery.tif"))
run("ftw","inference","run",str(out/"imagery.tif"),"--model",audit["model"],"--gpu","-1","--out",str(out/"prediction.tif"),"--resize_factor","1")
run("ftw","inference","polygonize",str(out/"prediction.tif"),"--out",str(out/"raw.parquet"),"--simplify","0","--min_size","100")
new=gpd.read_parquet(out/"raw.parquet").to_crs(32616)
new.geometry=new.geometry.make_valid().intersection(box(a,b,c,d))
new=new.explode(index_parts=False,ignore_index=True)
new=new.loc[new.geom_type.isin(["Polygon","MultiPolygon"]) & (new.area>0)].copy()
new["area_ha"]=new.area/10000
u=new.geometry.union_all()
new.to_crs(4326).to_file(out/"deltax-detected.geojson",driver="GeoJSON")
audit.update(status="inference complete; validation pending",detected_count=len(new),detected_union_ha=u.area/10000,intersection_ha=u.intersection(ref).area/10000,reference_iou=u.intersection(ref).area/u.union(ref).area,limitations=["FTW reference is not ground truth or a legal boundary","Envelope exceeds reference union; compare overlap and report area separately","SCL bare soil is not proof of desert; OSM roads/buildings not yet removed","Coffee agroforestry may be misclassified"])
save()
