"""DeltaX calculation primitives. Input biomass in tonnes and dimensionless change.
No temporal aggregation, no inferred conversion of spectral indices into mass.
"""
import math
INDICATORS=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
def finite(x):
    return isinstance(x,(float,int)) and not isinstance(x,bool) and math.isfinite(x)
def pixel_changes(current,historical):
    return {k:current[k]-historical[k] if finite(current.get(k)) and finite(historical.get(k)) else None for k in INDICATORS}
def carbon_change(biomass_t,change_factor):
    if not finite(biomass_t) or biomass_t<0:raise ValueError("Invalid biomass")
    keys=("biomass_t","carbon_t","co2_t","increment_biomass_t","increment_co2_t")
    if change_factor is None:return dict.fromkeys(keys)
    if not finite(change_factor):raise ValueError("Invalid change factor")
    increment=biomass_t*max(0,change_factor)
    b=biomass_t+increment
    return dict(zip(keys,(b,b*.47,b*.47*44/12,increment,increment*.47*44/12)))
