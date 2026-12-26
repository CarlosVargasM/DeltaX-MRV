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
    p.add_argument("--format",choices=("geojson","bbox"),default="geojson");p.add_argument("--out")
    a=p.parse_args();ident,g=area_of_interest(a.territory,a.parcels)
    text=",".join(f"{v:.6f}" for v in g.bounds) if a.format=="bbox" else json.dumps(mapping(box(*g.bounds) if g.geom_type not in ("Polygon","MultiPolygon") else g))
    Path(a.out).write_text(text,encoding="utf-8") if a.out else print(text)

if __name__=="__main__":main()
