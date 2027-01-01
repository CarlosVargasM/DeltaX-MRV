"""Negative index review: preserve raw values; report evidence, not inferred land cover."""
import numpy as np
from parameters import load
P={r["parameter"]:r["value"] for r in load()["negative_review_parameters"]}

def screen(name, pixels, scl, inside, den, num, keys, bands, range_kind):
    neg=inside & np.isfinite(pixels) & (pixels<P["negative_trigger"])
    n=int(neg.sum())
    values=pixels[neg]
    if n:
        check=np.divide(num[neg],den[neg])
        delta=np.abs(check-values)
        unstable=~np.isfinite(check) | (den[neg]<=P["denominator_min"]) | (delta>P["recalculation_tolerance"])
    else:
        unstable=np.array([],dtype=bool)
    outside=inside & np.isfinite(pixels) & ((pixels<P["normalized_range_min"]) | (pixels>P["normalized_range_max"]))
    return {"negative_pixels":n,"negative_scl_counts":{str(int(k)):int((neg & (scl==k)).sum()) for k in np.unique(scl[neg]) if np.isfinite(k)},
            "arithmetic_screen_failures":int(unstable.sum()),"outside_range_pixels":int(outside.sum()),"range_kind":range_kind,
            "status":"review_pending" if n or outside.any() else "no_negative_or_range_alert",
            "review_codes":["NR-01","NR-02","NR-03","NR-04","NR-05","NR-06"] if n or outside.any() else [],
            "surface_cause":None,"confirmed_for_verified_biomass":False if n or outside.any() else None,
            "note":"Arithmetic check uses the same aligned inputs; independent raw-source audit, coverage identification, diagnostic filters and temporal comparison remain necessary."}

def decision(*,source_verified,formula_verified,surface_verified,filters_reviewed,temporal_reviewed,cause,evidence_refs,exclude_for_purpose=False):
    """Final disposition only with all six evidence gates; does not change index values."""
    if not all(v is True for v in (source_verified,formula_verified,surface_verified,filters_reviewed,temporal_reviewed)) or not isinstance(cause,str) or not cause.strip() or not evidence_refs or not all(isinstance(x,str) and x.strip() for x in evidence_refs):
        return "review_pending"
    return "excluded_for_documented_purpose" if exclude_for_purpose else "accepted_with_evidence"
