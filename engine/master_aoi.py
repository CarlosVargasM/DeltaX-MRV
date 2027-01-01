"""Area of interest taken from the DeltaX masters, for checks and command-line tools.

No territory, coordinate or area is written in the callers: they name a territory of the master,
or use the first cooperative, and receive its current geometry.
"""
import argparse,base64,gzip,hashlib,json
from pathlib import Path
from shapely.geometry import box,mapping,shape
from shapely.ops import unary_union
ROOT=Path(__file__).resolve().parents[1]

def territory_polygons(ident=None,root=ROOT):
    rows=json.loads((root/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))
    master=json.loads((root/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
    ident=ident or next(r["id"] for r in rows if r.get("entity_type")!="monitoring_site")
    if ident not in {r["id"] for r in rows}:raise ValueError("Not in the master: "+ident)
    if ident in master["additional_sites"]:return ident,[shape(master["additional_sites"][ident]["geometry"])]
    record=master["cooperatives"][ident]
    raw=gzip.decompress(base64.b64decode(record["geometry_gzip"],validate=True))
    if hashlib.sha256(raw).hexdigest()!=record["sha256"]:raise ValueError("Geometry digest mismatch: "+ident)
    return ident,[shape(f["geometry"]) for f in json.loads(raw)["features"]]

def parcel_collection(ident=None,root=ROOT):
    """Parcels of a territory with their identifiers, as the parcel engines read them.

    A cooperative keeps the candidate fields recorded in the master; a monitoring site is one parcel.
    """
    ident,polygons=territory_polygons(ident,root)
    master=json.loads((root/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
    if ident in master["additional_sites"]:
        site=master["additional_sites"][ident]
        area=round(geodesic_ha(polygons[0]),4)
        return {"type":"FeatureCollection","metadata":{"territory":ident,"union_area_ha":area,"geometry_sha256":geometry_sha256(ident,master)},"features":[{"type":"Feature","id":ident,"properties":{"selection_order":1,"computed_area_ha":area,"distance_to_field_m":0},"geometry":site["geometry"]}]}
    data=json.loads(gzip.decompress(base64.b64decode(master["cooperatives"][ident]["geometry_gzip"],validate=True)))
    data["metadata"]={**data["metadata"],"territory":ident,"geometry_sha256":geometry_sha256(ident,master)}
    return data

def geometry_sha256(ident,master):
    """Digest that identifies the geometry of a territory in every published series."""
    site=master["additional_sites"].get(ident)
    if site:return hashlib.sha256(json.dumps(site["geometry"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return master["cooperatives"][ident]["sha256"]

def geodesic_ha(polygon):
    from pyproj import Geod
    return abs(Geod(ellps="WGS84").geometry_area_perimeter(polygon)[0])/10000

def area_of_interest(ident=None,parcels=None,root=ROOT):
    """Union of the parcels; with a number, only those closest to the centre of the territory."""
    ident,polygons=territory_polygons(ident,root)
    if parcels:
        centre=unary_union(polygons).representative_point()
        polygons=sorted(polygons,key=lambda p:p.distance(centre))[:parcels]
    return ident,unary_union(polygons)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--territory",help="Identifier of the master; the first cooperative by default")
    p.add_argument("--parcels",type=int,help="Only this many parcels, for a quick check")
    p.add_argument("--format",choices=("geojson","bbox","parcels"),default="geojson");p.add_argument("--out")
    a=p.parse_args()
    if a.format=="parcels":
        data=parcel_collection(a.territory)
        if a.parcels:data["features"]=data["features"][:a.parcels]
        text=json.dumps(data);print(f"{data['metadata']['territory']}: {len(data['features'])} parcels")
        if a.out:
            Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(text,encoding="utf-8")
        else:print(text)
        return
    ident,g=area_of_interest(a.territory,a.parcels)
    text=",".join(f"{v:.6f}" for v in g.bounds) if a.format=="bbox" else json.dumps(mapping(box(*g.bounds) if g.geom_type not in ("Polygon","MultiPolygon") else g))
    Path(a.out).write_text(text,encoding="utf-8") if a.out else print(text)

if __name__=="__main__":main()
