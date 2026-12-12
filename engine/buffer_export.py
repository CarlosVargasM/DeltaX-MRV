"""Export only previously calculated San Carlos own-model supports for the map.
No satellite acquisition or model execution. Output monthly GeoJSON; geometry is the
original native pixel clipped to the disjoint candidate group, not a point or H3 average.
"""
import argparse, hashlib, json, math, sqlite3
from pathlib import Path
from shapely.geometry import shape, mapping, box
from rasterio.warp import transform_geom
from san_carlos_monthly import groups, setup

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def export(source, folder, target):
    source, folder, target = Path(source), Path(folder), Path(target)
    db, params, _, cfg = setup()
    try:
        d = json.loads(source.read_text())
        j = json.loads((folder / "summary.json").read_text())
        source_hash = digest(source)
        if (d.get("metadata", {}).get("scope") != params["scope"]
            or d["metadata"].get("ownership") != "unverified"
            or len(d["features"]) != 881
            or j.get("scope") != params["scope"]
            or j.get("source_sha256") != source_hash
            or j.get("model") != "SQL056 v2" or j.get("configuration") != cfg
            or not params["start_month"] <= j["month"] <= params["end_month"]):
            raise ValueError("Archive scope, period or model mismatch")
        polys = {key: shape(transform_geom("EPSG:4326", "EPSG:32616", g))
                 for key, g in groups(d["features"])}
        accepted = {str(g["group"]):g for g in j["groups"] if g["status"] == "calculated"}
        features = []
        pixel_path = folder / "pixels.sqlite"
        if not pixel_path.is_file():
            raise FileNotFoundError(pixel_path)
        with sqlite3.connect(pixel_path.resolve().as_uri()+"?mode=ro", uri=True) as conn:
            for support, area, ndvi, b, c, co2, scene, day in conn.execute(
                    "SELECT support,area,ndvi,b,c,co2,scene,day FROM pixels ORDER BY support"):
                key,x,y,dx,dy = support.rsplit(":",4)
                x,y,dx,dy = map(float,(x,y,dx,dy))
                if key not in accepted or key not in polys or not all(math.isfinite(v) and v >= 0 for v in (area,ndvi,b,c,co2)):
                    raise ValueError("Invalid archived support")
                if dx <= 0 or dy >= 0 or area <= 0 or not scene or not day:
                    raise ValueError("Invalid grid/observation")
                clip = box(x,y+dy,x+dx,y).intersection(polys[key])
                if clip.is_empty or abs(clip.area/10000-area)>1e-7:
                    raise ValueError("Support geometry does not reproduce archived area")
                g = transform_geom("EPSG:32616","EPSG:4326",mapping(clip))
                features.append({"type":"Feature","id":support,"geometry":g,"properties":{
                    "area_ha":area,"ndvi":ndvi,"biomass_t":b,"carbon_t":c,"co2_t":co2,"scene":scene,"date":day}})
        if len(features) != j["pixels"]:
            raise ValueError("Pixel count mismatch")
        for field,summary in [("area_ha","area_valid_ha"),("biomass_t","biomass_t"),("carbon_t","carbon_t"),("co2_t","co2_t")]:
            total=math.fsum(f["properties"][field] for f in features)
            expected=j[summary]
            if expected is None and not features:continue
            if expected is None or not math.isclose(total,expected,abs_tol=1e-6,rel_tol=1e-8):
                raise ValueError("Archive total mismatch: "+field)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(json.dumps({"type":"FeatureCollection","metadata":{
            "scope":params["scope"],"ownership":"unverified","model":"SQL056 v2",
            "origin":"deltax_own_model","source_sha256":source_hash,
            "pixels_sha256":digest(pixel_path),"summary_sha256":digest(folder/"summary.json"),
            "month":j["month"],"partial":j["partial"],"cutoff":j["cutoff"],
            "status":j["status"],"pixels":len(features)},"features":features},
            ensure_ascii=False,allow_nan=False,separators=(",",":")))
        return len(features)
    finally:
        db.close()

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--source",required=True)
    p.add_argument("--folder",required=True)
    p.add_argument("--out",required=True)
    args=p.parse_args()
    print("Exported",export(args.source,args.folder,args.out),"archived supports")
