"""SQL-owned coefficients, no default calibration, explicit missing-data result."""
import math,json
from formula_engine import calculate
INDICES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
def config(db,code="PILOT-10HA"):
    r=db.execute("SELECT model_code,version,intercept,calibration_ref,approved FROM biomass_config WHERE code=?",(code,)).fetchone()
    if not r:raise ValueError("Unknown SQL configuration")
    entries={name:{"enabled":bool(enabled),"coefficient":value} for name,enabled,value in db.execute("SELECT indicator,enabled,coefficient FROM biomass_coefficients WHERE config_code=?",(code,))}
    if set(entries)!=set(INDICES):raise ValueError("Incomplete SQL predictor configuration")
    selected=[k for k in INDICES if entries[k]["enabled"]]
    if not selected:raise ValueError("No predictors selected")
    return {"code":code,"model_code":r[0],"version":r[1],"intercept":r[2],"calibration_ref":r[3],"approved":bool(r[4]),"predictors":entries,"selected":selected}
def finite(v):return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def estimate(db,observations,area_ha,cfg=None):
    cfg=cfg or config(db)
    missing=[]
    if not cfg["approved"]:missing.append("approved_calibration")
    if not finite(cfg["intercept"]):missing.append("beta0")
    for k in cfg["selected"]:
        if not finite(cfg["predictors"][k]["coefficient"]):missing.append("beta_"+k)
        if not finite(observations.get(k)):missing.append(k)
    result={"status":"no_data","missing":missing,"agbd_t_ha":None,"biomass_t":None,"carbon_t":None,"co2_t":None}
    if missing:return result
    if any(observations[k]<0 for k in cfg["selected"]):
        result["status"]="excluded_negative";return result
    if not finite(area_ha) or area_ha<=0:raise ValueError("Invalid area")
    v=calculate(cfg["model_code"],{"beta0":cfg["intercept"],"beta":[cfg["predictors"][k]["coefficient"] for k in cfg["selected"]],"X":[observations[k] for k in cfg["selected"]]},db=db)["value"]
    if v is None or v<0:
        result["status"]="invalid_model_output";return result
    b=calculate("BIOMASA",{"AGBD":v,"area_ha":area_ha},db=db)["value"]
    c=calculate("CARBONO",{"B":b},db=db)["value"]
    co2=calculate("CO2",{"C":c},db=db)["value"]
    return {"status":"calculated","missing":[],"agbd_t_ha":v,"biomass_t":b,"carbon_t":c,"co2_t":co2}
