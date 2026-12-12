"""Area accounting for any AOI; candidate land cover, not verified cultivation or biomass."""
from collections import defaultdict
import numpy as np
from pyproj import CRS
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union
from parameters import load
from vegetation_types import candidate

D=load()
RULES={r["vegetation_type"]:r for r in D["territorial_surface_classes"]}
P={r["parameter"]:r["value"] for r in D["territorial_surface_parameters"]}

def classify(scl,blocked,wc=None,io=None,io_year=None,observation_year=None,mixed=False):
    if blocked:
        return "unavailable"
    if scl==6:
        return "water_candidate"
    if scl==11:
        return "snow_ice_candidate"
    typ,_=candidate(scl,blocked,wc,io,io_year,observation_year)
    return "vegetation_unresolved" if mixed and typ!="unavailable" else typ

def summarize(aoi,crs,tr,scl,inside,blocked,wc=None,io=None,io_year=None,observation_year=None,mixed=None):
    """AOI already transformed into raster CRS; unknown is the unclassified remainder."""
    proj=CRS.from_user_input(crs)
    if not proj.is_projected or any(abs(a.unit_conversion_factor-1)>1e-9 for a in proj.axis_info[:2]):
        raise ValueError("Projected metric CRS required")
    g=shape(aoi)
    if g.geom_type not in ("Polygon","MultiPolygon") or not g.is_valid or g.is_empty or g.area<=0:
        raise ValueError("Invalid territorial AOI")
    a=np.asarray(scl); mask=np.asarray(inside,bool); blocked=np.asarray(blocked,bool)
    if a.ndim!=2 or a.shape!=mask.shape or a.shape!=blocked.shape:
        raise ValueError("Unaligned territory grids")
    for x in (wc,io,mixed):
        if x is not None and x.shape!=a.shape:raise ValueError("Unaligned reference")
    areas=defaultdict(float); groups=defaultdict(float); n=defaultdict(int)
    total=float(g.area)
    for y,x in zip(*np.where(mask)):
        cell=Polygon([tr*(x,y),tr*(x+1,y),tr*(x+1,y+1),tr*(x,y+1)])
        weight=float(g.intersection(cell).area)
        if weight<=0:continue
        typ=classify(a[y,x],blocked[y,x],wc[y,x] if wc is not None else None,
                     io[y,x] if io is not None else None,io_year,observation_year,
                     bool(mixed[y,x]) if mixed is not None else False)
        row=RULES.get(typ,RULES["vegetation_unresolved"])
        areas[row["surface_class"]]+=weight;groups[row["cultivation_group"]]+=weight;n[row["surface_class"]]+=1
    remainder=total-sum(areas.values())
    if remainder < -max(1e-6,total*1e-9):raise ValueError("Area accounting exceeds AOI")
    if remainder>0:
        areas["unknown"]+=remainder;groups["undetermined"]+=remainder
    def units(v):return {"m2":v,"ha":v/10000,"percent":v/total*100}
    return {"status":P["verification_status"],"area_method":P["area_method"],"crs":proj.to_string(),
            "total":units(total),"classes":{k:{**units(v),"classified_centers":n[k]} for k,v in sorted(areas.items())},
            "cultivation_groups":{k:units(groups[k]) for k in ("crop_candidate","noncrop_vegetated_candidate","noncrop_nonvegetated_candidate","undetermined")},
            "verified_crop_area_m2":None,"verified_noncrop_area_m2":None,
            "unclassified_boundary_m2":max(0,remainder),
            "note":"Projected cell/AOI intersections allocate candidate classes, not independently verified ground-cover fractions. No inferred infrastructure or biomass zero."}

def reference_polygon_areas(aoi,crs,features,reference_date,observation_date,source):
    """Separate accounting for authorized dated official vector references supplied by operator.
    Does not establish coverage completeness or override raster classes.
    """
    from datetime import date
    if date.fromisoformat(reference_date)>date.fromisoformat(observation_date):raise ValueError("Future reference")
    proj=CRS.from_user_input(crs)
    if not proj.is_projected or any(abs(a.unit_conversion_factor-1)>1e-9 for a in proj.axis_info[:2]):raise ValueError("Metric CRS required")
    g=shape(aoi)
    if not g.is_valid or g.is_empty or g.geom_type not in ("Polygon","MultiPolygon") or g.area<=0:raise ValueError("Invalid AOI")
    if not source or not str(source).strip():raise ValueError("Source provenance required")
    allowed=set(P["infrastructure_classes"].split(",")); by=defaultdict(list); rejected=0
    for f in features:
        typ=f.get("properties",{}).get("surface_class")
        if typ not in allowed or not f.get("geometry"):rejected+=1;continue
        h=shape(f["geometry"])
        if h.geom_type not in ("Polygon","MultiPolygon") or not h.is_valid or h.is_empty:rejected+=1;continue
        h=h.intersection(g)
        if h.area>0:by[typ].append(h)
    dissolved={k:unary_union(v) for k,v in by.items()}
    rows={}
    for k,h in dissolved.items():
        others=[v for j,v in dissolved.items() if j!=k]
        unique=h.difference(unary_union(others)) if others else h
        rows[k]=float(unique.area)
    union=float(unary_union(list(dissolved.values())).area) if dissolved else 0.0
    return {"status":"reference_only_not_verified","source_declared":source,"reference_date":reference_date,
            "classes_m2":rows,"overlap_unresolved_m2":max(0,union-sum(rows.values())),
            "outside_reference_m2":max(0,float(g.area)-union),"rejected_features":rejected,
            "note":"Input source authorization and geometry CRS must be checked independently; line widths not inferred. Outside references means unknown, not absence."}
