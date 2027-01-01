"""Internal GEDI freshness gate. This is a policy helper, not a source downloader."""
from datetime import date
from parameters import load

def assess_gedi(source_code, acquisition_date, target_date, quality_valid=False, registry=None):
    """ISO UTC calendar dates; quality_valid must come from an independent quality check."""
    registry=load() if registry is None else registry
    policy=next(r for r in registry["biomass_freshness_parameters"] if r["source_code"]==source_code)
    target=date.fromisoformat(target_date)
    age=None
    if acquisition_date is None:
        status="missing"
    else:
        try:
            acquired=date.fromisoformat(acquisition_date)
            age=(target-acquired).days
            if age<0: status="future"
            elif age>policy["max_age_days"]: status="stale"
            elif quality_valid is not True: status="invalid_quality"
            else: status="fresh_valid"
        except (ValueError,TypeError):
            status="invalid_date"
    return {"status":status,"age_days":age,"max_age_days":policy["max_age_days"],
            "use_as_current_reference":status=="fresh_valid",
            "fallback_sources":[] if status=="fresh_valid" else [r["source_code"] for r in registry["biomass_fallback_sources"] if r["source_code"]!=source_code],
            "fallback_is_not_validated_biomass":True}
