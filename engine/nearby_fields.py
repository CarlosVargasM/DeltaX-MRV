"""Discover every FTW candidate intersecting a configurable radius, not a target-area subset."""
import argparse,json,math
from pathlib import Path
from shapely.geometry import shape,Point
from shapely.ops import transform
from pyproj import CRS,Transformer
from ftw_parcels import query

def nearby(lat,lon,radius=30,year=2025,lookup=query):
    if not all(map(math.isfinite,(lat,lon,radius))) or not -85<lat<85 or not -180<lon<180 or radius<=0:
        raise ValueError("Invalid location or radius")
    # Width uses the bbox edge farthest from the equator, so large radii are not clipped.
    dy=radius/110;edge=min(89.0,abs(lat)+dy);dx=radius/(110*math.cos(math.radians(edge)))
    bounds=[lon-dx,lat-dy,lon+dx,lat+dy]
    if bounds[0]<-180 or bounds[2]>180:raise ValueError("Antimeridian not supported")
    d=lookup(bounds,year=year,limit=None)
    distance=Transformer.from_crs("EPSG:4326",CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m"),always_xy=True).transform
    area=Transformer.from_crs("EPSG:4326",CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m"),always_xy=True).transform
    origin=Point(0,0);features=[]
    for f in d["features"]:
        g=shape(f["geometry"]);m=transform(distance,g).distance(origin)
        if m>radius*1000:continue
        ha=transform(area,g).area/10000
        features.append({**f,"properties":{**f["properties"],"distance_to_field_m":round(m,1),"computed_area_ha":round(ha,4)}})
    features.sort(key=lambda f:(f["properties"]["distance_to_field_m"],str(f["id"])))
    return {"type":"FeatureCollection","features":features,"metadata":{**d["metadata"],"reference":{"latitude":lat,"longitude":lon},"radius_km":radius,"count":len(features),"warning":"FTW predicted field boundaries; not property. Results may be incomplete if truncated."}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--lat",type=float,required=True);p.add_argument("--lon",type=float,required=True);p.add_argument("--radius",type=float,default=30);p.add_argument("--out",required=True)
    a=p.parse_args();d=nearby(a.lat,a.lon,a.radius);Path(a.out).write_text(json.dumps(d,allow_nan=False));print(json.dumps(d["metadata"],allow_nan=False))
