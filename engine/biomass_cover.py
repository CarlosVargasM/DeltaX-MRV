"""Evidence-gated living aboveground biomass rules; never modify spectral indices."""
import math
from parameters import load

def assess_cover(cover, *, quality_valid=False, surface_verified=False, whole_unit_verified=False,
                 evidence_refs=(), model_validated=False, biomass_t=None, carbon_fraction=.47, registry=None):
    registry=load() if registry is None else registry
    rules={r["cover"]:r for r in registry["biomass_cover_rules"]}
    rule=rules.get(cover,rules["unknown"])
    action=rule["biomass_action"]
    result={"cover":cover,"rule":rule["code"],"status":"not_available","living_agb_t":None,
            "living_agb_carbon_t":None,"living_agb_co2_stock_t":None,"evidence_refs":list(evidence_refs or ()),
            "soil_carbon_t":None,"dead_wood_carbon_t":None}
    if not math.isfinite(carbon_fraction) or not 0<carbon_fraction<=1:raise ValueError("Invalid carbon fraction")
    evidence=bool(evidence_refs) and all(isinstance(x,str) and x.strip() for x in evidence_refs)
    if action=="unavailable":return result
    if quality_valid is not True or surface_verified is not True or not evidence:
        result["status"]="review_pending";return result
    if action=="zero":
        if whole_unit_verified is not True:
            result["status"]="review_pending";return result
        value=0.;result["status"]="confirmed_zero_living_agb"
    else:
        if model_validated is not True or biomass_t is None or not math.isfinite(biomass_t) or biomass_t<0:
            result["status"]="review_pending";return result
        value=float(biomass_t);result["status"]="validated_estimate"
    result.update(living_agb_t=value,living_agb_carbon_t=value*carbon_fraction,living_agb_co2_stock_t=value*carbon_fraction*44/12)
    return result

def compare_cover(previous,current,*,same_support=False,registry=None):
    registry=load() if registry is None else registry
    if same_support is not True or any(r.get("living_agb_t") is None for r in (previous,current)):
        return {"status":"not_comparable","change_living_agb_t":None,"change_living_agb_co2_stock_t":None}
    rule=next((r for r in registry["biomass_cover_transitions"] if r["previous_cover"]==previous["cover"] and r["current_cover"]==current["cover"]),None)
    return {"status":"comparable_stock_change","interpretation":rule["interpretation"] if rule else "Cambio de existencias; verificar causa.",
            "change_living_agb_t":current["living_agb_t"]-previous["living_agb_t"],
            "change_living_agb_co2_stock_t":current["living_agb_co2_stock_t"]-previous["living_agb_co2_stock_t"]}
