"""Evidence-separated vegetation typology; never verifies species or biomass from proxy classes."""
from collections import Counter
import numpy as np
from parameters import load
D=load()
P={r["parameter"]:r["value"] for r in D["vegetation_type_parameters"]}
RULES={r["vegetation_type"]:r for r in D["vegetation_type_rules"]}
MAP={(r["source"],r["source_class"]):r["vegetation_type"] for r in D["vegetation_reference_classes"]}
def source_type(source,value):
    return MAP.get((source,int(value))) if np.isfinite(value) and float(value).is_integer() else None

def candidate(scl,blocked=False,wc=None,io=None,io_year=None,observation_year=None):
    # Future annual products must never be used in historical observations.
    a=source_type("WC",wc) if wc is not None and observation_year is not None and int(P["worldcover_year"])<observation_year else None
    b=source_type("IO",io) if io is not None and io_year is not None and observation_year is not None and io_year<observation_year else None
    refs={k:v for k,v in (("WC",a),("IO",b)) if v is not None}
    if blocked or not np.isfinite(scl) or scl not in (4,5,6,7,11):
        return "unavailable",refs
    if scl in (6,11):return "nonvegetation_candidate",refs
    if scl==7:return "vegetation_unresolved",refs
    usable={v for v in refs.values() if v!="unavailable"}
    # Rangeland is broad, compatible with grass or shrubs but not a finer diagnosis.
    if "rangeland_unspecified" in usable and usable&{"grassland","shrubland"}:usable.discard("rangeland_unspecified")
    if len(usable)>1:return "vegetation_unresolved",refs
    if not usable:return "vegetation_unresolved",refs
    typ=next(iter(usable))
    if typ=="nonvegetation_candidate" and scl==4:return "vegetation_unresolved",refs
    # Non-vegetated/sparse SCL may coexist with a historical vegetated reference (e.g. dry or harvested crop).
    if scl==5 and typ!="nonvegetation_candidate":return "vegetation_unresolved",refs
    return typ,refs

def type_summary(scl,inside,blocked=None,wc=None,io=None,io_year=None,observation_year=None):
    a=np.asarray(scl);m=np.asarray(inside,bool)
    if a.shape!=m.shape:raise ValueError("Unaligned inputs")
    for x in (blocked,wc,io):
        if x is not None and x.shape!=a.shape:raise ValueError("Unaligned reference")
    counts=Counter()
    for iy,ix in zip(*np.where(m)):
        t,_=candidate(a[iy,ix],bool(blocked[iy,ix]) if blocked is not None else False,
                      wc[iy,ix] if wc is not None else None,io[iy,ix] if io is not None else None,io_year,observation_year)
        counts[t]+=1
    return {"type_required":P["type_required"]=="true","candidate_counts":dict(counts),
            "verified_type_pixels":0,"approved_model":P["model_status"],"status":"blocked_pending_type_evidence_and_model",
            "references":{"worldcover_year":int(P["worldcover_year"]) if wc is not None else None,"io_year":io_year if io is not None else None},
            "living_agb_t":None,"co2_stock_t":None}
