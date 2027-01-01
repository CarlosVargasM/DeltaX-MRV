"""Select FTW candidate fields nearest a reference point toward a target union area."""
import argparse,json,math
from pathlib import Path
from shapely.geometry import shape,Point,GeometryCollection
from shapely.ops import transform
from pyproj import CRS,Transformer
from ftw_parcels import query

def select(lat,lon,target_ha=200,year=2025,radii=(2,5,10,20,25,30,40),lookup=query, *, relative_tolerance=0.01, query_limit=None, continue_outside_tolerance=False):
    if not -89<lat<89 or not -180<lon<180 or not math.isfinite(target_ha) or target_ha<=0:
        raise ValueError("Invalid reference or target")
    if not 0<=relative_tolerance<=1 or (query_limit is not None and query_limit<1):raise ValueError("Invalid selection tolerance or query limit")
    laea=CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
    aeqd=CRS.from_proj4(f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
    project=Transformer.from_crs("EPSG:4326",laea,always_xy=True).transform
    distance_project=Transformer.from_crs("EPSG:4326",aeqd,always_xy=True).transform
    origin=Point(0,0)
    history=[];selected=[];union=GeometryCollection();truncated=False
    best=None;stop_reason='radii_exhausted'
    for radius in radii:
        if not (math.isfinite(radius) and radius>0):raise ValueError("Radius must be positive")
        dy=radius/110;dx=radius/(110*math.cos(math.radians(min(89.0,abs(lat)+dy))))
        data=lookup([lon-dx,lat-dy,lon+dx,lat+dy],year=year,limit=query_limit)
        ranked=[]
        for f in data["features"]:
            g=shape(f["geometry"])
            distance=transform(distance_project,g).distance(origin)
            if distance>radius*1000:continue
            area_geom=transform(project,g)
            if area_geom.is_empty or not area_geom.is_valid:continue
            ranked.append((distance,f["id"],f,area_geom))
        ranked.sort(key=lambda v:(v[0],v[1]))
        selected=[];union=GeometryCollection();truncated=data["metadata"]["truncated"];crossed=False
        for distance,_,f,g in ranked:
            expanded=union.union(g)
            incremental=(expanded.area-union.area)/10000
            if incremental<=1e-8:continue
            # Preserve whole source fields; select the closer prefix when crossing target.
            before=union.area/10000
            after=expanded.area/10000
            if selected and after>=target_ha and abs(before-target_ha)<=abs(after-target_ha):
                crossed=True
                break
            p=dict(f["properties"])
            p.update(distance_to_field_m=round(distance,1),computed_area_ha=round(g.area/10000,4),
                     incremental_area_ha=round(incremental,4),selection_order=len(selected)+1)
            selected.append({**f,"properties":p})
            union=expanded
            if after>=target_ha:break
        area=union.area/10000
        history.append({"radius_km":radius,"retrieved":len(data["features"]),"within_radius":len(ranked),
                        "selected_count":len(selected),"union_area_ha":round(area,4),"truncated":truncated})
        if not truncated and selected and (best is None or abs(area-target_ha)<best[0]):
            best=(abs(area-target_ha),selected,union,radius)
        if not truncated and abs(area-target_ha)<=target_ha*relative_tolerance and selected:
            stop_reason='within_tolerance';break
        if not truncated and (area>=target_ha or crossed) and not continue_outside_tolerance:
            stop_reason='nearest_prefix';break
        # Once a complete query contains the crossing field, all later fields are farther
        # away. The original nearest-prefix method cannot improve by extending the radius.
        # The bbox encloses the circular search at these latitudes; no nearer field is omitted.
        if continue_outside_tolerance and not truncated and (area>=target_ha or crossed):
            stop_reason='complete_nearest_prefix_outside_tolerance';break
        if continue_outside_tolerance and truncated and best is not None:
            stop_reason='larger_query_truncated';break
    if continue_outside_tolerance and best is not None:
        _,selected,union,best_radius=best
        truncated=False
    else:
        best_radius=history[-1]['radius_km'] if history else None
    area=union.area/10000
    return {"type":"FeatureCollection","features":selected,"metadata":{
        "source":"FTW 2e","attribution":"Fields of the World (FTW), CC-BY-4.0",
        "reference":{"latitude":lat,"longitude":lon},"year":year,"target_area_ha":target_ha,
        "selected_count":len(selected),"union_area_ha":round(area,4),"difference_ha":round(area-target_ha,4),
        "within_one_percent":abs(area-target_ha)<=target_ha*.01,"within_tolerance":abs(area-target_ha)<=target_ha*relative_tolerance,"search_history":history,
        "search_truncated":truncated,"selected_radius_km":best_radius,"stop_reason":stop_reason,"area_method":"local WGS84 Lambert azimuthal equal-area; union removes overlap",
        "selection_method":"whole fields ordered by distance from reference; nearest prefix approximates target",
        "warning":"Candidate agricultural fields only; ownership and project enrollment unverified. Zero candidates is not proof of absence."}}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--lat",type=float,required=True);p.add_argument("--lon",type=float,required=True)
    p.add_argument("--target-ha",type=float,default=200);p.add_argument("--year",type=int,default=2025)
    p.add_argument("--out",default="selected-parcels.geojson")
    a=p.parse_args()
    r=select(a.lat,a.lon,a.target_ha,a.year)
    Path(a.out).write_text(json.dumps(r,indent=2,allow_nan=False))
    print(json.dumps(r["metadata"],indent=2,allow_nan=False))
    if not r["features"]:raise SystemExit("No candidate fields recovered")
