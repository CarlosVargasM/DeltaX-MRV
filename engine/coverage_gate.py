"""Mandatory per-pixel coverage screen. SCL is preliminary; no automatic verification."""
import numpy as np
from collections import Counter
from parameters import load
from vegetation_types import type_summary
D=load()
RULES={r["scl_code"]:r for r in D["coverage_screen_classes"]}
P={r["parameter"]:r["value"] for r in D["coverage_gate_parameters"]}
NODATA=-1
def screen_grid(scl,inside,additional_valid=None):
    scl=np.asarray(scl);inside=np.asarray(inside,dtype=bool)
    if scl.shape!=inside.shape:raise ValueError("Misaligned SCL")
    if additional_valid is not None and additional_valid.shape!=inside.shape:raise ValueError("Misaligned cloud mask")
    # Retain all pixels, including excluded spectral observations; preserve SCL.
    classes=np.full(scl.shape,NODATA,dtype=np.int16)
    for k in RULES:classes[inside&(scl==k)]=k
    blocked=np.zeros(inside.shape,bool)
    if additional_valid is not None:blocked=inside&np.isin(scl,[4,5])&~np.asarray(additional_valid,bool)
    return classes,blocked
def label(code,blocked=False):
    row=RULES.get(int(code))
    if blocked:return "cloud_or_quality_excluded","unavailable"
    return (row["candidate"],row["observation_status"]) if row else ("unknown","review_pending")
def summary(classes,blocked,inside,resolution_m):
    counts=Counter(label(k,b)[0] for k,b in zip(classes[inside],blocked[inside]))
    n=int(inside.sum())
    return {"classification_required":P["required"]=="true","version":"1.0",
            "grid_resolution_m":resolution_m,"scl_native_m":int(P["scl_native_m"]),
            "classified_pixels":n,"candidate_counts":dict(counts),"independently_verified_pixels":0,
            "verified_biomass_eligible_pixels":0,"verified_biomass_status":"blocked_pending_cover_quality_and_model",
            "vegetation_type":type_summary(classes,inside,blocked),"cloud_qc_available":None,"living_agb_t":None,"living_agb_co2_stock_t":None,
            "note":"SCL preliminary class for each grid pixel, not independent fine-resolution cover. No automatic biomass zero."}
def require_research_opt_in(allowed=None):
    # Compatibility entry point: research is permitted without opt-in.
    return None
def verified_product_status(assessment=None):
    # Accept the output of biomass_cover.assess_cover; never infer zero from missing data.
    if assessment is not None:
        import math
        biomass=assessment.get("living_agb_t")
        co2=assessment.get("living_agb_co2_stock_t")
        status=assessment.get("status")
        if status in ("validated_estimate","confirmed_zero_living_agb") and assessment.get("evidence_refs") and all(isinstance(v,(int,float)) and math.isfinite(v) and v>=0 for v in (biomass,co2)):
            return {"status":status,"approved_model":P["approved_model_status"],"biomass_t":biomass,"co2_stock_t":co2}
    return {"status":"blocked","reason":"No independently validated pixel coverage, vegetation type and applicable approved biomass model",
            "approved_model":P["approved_model_status"],"biomass_t":None,"co2_stock_t":None}
