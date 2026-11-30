"""H3 pixel partition and parcel roll-up, using native-resolution QA-masked raster maps.
Geometry areas and pixel-sampled areas are kept separate. No carbon inference."""
import argparse,json,math
from pathlib import Path
from collections import defaultdict,Counter
import h3,numpy as np,rasterio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from pyproj import Geod,Transformer
from shapely.geometry import shape,Polygon,mapping
from shapely.ops import unary_union,orient
from sentinel_indices import SPECS
GEOD=Geod(ellps="WGS84")
def area(g):
    if g.geom_type=="Polygon":return abs(GEOD.geometry_area_perimeter(orient(g,1))[0])/10000
    if hasattr(g,"geoms"):return sum(area(p) for p in g.geoms)
    return 0.
def cell_polygon(c):return Polygon([(lon,lat) for lat,lon in h3.cell_to_boundary(c)])
def intersections(f,res):
    g=shape(f["geometry"])
    cells=h3.h3shape_to_cells_experimental(h3.geo_to_h3shape(f["geometry"]),res,contain="overlap")
    parts={}
    for c in sorted(cells):
        clipped=g.intersection(cell_polygon(c))
        ha=area(clipped)
        if ha>1e-10:parts[c]={"geometry":mapping(clipped),"area_ha":ha,"indices":{}}
    total=area(g)
    if not math.isclose(sum(p["area_ha"] for p in parts.values()),total,rel_tol=1e-4,abs_tol=1e-6):
        raise ValueError("H3 intersection area does not reconcile")
    return parts,total
def summarize(total,n,s,minimum=5,coverage=.70,suspect=False):
    frac=n/total if total else None
    q="radiometry_review_required" if suspect else "passes_coverage_screen" if n>=minimum and frac is not None and frac>=coverage else "insufficient"
    return {"aoi_pixels":total,"valid_pixels":n,"sum":s,"mean":s/n if n else None,"valid_fraction":frac,"quality":q}
def partition(path,f,parts,res,meta):
    with rasterio.open(path) as r:
        a=r.read(1,masked=True).astype("float64").filled(np.nan)
        inside=geometry_mask([transform_geom("EPSG:4326",r.crs,f["geometry"])],out_shape=a.shape,transform=r.transform,invert=True)
        if np.any(np.isfinite(a)&~inside):raise ValueError("Raster pixels outside parcel")
        iy,ix=np.nonzero(inside)
        x,y=rasterio.transform.xy(r.transform,iy,ix,offset="center")
        lon,lat=Transformer.from_crs(r.crs,"EPSG:4326",always_xy=True).transform(x,y)
        counts=defaultdict(lambda:[0,0,0.])
        for j,k,la,lo in zip(iy,ix,lat,lon):
            c=h3.latlng_to_cell(float(la),float(lo),res)
            if c not in parts:raise ValueError("Pixel center not in H3 intersection")
            q=counts[c];q[0]+=1
            if np.isfinite(a[j,k]):q[1]+=1;q[2]+=float(a[j,k])
        suspect=meta.get("radiometry_status")=="review_required" or meta.get("quality")=="radiometry_review_required"
        for c in parts:
            parts[c]["indices"][meta["indicator"]]={**summarize(*counts[c],suspect=suspect),"scene":meta["scene"],"date":meta["date"],"resolution_m":meta["resolution_m"]}
        sums=[sum(v[i] for v in counts.values()) for i in range(3)]
        result=summarize(*sums,suspect=suspect)
        if sums[0]!=meta["aoi_pixels"] or sums[1]!=meta["valid_pixels"] or (sums[1] and not math.isclose(result["mean"],meta["mean"],abs_tol=1e-6)):
            raise ValueError("Parcel roll-up differs from source native pixels")
        return {**result,"scene":meta["scene"],"date":meta["date"],"resolution_m":meta["resolution_m"]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--parcels",required=True);p.add_argument("--reports",required=True);p.add_argument("--out-dir",required=True);p.add_argument("--resolution",type=int,default=10);a=p.parse_args()
    if not 8<=a.resolution<=11:p.error("Use H3 resolution 8–11")
    fs=json.loads(Path(a.parcels).read_text())["features"];source={};paths={}
    for report in Path(a.reports).rglob("spectral-*.json"):
        for row in json.loads(report.read_text())["results"]:
            k=row["parcel_id"]
            if k in source:raise ValueError("Duplicate parcel")
            source[k]=row;paths[k]=report.parent/"maps"
    if set(source)!={str(f["id"]) for f in fs}:raise ValueError("Incomplete parcel reports")
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    units=[];parcels=[];counts={n:Counter() for n in SPECS};cell_counts={n:Counter() for n in SPECS};errors=[]
    for f in fs:
        pid=str(f["id"]);parts,ha=intersections(f,a.resolution);roll={}
        for n in SPECS:
            m=source[pid]["indices"].get(n,{})
            if not m.get("raster_file"):
                roll[n]={"quality":"no_raster"};counts[n]["no_raster"]+=1
                for part in parts.values():part["indices"][n]={"quality":"no_raster"}
                cell_counts[n]["no_raster"]+=len(parts);continue
            try:
                roll[n]=partition(paths[pid]/m["raster_file"],f,parts,a.resolution,{**m,"indicator":n})
            except Exception as e:
                errors.append({"parcel_id":pid,"indicator":n,"error":str(e)});roll[n]={"quality":"processing_error"}
                for part in parts.values():part["indices"][n]={"quality":"processing_error"}
            counts[n][roll[n]["quality"]]+=1
            for part in parts.values():cell_counts[n][part["indices"][n]["quality"]]+=1
        parcels.append({"parcel_id":pid,"area_ha":ha,"cell_count":len(parts),"indices":roll})
        for c,part in parts.items():
            units.append({"type":"Feature","id":pid+"|"+c,"geometry":part["geometry"],"properties":{"parcel_id":pid,"h3_id":c,"area_ha":part["area_ha"],"indices":part["indices"]}})
    # Cross-parcel overlap must not be silently added; report the geometric union separately.
    union_ha=area(unary_union([shape(f["geometry"]) for f in fs]));sum_ha=sum(p["area_ha"] for p in parcels)
    summary={"parcels":len(parcels),"hex_parcel_units":len(units),"unique_h3_cells":len({u["properties"]["h3_id"] for u in units}),"resolution":a.resolution,"sum_parcel_area_ha":sum_ha,"union_area_ha":union_ha,"overlap_ha":max(0.,sum_ha-union_ha),"parcel_quality":{n:dict(v) for n,v in counts.items()},"hex_quality":{n:dict(v) for n,v in cell_counts.items()},"errors":errors,"method":"Native pixel centers assigned once to H3 within each parcel; parcel mean weighted by valid pixel count. Exact clipped geodesic geometry area tracked separately. Same scene per indicator within parcel. No cross-parcel totals of pixels or carbon."}
    (out/"hexagons.geojson").write_text(json.dumps({"type":"FeatureCollection","features":units,"metadata":summary},allow_nan=False))
    (out/"parcel-rollup.json").write_text(json.dumps({"summary":summary,"results":parcels},allow_nan=False))
    (out/"summary.json").write_text(json.dumps(summary,allow_nan=False))
    print(json.dumps({**summary,"errors":errors[:5]},allow_nan=False))
    if errors:raise SystemExit("H3 reconciliation errors")
if __name__=="__main__":main()
