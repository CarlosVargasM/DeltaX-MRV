"""Independent direct-source audit of a pinned Sentinel-2 evidence bundle.
Use source pixel centres/window indexing, not the production WarpedVRT path.
No change to AOI, scenes, indicators, classification or operational data.
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.transform import Affine, rowcol
from rasterio.warp import transform
from rasterio.windows import Window

def direct_sample(href, crs, affine, shape):
    rr, cc = np.indices(shape)
    xx, yy = affine * (cc.ravel() + .5, rr.ravel() + .5)
    with rasterio.open(href) as src:
        if src.crs != crs:
            xx, yy = transform(crs, src.crs, xx, yy)
        r, c = rowcol(src.transform, xx, yy)
        r, c = np.asarray(r, dtype=int), np.asarray(c, dtype=int)
        inside = (r >= 0) & (r < src.height) & (c >= 0) & (c < src.width)
        out = np.full(r.shape, np.nan)
        if inside.any():
            r0, c0 = r[inside].min(), c[inside].min()
            r1, c1 = r[inside].max(), c[inside].max()
            data = src.read(1, window=Window(int(c0),int(r0),int(c1-c0+1),int(r1-r0+1)), masked=True).astype("float64").filled(np.nan)
            out[inside] = data[r[inside]-r0,c[inside]-c0]
    return out.reshape(shape)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("bundle", type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=json.loads((args.bundle/"spectral-territorial-report.json").read_text())
    expected={"S2B_T16PCA_20260301T162103_L2A","S2C_T16PCA_20260204T162626_L2A","S2C_T16PCA_20260214T162556_L2A"}
    expected_indices={"NDVI","EVI","SAVI","NDRE","NDMI","NBR"}
    assert {s["scene"] for s in report["results"]}==expected and len(report["results"])==3
    assert report["aoi"]=={"type":"Polygon","coordinates":[[[-88.203333,13.766750],[-88.193333,13.766750],[-88.193333,13.776750],[-88.203333,13.776750],[-88.203333,13.766750]]]}
    rows=[]; cache={}
    with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        for scene in report["results"]:
            assert set(scene["indicators"])==expected_indices and not scene["errors"]
            for name, info in scene["indicators"].items():
                path=args.bundle/"pixel-evidence"/info["pixel_audit"]["file"]
                assert hashlib.sha256(path.read_bytes()).hexdigest()==info["pixel_audit"]["sha256"]
                with np.load(path,allow_pickle=False) as a:
                    m=json.loads(a["metadata"].item())
                    assert m["scene"]==scene["scene"] and m["indicator"]==name
                    shape=tuple(m["grid_shape"]); affine=Affine(*m["affine"])
                    for key, href in info["assets"].items():
                        # Compare only the actual AOI; outside cells are not measurements.
                        ck=(href,m["crs"],tuple(m["affine"]),shape)
                        if ck not in cache: cache[ck]=direct_sample(href,m["crs"],affine,shape)
                        actual=cache[ck]; stored=a["scl" if key=="scl" else "source_dn_"+key]
                        domain=a["inside"].astype(bool)
                        equal=(actual==stored)|(np.isnan(actual)&np.isnan(stored))
                        mismatch=int(np.count_nonzero(domain&~equal))
                        rows.append({"scene":scene["scene"],"indicator":name,"band":key,"source":href,"compared_aoi_cells":int(domain.sum()),"dn_mismatches":mismatch})
    failures=sum(r["dn_mismatches"] for r in rows)
    result={"source_run_id":46791629284,"status":"passed" if not failures else "failed","band_comparisons":rows,"dn_mismatches":failures,"scope":"Direct re-read of the same source rasters and same AOI; does not validate classification or independent cloud mask."}
    args.out.write_text(json.dumps(result,indent=2))
    print(json.dumps(result))
    if failures: raise SystemExit("Source DN mismatch")
if __name__=="__main__": main()
