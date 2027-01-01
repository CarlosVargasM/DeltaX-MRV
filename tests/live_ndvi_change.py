"""Two real dates over the bounding box of a few parcels of the first cooperative of the master."""
import json
from pathlib import Path
from engine.sentinel_ndvi import discover,process_scene
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from ndvi_change import compare
from master_aoi import area_of_interest
from shapely.geometry import box,mapping
_,territory=area_of_interest(parcels=3)
aoi=mapping(box(*territory.bounds))
scenes=discover(aoi,"2026-04-01","2026-04-30",100)
scenes.sort(key=lambda s:s["properties"].get("eo:cloud_cover",101))
valid=[]
for s in scenes[:8]:
    r=process_scene(s,aoi)
    if r["valid_pixels"] and all(s["properties"]["datetime"]!=x["properties"]["datetime"] for x in valid):valid.append(s)
    if len(valid)>=3:break
if len(valid)<2:raise RuntimeError("No two valid dates")
valid.sort(key=lambda s:s["properties"]["datetime"])
# Zero tolerance only tests the sign of numerical change, not an agronomic threshold.
out=compare(valid[0],valid[-1],aoi,0,"ndvi-change-smoke.json")
assert out["comparable_ha"]>0
assert abs(sum(out["hectares"].values())-out["sampled_aoi_ha"])<1e-8
print(json.dumps({k:out[k] for k in ("dates","scenes","hectares","sampled_aoi_ha","comparable_ha")},indent=2))
