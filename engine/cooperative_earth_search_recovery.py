"""Monthly NDVI recovery using audited Earth Search Sentinel-2 rasters."""
import json
import math
import os
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from pyproj import Transformer
from rasterio.warp import transform_geom
from shapely.geometry import shape
from shapely.ops import transform

from formula_inputs import estimate
from pilot10_formula_execution import cell, read_grid
from san_carlos_monthly import groups, setup, sha
from sentinel_indices import process
from sentinel_ndvi import discover

AREA_CRS = "EPSG:32616"


def calculate_group(polygon, key, start, stop, db, config, threshold, limit, cache):
    area_geometry = shape(transform_geom("EPSG:4326", AREA_CRS, polygon))
    eligible_area = area_geometry.area / 10000
    observations = defaultdict(dict)
    totals = defaultdict(float)
    attempts = []
    candidates = discover(polygon, start.isoformat(), stop.isoformat(), limit=limit)
    if len(candidates) >= limit:
        raise ValueError("Earth Search catalogue truncated")
    for image in sorted(candidates, key=lambda x: x["properties"]["datetime"], reverse=True):
        folder = cache / key / image["id"]
        scene = process(image, polygon, threshold, str(folder / "pixel-evidence"), reference_context=False)
        indicator = scene["indicators"].get("NDVI", {})
        audit = indicator.get("pixel_audit", {})
        attempt = {"scene": scene["scene"], "audit": audit.get("status"),
                   "valid_pixels": audit.get("operational_pixels", 0)}
        attempts.append(attempt)
        if audit.get("status") != "passed":
            continue
        grid = read_grid(folder, scene, "NDVI")
        crs = grid["crs"].upper()
        if crs not in {"EPSG:32615", AREA_CRS}:
            continue
        affine = grid["tr"]
        # A single native grid and alignment per group prevent double counting.
        grid_id = (crs, affine.a, affine.e, round(affine.c % affine.a, 6),
                   round(affine.f % abs(affine.e), 6))
        project = None if crs == AREA_CRS else Transformer.from_crs(
            crs, AREA_CRS, always_xy=True).transform
        chosen = observations[grid_id]
        for row, col in np.argwhere(grid["mask"] & np.isfinite(grid["array"]) & (grid["array"] >= 0)):
            row, col = int(row), int(col)
            x, y = affine * (col, row)
            support = (round(x, 6), round(y, 6))
            if support in chosen:
                continue
            pixel = cell(grid, row, col)
            if project:
                pixel = transform(project, pixel)
            ha = pixel.intersection(area_geometry).area / 10000
            if ha <= 0:
                continue
            value = estimate(db, {"NDVI": float(grid["array"][row, col])}, ha, config)
            if value["status"] != "calculated":
                continue
            chosen[support] = (ha, value["biomass_t"], value["carbon_t"], value["co2_t"])
            totals[grid_id] += ha
        if totals[grid_id] >= eligible_area * threshold:
            break
    result = {"group": key, "area_ha": eligible_area, "attempts": attempts, "status": "no_data"}
    if not totals:
        return result
    best = max(totals, key=totals.get)
    coverage = totals[best] / eligible_area
    result["coverage"] = coverage
    if coverage > 1 + 1e-7:
        raise ValueError("Monthly native-grid support exceeds the candidate area")
    if coverage < threshold:
        return result
    sums = [math.fsum(values) for values in zip(*observations[best].values())]
    result.update(status="calculated", area_valid_ha=sums[0], biomass_t=sums[1],
                  carbon_t=sums[2], co2_t=sums[3], native_crs=best[0])
    return result


def main():
    cid = os.environ["COOPERATIVE"]
    months = json.loads(os.environ["MONTHS"])
    source = Path("prior/parcels.geojson")
    scope = json.loads(Path("manifest/scope.json").read_text())
    footprint = json.loads(source.read_text())
    assert scope["territory_id"] == cid + "-FTW-CANDIDATES" == footprint["metadata"]["scope"]
    assert sha(source) == scope["sha256"]
    db, _, params, model = setup()
    threshold, limit = float(params["min_coverage"]), int(params["catalogue_limit"])
    partitioned = list(groups(footprint["features"]))
    out = Path("earth-search-recovery")
    out.mkdir(exist_ok=True)
    for month in months:
        begin = date.fromisoformat(month + "-01")
        next_month = begin.replace(year=begin.year + (begin.month == 12), month=begin.month % 12 + 1)
        stop = min(date.today(), next_month - timedelta(days=1))
        parts = []
        for key, polygon in partitioned:
            try:
                parts.append(calculate_group(polygon, key, begin, stop, db, model, threshold,
                                             limit, out / "audit" / month))
            except Exception as error:
                print(cid, month, key, type(error).__name__, flush=True)
                parts.append({"group": key, "status": "processing_error", "error_type": type(error).__name__})
        valid = [p for p in parts if p["status"] == "calculated"]
        row = {"cooperative_id": cid, "month": month, "geometry_sha256": scope["sha256"],
               "scope": scope["territory_id"], "model": "SQL056 v2",
               "source": "Earth Search Sentinel-2 monthly NDVI mosaic",
               "cutoff": stop.isoformat(), "partial": stop != next_month - timedelta(days=1),
               "status": "calculated" if valid else ("processing_error" if any(
                   p["status"] == "processing_error" for p in parts) else "no_data"),
               "groups": parts}
        for field in ("area_valid_ha", "biomass_t", "carbon_t", "co2_t"):
            row[field] = math.fsum(p[field] for p in valid) if valid else None
        (out / (month + ".json")).write_text(json.dumps(row, ensure_ascii=False, allow_nan=False))
        print(cid, month, row["status"], row["co2_t"], flush=True)


if __name__ == "__main__":
    main()
