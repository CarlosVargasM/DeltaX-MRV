"""DeltaX uncertainty rules, versioned sources; estimates are never suppressed.
Verra VM0047 v1.1 8.5.1 eq28 and p34; Gold Standard A/R v2.1 3.11.5.
The thresholds address different estimands; DeltaX adopts 10% for both internally.
"""
import math
import numpy as np
from scipy.stats import t

POLICY={
 "version":"1.0","confidence":0.90,
 "verra":{"method":"VM0047 v1.1","reference":"8.5.1 eq28; p34","threshold":.10,"quantity":"cumulative_stock_change","url":"https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf"},
 "gold_standard":{"method":"A/R v2.1","reference":"3.11.5 p15","threshold":.20,"quantity":"MU_inventory_parameter","url":"https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf"},
 "deltax":{"threshold":.10,"quantity":"positive stock change and positive inventory parameters, separately","aggregation":"propagate covariance before deduction","unknown_covariance":"sum absolute weighted standard errors; upper bound under all possible correlations"}
}
def finite(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def propagated_se(weights,errors,covariance=None):
    w=np.asarray(weights,dtype=float);s=np.asarray(errors,dtype=float)
    if w.ndim!=1 or not len(w) or w.shape!=s.shape or not np.isfinite(w).all() or not np.isfinite(s).all() or (s<0).any():raise ValueError("Invalid weights or standard errors")
    if covariance is None:return float(np.abs(w*s).sum())
    c=np.asarray(covariance,dtype=float)
    if c.shape!=(len(w),len(w)) or not np.isfinite(c).all() or not np.allclose(c,c.T) or not np.allclose(np.diag(c),s*s):raise ValueError("Invalid covariance matrix")
    if np.linalg.eigvalsh(c).min() < -1e-9*max(1.,float(np.max(s*s))):raise ValueError("Covariance must be positive semidefinite")
    return math.sqrt(max(0.,float(w@c@w)))
def precision(estimate,se,df):
    if not finite(estimate) or not finite(se) or se<0 or not finite(df) or df<1:raise ValueError("Finite estimate, standard error and effective degrees of freedom required")
    half=float(t.ppf(.95,df))*se
    return {"estimate":estimate,"standard_error":se,"effective_df":df,"confidence":.90,"half_width":half,"interval":[estimate-half,estimate+half],"relative_error":half/abs(estimate) if estimate else None}
def adjust(estimate,relative_error,threshold,verra_gate=False):
    if not finite(estimate) or not finite(threshold) or not 0<=threshold<=1:raise ValueError("Invalid estimate or threshold")
    if relative_error is not None and (not finite(relative_error) or relative_error<0):raise ValueError("Invalid error")
    if estimate<=0:return {"deduction_fraction":None,"adjusted":estimate,"status":"nonpositive_estimate_preserved"}
    if relative_error is None:return {"deduction_fraction":None,"adjusted":None,"status":"missing_uncertainty"}
    d=1. if verra_gate and relative_error>1 else min(1.,max(0.,relative_error-threshold))
    return {"deduction_fraction":d,"adjusted":estimate*(1-d),"status":"calculated"}
def stock_change(start,end,se_start,se_end,df,rho=None):
    if not all(finite(x) for x in (start,end,se_start,se_end)) or min(start,end,se_start,se_end)<0:raise ValueError("Invalid stocks")
    if rho is not None and (not finite(rho) or abs(rho)>1):raise ValueError("Invalid correlation")
    covariance=None if rho is None else [[se_start**2,rho*se_start*se_end],[rho*se_start*se_end,se_end**2]]
    se=propagated_se([-1,1],[se_start,se_end],covariance)
    p=precision(end-start,se,df)
    return {**p,"rho":rho,"correlation_rule":"upper_bound_unknown" if rho is None else "documented_covariance",
            "verra_equation28":adjust(p["estimate"],p["relative_error"],.10,True),
            "deltax":adjust(p["estimate"],p["relative_error"],.10,True)}
def inventory_parameter(estimate,se,df):
    if estimate<0:raise ValueError("Inventory parameter must be nonnegative")
    p=precision(estimate,se,df)
    return {**p,"gold_standard_3_11_5":adjust(estimate,p["relative_error"],.20),"deltax":adjust(estimate,p["relative_error"],.10)}
def aggregate(estimates,errors,weights,df,covariance=None):
    if len(estimates)!=len(weights) or not all(finite(x) for x in estimates):raise ValueError("Invalid estimates")
    return precision(sum(x*w for x,w in zip(estimates,weights)),propagated_se(weights,errors,covariance),df)
def esa_diagnostic(summary):
    """Product SD is not a validated sampling SE; do not pass it to Student t as one."""
    change=summary["change"]
    return {"estimate_tco2":change["stock_change_tco2"],"product_sd_upper_tco2":change["change_sd_correlated_upper_tco2"],
            "confidence_interval":None,"adjusted":None,"reason":"ESA product SD is not a validated standard error with effective degrees of freedom; retain original estimate and SD scenario.","policy":POLICY}
