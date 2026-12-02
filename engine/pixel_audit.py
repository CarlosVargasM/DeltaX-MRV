"""Independent per-pixel recalculation and reproducible evidence (not classification)."""
import hashlib,json,re
from pathlib import Path
import numpy as np
from parameters import load,spectral_configuration
CONFIG={r["parameter"]:r["value"] for r in load()["negative_review_parameters"]}
SPECS,ALLOWED=spectral_configuration()
def audit(name,bands,scl,inside,pixels,cloud_valid=None):
    keys=SPECS[name][2]
    n=np.asarray(bands["nir"],dtype=np.float64)
    other=np.asarray(bands[keys[1]],dtype=np.float64)
    with np.errstate(divide="ignore",invalid="ignore",over="ignore"):
        if name=="EVI":
            denominator=1+n+6*other-7.5*bands["blue"]
            predicted=(n-other)/denominator*2.5
        elif name=="SAVI":
            denominator=.5+n+other
            predicted=(n-other)/denominator*1.5
        else:
            denominator=other+n
            predicted=np.divide(n-other,denominator)
    mask=np.asarray(inside,bool)&np.isin(scl,ALLOWED)
    if cloud_valid is not None:mask &= cloud_valid
    for k in keys:mask &= np.isfinite(bands[k]) & (bands[k]>=0)
    mask &= np.isfinite(denominator)&(denominator>CONFIG["denominator_min"])&np.isfinite(predicted)
    actual=np.isfinite(pixels)
    joint=actual&mask
    expected=np.where(mask,predicted,np.nan)
    delta=np.where(joint,np.abs(pixels-expected),np.nan)
    mismatched=int(np.count_nonzero(actual!=mask))
    differing=int(np.count_nonzero(joint&(delta>CONFIG["recalculation_tolerance"])))
    bounded=name in ("NDVI","NDRE","NDMI","NBR")
    out_of_range=int(np.count_nonzero(actual&((pixels<CONFIG["normalized_range_min"])|(pixels>CONFIG["normalized_range_max"])))) if bounded else None
    count=int(joint.sum())
    report={"status":"passed" if count and not mismatched and not differing and not out_of_range else "failed",
        "pixels_inside":int(inside.sum()),"compared_pixels":count,"mask_mismatches":mismatched,
        "calculation_mismatches":differing,"mathematical_range_violations":out_of_range,
        "max_absolute_difference":float(np.nanmax(delta)) if count else None,
        "tolerance":CONFIG["recalculation_tolerance"],"negative_valid_pixels":int(np.count_nonzero(actual&(pixels<0))),
        "scope":"arithmetic and mask only; not independent source or land cover validation"}
    return report,expected,delta,mask
def save(directory,scene,name,bands,raw,scl,inside,pixels,transform,crs,cloud_valid=None,calculation_pixels=None):
    report,expected,delta,mask=audit(name,bands,scl,inside,pixels,cloud_valid)
    root=Path(directory);root.mkdir(parents=True,exist_ok=True)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+",scene) or scene in (".",".."):raise ValueError("Invalid scene ID")
    target=root/(scene+"_"+name+".npz")
    metadata={"scene":scene,"indicator":name,"formula":SPECS[name][3],"crs":str(crs),"affine":list(transform)[:6],"grid_shape":list(inside.shape),"cloud_mask_available":cloud_valid is not None,"coordinate_rule":"row and column center via affine transform"}
    eligible=np.isfinite(pixels)&(pixels>=CONFIG["calculation_minimum"])
    operational=np.where(eligible,pixels,np.nan)
    if calculation_pixels is not None and (calculation_pixels.shape!=pixels.shape or not np.array_equal(calculation_pixels,operational,equal_nan=True)):
        raise ValueError("Operational negative exclusion mismatch")
    report["operational_pixels"]=int(eligible.sum())
    report["excluded_negative_pixels"]=int((np.isfinite(pixels)&~eligible).sum())
    fields={"operational":operational,"operational_valid":eligible,"metadata":np.asarray(json.dumps(metadata)),"inside":inside,"scl":scl,"actual":pixels,"expected":expected,"absolute_difference":delta,"expected_valid":mask}
    if cloud_valid is not None:fields["cloud_valid"]=cloud_valid
    for k in SPECS[name][2]:
        fields["reflectance_"+k]=bands[k]
        fields["source_dn_"+k]=raw[k]
    np.savez_compressed(target,**fields)
    report.update({"file":target.name,"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),"bytes":target.stat().st_size})
    return report
