"""Actual pixel processing for Sentinel-2 L2A COG assets, not catalog-only."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import requests
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom, Resampling
from rasterio.vrt import WarpedVRT
from shapely.geometry import shape

STAC = "https://earth-search.aws.element84.com/v1/search"
COLLECTION = "sentinel-2-c1-l2a"  # Collection 1, reprocessed; no legacy fallback

def geometry(raw):
    if raw.get("type") == "Feature":
        raw = raw["geometry"]
    g = shape(raw)
    if g.geom_type not in ("Polygon", "MultiPolygon") or g.is_empty or not g.is_valid:
        raise ValueError("Valid WGS84 polygon required")
    w,s,e,n = g.bounds
    if not (-180 <= w < e <= 180 and -90 <= s < n <= 90 and e-w < 180):
        raise ValueError("Invalid or unsupported extent")
    return raw

def discover(aoi, start, end, limit=20):
    from urllib.parse import urljoin
    body = {"collections":[COLLECTION], "intersects":geometry(aoi),
            "datetime":f"{start}T00:00:00Z/{end}T23:59:59Z", "limit":limit}
    url, method = STAC, "POST"
    items, seen, visited = [], set(), set()
    while True:
        key = (method, url, json.dumps(body, sort_keys=True))
        if key in visited:
            raise ValueError("Repeated STAC pagination link")
        visited.add(key)
        r = requests.request(method, url, json=body if method == "POST" else None, timeout=60)
        r.raise_for_status()
        page = r.json()
        for item in page["features"]:
            if item.get("collection") != COLLECTION:
                raise ValueError("Unexpected Sentinel-2 collection")
            if item["id"] not in seen:
                seen.add(item["id"])
                items.append(item)
        link = next((x for x in page.get("links", []) if x.get("rel") == "next"), None)
        if link is None:
            return items
        url = urljoin(url, link["href"])
        method = link.get("method", "GET").upper()
        if method not in ("GET", "POST"):
            raise ValueError("Unsupported STAC pagination method")
        body = ({**body, **link.get("body", {})} if link.get("merge") else link.get("body", {})) if method == "POST" else {}

def physical(data, asset):
    b = asset["raster:bands"][0]
    if "scale" not in b or "offset" not in b:
        raise ValueError("Missing STAC radiometric scale/offset")
    return data.astype("float64") * b["scale"] + b["offset"]

def ndvi_stats(red, nir, scl, inside):
    # Only vegetation and non-vegetated land; exclude cloud, shadow, water,
    # snow, unclassified, saturated and nodata pixels.
    good = inside & np.isin(scl, [4,5]) & np.isfinite(red) & np.isfinite(nir)
    good &= (red >= 0) & (nir >= 0) & (red+nir > 0)
    v = (nir[good]-red[good])/(nir[good]+red[good])
    n = int(inside.sum())
    return {"aoi_pixels_in_scene":n, "valid_pixels":int(v.size),
        "valid_fraction":float(v.size/n) if n else None,
        "ndvi_mean":float(v.mean()) if v.size else None,
        "ndvi_min":float(v.min()) if v.size else None,
        "ndvi_max":float(v.max()) if v.size else None}

def process_scene(item, aoi):
    a = item["assets"]
    for k in ("red","nir","scl"):
        if k not in a:
            raise ValueError("Missing asset: "+k)
    # Read actual COG pixels, align NIR and SCL onto the red-band grid.
    with rasterio.Env(GDAL_HTTP_TIMEOUT="40", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(a["red"]["href"]) as ref:
            if not ref.crs:
                raise ValueError("Missing raster CRS")
            geom = transform_geom("EPSG:4326", ref.crs, geometry(aoi))
            win = geometry_window(ref,[geom])
            if win.width*win.height > 5_000_000:
                raise ValueError("AOI exceeds 5 million pixels; split the AOI")
            tr = ref.window_transform(win)
            red = physical(ref.read(1,window=win,masked=True).astype("float64").filled(np.nan),a["red"])
            def align(k):
                with rasterio.open(a[k]["href"]) as src:
                    with WarpedVRT(src,crs=ref.crs,transform=tr,width=int(win.width),
                                   height=int(win.height),resampling=Resampling.nearest) as vrt:
                        return vrt.read(1,masked=True).astype("float64").filled(np.nan)
            nir=physical(align("nir"),a["nir"])
            scl=align("scl")
            inside=geometry_mask([geom],out_shape=red.shape,transform=tr,invert=True)
            result=ndvi_stats(red,nir,scl,inside)
    return {"scene":item["id"],"datetime":item["properties"]["datetime"],
            "source":"Element84 Earth Search / Copernicus Sentinel-2 L2A",
            "assets":{k:a[k]["href"] for k in ("red","nir","scl")},
            "radiometry":{k:a[k]["raster:bands"][0] for k in ("red","nir")},
            "scl_allowed":[4,5],**result}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--aoi",required=True);p.add_argument("--start",required=True)
    p.add_argument("--end",required=True);p.add_argument("--out",default="ndvi-report.json")
    p.add_argument("--max-scenes",type=int,default=None)
    args=p.parse_args()
    start=datetime.strptime(args.start,"%Y-%m-%d");end=datetime.strptime(args.end,"%Y-%m-%d")
    if start>end or (args.max_scenes is not None and args.max_scenes<1):
        p.error("Invalid date range or scene limit")
    aoi=geometry(json.loads(Path(args.aoi).read_text()))
    scenes=discover(aoi,args.start,args.end)
    scenes.sort(key=lambda x:x["properties"].get("eo:cloud_cover") if isinstance(x["properties"].get("eo:cloud_cover"),(int,float)) else 101)
    report={"type":"pixel_ndvi_not_carbon_credits","aoi":aoi,"start":args.start,"end":args.end,
            "catalog":STAC,"retrieved_at":datetime.now(timezone.utc).isoformat(),
            "catalog_scene_count":len(scenes), "requested_max_scenes":args.max_scenes,"results":[],"errors":[]}
    for item in scenes[:args.max_scenes]:
        try:report["results"].append(process_scene(item,aoi))
        except Exception as e:report["errors"].append({"scene":item.get("id"),"error":str(e)})
    Path(args.out).write_text(json.dumps(report,indent=2,allow_nan=False))
    if not any(x["valid_pixels"] for x in report["results"]):
        raise SystemExit("No valid measured pixels; inspect report")
if __name__=="__main__":
    main()
