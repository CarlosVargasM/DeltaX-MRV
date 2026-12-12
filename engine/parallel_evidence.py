"""Parallel evidence streams; no promotion of contextual labels to verified cover."""
from collections import Counter
import numpy as np
from parameters import load
from vegetation_types import candidate
from territorial_surfaces import RULES,classify
from marn_vegetation import ID_TO_LABEL,ID_TO_TYPE
P={r["parameter"]:r["value"] for r in load()["parallel_evidence_parameters"]}
def examine(scl,inside,blocked,wc,io,io_year,year,mixed,marn,surfaces):
    total=surfaces["total"]["m2"]
    tolerance=max(float(P["area_closure_tolerance_m2"]),total*float(P["area_closure_relative"]))
    residuals={k:abs(total-sum(r["m2"] for r in surfaces[k].values())) for k in ("classes","cultivation_groups")}
    if any(v>tolerance for v in residuals.values()):raise ValueError("Territorial area does not close")
    cross=Counter();coffee=Counter();infra=Counter();types=Counter()
    for y,x in zip(*np.where(inside)):
        typ=classify(scl[y,x],blocked[y,x],wc[y,x] if wc is not None else None,io[y,x] if io is not None else None,io_year,year,bool(mixed[y,x]) if mixed is not None else False)
        label=ID_TO_LABEL.get(int(marn[y,x]),"unknown") if marn is not None else "unavailable"
        mtype=ID_TO_TYPE.get(int(marn[y,x]),"unknown") if marn is not None else "unknown"
        types[typ]+=1
        cross[(typ,label)]+=1
        if mtype=="coffee_unspecified" or typ in ("coffee_unspecified","coffee_sun","coffee_shade"):
            coffee[(typ,label)]+=1
        if label in ("Tejido edificado continuo","Tejido edificado discontinuo") or typ in ("nonvegetation_candidate","roof_building","road_paved","road_unpaved","path","parking","impervious_other"):
            infra[(typ,label)]+=1
    def rows(c):return [{"candidate":k[0],"official_context_label":k[1],"pixels":v} for k,v in sorted(c.items())]
    return {
        "step_2":{"status":"arithmetic_passed_classification_unverified","area_closure_residual_m2":residuals,"tolerance_m2":tolerance,"cultivation_groups":surfaces["cultivation_groups"]},
        "step_3":{"status":"context_contrast_only","candidate_counts":dict(types),"marn_cross_tab":rows(cross),"marn_policy":P["marn_policy"],"verified_type_pixels":None},
        "step_4":{"status":"shade_reference_required","coffee_context":rows(coffee),"coffee_shade_m2":None,"coffee_sun_m2":None,"policy":P["coffee_shade_policy"],"note":"No context matches does not prove coffee absence."},
        "step_5":{"status":"official_geometry_required","built_context":rows(infra),"verified_roof_m2":None,"verified_road_m2":None,"policy":P["infrastructure_policy"],"note":"Independent of OpenStreetMap; contextual built cover is not infrastructure geometry."}
    }
