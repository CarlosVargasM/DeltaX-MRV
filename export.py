"""Export scene metadata only, no parcel data or numeric observation payloads."""
import json,sqlite3,hashlib
from pathlib import Path
p=Path("archive/step13-native-pilot-2026-08.sqlite")
with sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True) as c:
    assert c.execute("pragma quick_check").fetchone()==("ok",)
    c.row_factory=sqlite3.Row
    features=[]
    for a in c.execute("""SELECT a.provider_product_id,a.observed_start,a.footprint_geojson,a.metadata_json
      FROM acquisitions a JOIN product_versions p ON p.id=a.product_version_id
      WHERE p.official_code='MSIL2A' AND EXISTS(SELECT 1 FROM satellite_observations o WHERE o.acquisition_id=a.id AND o.storage_kind IN ('scalar','vector','matrix','block'))"""):
        meta=json.loads(a["metadata_json"] or "{}")
        props=meta.get("properties") or {}
        features.append({"type":"Feature","id":a["provider_product_id"],"collection":"sentinel-2-l2a","geometry":json.loads(a["footprint_geojson"]),"properties":{"datetime":a["observed_start"],"platform":props.get("platform") or meta.get("platform"),"eo:cloud_cover":props.get("eo:cloud_cover",meta.get("CLOUDY_PIXEL_PERCENTAGE"))},"assets":{},"links":[]})
    assert features
out={"type":"FeatureCollection","source":"DeltaX-MRV","scope":"archived scene metadata only; no parcel-level coverage claim","archive_artifact":16785015973,"features":features}
Path("data").mkdir(exist_ok=True)
Path("data/scenes.json").write_text(json.dumps(out,separators=(",",":"),allow_nan=False))
print("SCENES",len(features))
