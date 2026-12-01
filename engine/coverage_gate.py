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
def require_research_opt_in(allowed):
    if P["allow_exploratory_by_default"]!="true" and allowed is not True:
        raise RuntimeError("Verified biomass/CO2 blocked: independent coverage and approved model missing. Explicit --experimental required for research only.")
def verified_product_status():
    return {"status":"blocked","reason":"No independently validated pixel coverage, vegetation type and applicable approved biomass model",
            "approved_model":P["approved_model_status"],"biomass_t":None,"co2_stock_t":None}
