import os, json, pathlib, math, subprocess
import geopandas as gpd
import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_origin
from shapely.geometry import box
from pystac_client import Client
import planetary_computer as pc

out=pathlib.Path("fields-output")
out.mkdir(exist_ok=True)
from shapely.geometry import Point
from shapely.affinity import scale
center=gpd.GeoSeries([Point(-88.198333,13.771750)],crs=4326).to_crs(32616).iloc[0]
radius=math.sqrt(6000000/math.pi)
territory=center.buffer(radius,quad_segs=256)
factor=math.sqrt(6000000/territory.area)
territory=scale(territory,xfact=factor,yfact=factor,origin=center)
gpd.GeoSeries([territory],crs=32616).to_crs(4326).to_file(out/"study-circle-600ha.geojson",driver="GeoJSON")
a,b,c,d=territory.bounds
# Processing rectangle is not the territorial accounting boundary.
a,b,c,d=[math.floor((a-100)/10)*10,math.floor((b-100)/10)*10,math.ceil((c+100)/10)*10,math.ceil((d+100)/10)*10]
w,h=int((c-a)/10),int((d-b)/10)
transform=from_origin(a,d,10,10)
extent=gpd.GeoSeries([box(a,b,c,d)],crs=32616).to_crs(4326)
bbox=extent.total_bounds.tolist()
extent.to_file(out/"study-envelope.geojson",driver="GeoJSON")
audit={"center_lat":13.771750,"center_lon":-88.198333,"radius_m":radius,"study_envelope_ha":(c-a)*(d-b)/10000,"bbox":bbox,"model":"FTW_PRUE_EFNET_B3_CCBY","scenes":[],"status":"selecting imagery"}
scope=territory if territory is not None else box(a,b,c,d)
scope_mask=geometry_mask([scope.__geo_interface__],out_shape=(h,w),transform=transform,invert=True)
audit.update(target_territory_ha=600, territory_boundary_status="provided" if territory is not None else "missing; exploratory envelope only",territory_ha=territory.area/10000 if territory is not None else None,reference_role="No pre-existing FTW polygons used; independent inference",required_land_cover_classes=["cropland","shade coffee/agroforestry","natural forest","roads","buildings","water","bare ground","other","unclassified"])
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
            fractions={str(k):float((dest[scope_mask]==k).mean()) for k in np.unique(dest)}
            invalid=float(np.isin(dest[scope_mask],[0,1,2,3,7,8,9,10,11]).mean())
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
new.geometry=new.geometry.make_valid().intersection(scope)
new=new.explode(index_parts=False,ignore_index=True)
new=new.loc[new.geom_type.isin(["Polygon","MultiPolygon"]) & (new.area>0)].copy()
new["area_ha"]=new.area/10000
new["parcel_id"]=[f"SC-{i+1:04d}" for i in range(len(new))]
u=new.geometry.union_all()
new.to_crs(4326).to_file(out/"deltax-detected.geojson",driver="GeoJSON")
audit.update(status="inference complete; validation pending",detected_count=len(new),detected_union_ha=u.area/10000,limitations=["Study circle is not a legal boundary","Only clipped circle areas are counted","SCL bare soil is not proof of desert; OSM roads/buildings not yet removed","Coffee agroforestry may be misclassified"])
save()

# No claim of net farmland: FTW detections are preliminary until non-farm classes are reconciled.
audit["land_cover_inventory_status"]="pending independent classification and OSM verification"
audit["net_agricultural_area_ha"]=None
if territory is not None:
    audit["territorial_candidate_ha"]=u.area/10000
    audit["territorial_remainder_unclassified_ha"]=territory.difference(u).area/10000
else:
    audit["territorial_candidate_ha"]=None
    audit["territorial_remainder_unclassified_ha"]=None
save()
