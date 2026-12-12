"""Regression of production mask and index engine against all original archived scenes."""
import json,sqlite3
from pathlib import Path
import numpy as np
from parameters import ndvi_filter_configuration,initialize
from cloud_quality import official_masks,config
from sentinel_indices import calculate
from cloud_scene import enabled
from pixel_audit import audit
def main():
    root=Path("monthly-source/monthly");filtered=Path("filtered-source")
    scenes=json.loads((root/"spectral-territorial-report.json").read_text())["results"]
    results=json.loads((filtered/"ndvi-corrected-results.json").read_text())["months"]
    rules,source=ndvi_filter_configuration()
    assert enabled() and source["activation"]=="principal_engine_default_same_scene_probability"
    assert source["zero_probability_policy"]=="valid_zero_with_same_scene_SCL_footprint"
    db=sqlite3.connect(filtered/"ndvi-corrected-pixels.sqlite")
    rows=[]
    for scene in scenes:
        entry=scene["indicators"]["NDVI"]
        m=scene["datetime"][:7];reference=next(x for x in results if x["month"]==m)
        with np.load(root/"pixel-evidence"/entry["pixel_audit"]["file"],allow_pickle=False) as z,np.load(filtered/(scene["scene"]+"-cloud-context.npz"),allow_pickle=False) as c:
            h,w=z["inside"].shape;halo=(c["scl"].shape[0]-h)//2;sl=np.s_[halo:halo+h,halo:halo+w]
            q=official_masks(c["scl"],c["probability"],c["nir"],10,reference["cloud_filters"]["solar_grid_azimuth"],config())
            for k,v in q.items():assert np.array_equal(v,c[k.replace("-","_")]),(m,k)
            valid=q["valid"][sl]&(z["scl"]==int(rules["eligible_scl"]))
            bands={"nir":z["reflectance_nir"],"red":z["reflectance_red"]}
            stats,pixels,raw=calculate("NDVI",bands,z["scl"],z["inside"],return_raw=True,additional_valid=valid)
            proof,*_=audit("NDVI",bands,z["scl"],z["inside"],raw,valid)
            assert proof["status"]=="passed"
            previous=db.execute("SELECT row,col,ndvi FROM pixels WHERE month=? AND status='calculated'",(m,)).fetchall()
            for y,x,n in previous:assert np.isclose(pixels[y,x],n,atol=1e-7,rtol=0)
            assert len(previous)==int(reference["pixels_by_status"]["calculated"])
            rows.append({"month":m,"valid_ndvi":stats["valid_pixels"],"reproduced_biomass_pixels":len(previous),"mask_mismatches":0,"arithmetic_mismatches":proof["calculation_mismatches"]})
    result={"scenes":len(rows),"rows":rows,"status":"passed","scope":"production array filters and NDVI, not new satellite acquisition; territorial specific filters pending"}
    Path("engine-filter-regression.json").write_text(json.dumps(result,indent=2))
    print("ENGINE_FILTER_REGRESSION "+json.dumps(result))
if __name__=="__main__":main()
