"""Step 2: satellite-only cultivation inference from approved pixel evidence.
Reference information is never an input to the classifier. No uncalibrated decision thresholds.
"""
import argparse, hashlib, json, math
from datetime import date
from pathlib import Path
import numpy as np
from affine import Affine
from pyproj import Transformer
from shapely.geometry import shape, Polygon
from shapely.ops import transform
from parameters import load

INDICES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
CLASSES=("cultivated","noncultivated","undetermined")

def classify(features, models, scope, start, end, observations):
    """Return class, probability and reason; official references are not accepted here."""
    approved=[m for m in models if m["status"]=="approved" and m["scope_code"]==scope and
        m["valid_from"]<=start<=end<=m["valid_to"]]
    if len(approved)!=1:return "undetermined",None,"no_unique_approved_model"
    m=approved[0]
    if not m["calibration_evidence"].strip() or not m["independent_validation_evidence"].strip():
        return "undetermined",None,"missing_model_validation"
    if observations<m["min_observations"] or (date.fromisoformat(end)-date.fromisoformat(start)).days<m["min_span_days"]:
        return "undetermined",None,"insufficient_temporal_support"
    names=json.loads(m["features_json"]);weights=json.loads(m["coefficients_json"])
    if not names or len(names)!=len(weights) or len(set(names))!=len(names):
        raise ValueError("Invalid model specification")
    if any(k not in features or not math.isfinite(features[k]) for k in names):
        return "undetermined",None,"insufficient_features"
    score=float(m["intercept"])+sum(float(w)*features[k] for k,w in zip(names,weights))
    if not math.isfinite(score):raise ValueError("Nonfinite model score")
    prob=1/(1+math.exp(-max(-700,min(700,score))))
    return ("cultivated" if prob>=m["upper_probability"] else
            "noncultivated" if prob<=m["lower_probability"] else "undetermined"),prob,"approved_model"

def contrast(label, reference):
    if reference not in CLASSES[:2]:return "reference_missing_or_ambiguous"
    if label=="undetermined":return "satellite_indeterminate"
    return "agreement" if label==reference else "disagreement"

def extract(bundle, data, reference=None, calibration_geometry=None):
    rules={r["parameter"]:r["value"] for r in data["cultivation_satellite_rules"]}
    pilot=next(r for r in data["pilot_scope"] if r["code"]=="PILOT-10HA" and r["status"]=="active")
    report=json.loads((bundle/"spectral-territorial-report.json").read_text())
    if calibration_geometry is not None:
        if not any(r["parameter"]=="external_authorized" and r["value"]=="true" for r in data["cultivation_calibration_parameters"]):raise ValueError("External calibration not authorized")
        if shape(report["aoi"]).symmetric_difference(shape(calibration_geometry)).area>1e-15:raise ValueError("Calibration geometry mismatch")
        data={**data,"cultivation_satellite_models":[]}
    elif report["aoi"]!=json.loads(pilot["geometry_geojson"]):raise ValueError("AOI mismatch")
    scenes=sorted(report["results"],key=lambda s:s["datetime"])
    dates=[s["datetime"][:10] for s in scenes]
    if len(set(dates))!=len(dates) or not dates:raise ValueError("Duplicate/missing scene dates")
    layers={}; target=None
    for s in scenes:
        if s["errors"] or set(s["indicators"])!=set(INDICES):raise ValueError("Incomplete evidence")
        for name in INDICES:
            item=s["indicators"][name]["pixel_audit"]; path=bundle/"pixel-evidence"/item["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest()!=item["sha256"]:raise ValueError("Evidence hash mismatch")
            with np.load(path,allow_pickle=False) as z:
                md=json.loads(z["metadata"].item()); a=z["operational"].astype(float);inside=z["inside"].astype(bool)
                if md["scene"]!=s["scene"] or md["indicator"]!=name or a.shape!=tuple(md["grid_shape"]):raise ValueError("Pixel metadata mismatch")
                if np.any(np.isfinite(a)&((a<0)|~inside)):raise ValueError("Operational exclusion violation")
                tr=Affine(*md["affine"]); crs=md["crs"]
                if tr.b or tr.d or tr.a<=0 or tr.e!=-tr.a:raise ValueError("Unsupported grid")
                layers[(s["scene"],name)]=(a,tr,crs)
                if name=="NDRE" and target is None:target=(a.shape,tr,crs)
    grid,tr,crs=target
    if tr.a!=float(rules["grid_m"]):raise ValueError("Grid resolution mismatch")
    g=transform(Transformer.from_crs("EPSG:4326",crs,always_xy=True).transform,shape(report["aoi"]))
    def cell(t,x,y):return Polygon([t*(x,y),t*(x+1,y),t*(x+1,y+1),t*(x,y+1)])
    aligned={}
    for key,(a,src,src_crs) in layers.items():
        if src_crs!=crs:raise ValueError("CRS mismatch")
        out=np.full(grid,np.nan)
        for y,x in np.ndindex(grid):
            target_cell=cell(tr,x,y).intersection(g)
            if target_cell.area<=0:continue
            left,bottom,right,top=target_cell.bounds
            inv=~src
            c0,r0=inv*(left,top);c1,r1=inv*(right,bottom)
            weights=[];values=[]
            for yy in range(max(0,math.floor(r0)),min(a.shape[0],math.ceil(r1))):
                for xx in range(max(0,math.floor(c0)),min(a.shape[1],math.ceil(c1))):
                    w=target_cell.intersection(cell(src,xx,yy)).area
                    if w>0 and np.isfinite(a[yy,xx]):weights.append(w);values.append(a[yy,xx])
            if weights and math.isclose(sum(weights),target_cell.area,rel_tol=1e-8,abs_tol=1e-6):
                out[y,x]=np.average(values,weights=weights)
        aligned[key]=out
    radius=int(rules["spatial_radius_cells"]);minimum=int(rules["min_feature_observations"])
    result=[]; totals=dict.fromkeys(CLASSES,0.);contrasts={}
    for y,x in np.ndindex(grid):
        area=cell(tr,x,y).intersection(g).area
        if area<=0:continue
        series={name:np.array([aligned[(s["scene"],name)][y,x] for s in scenes]) for name in INDICES}
        joint=np.logical_and.reduce([np.isfinite(v) for v in series.values()])
        n=int(joint.sum()); features={}
        if n>=minimum:
            for name,v in series.items():
                q=v[joint]
                features[name+"_mean"]=float(q.mean());features[name+"_range"]=float(q.max()-q.min())
                features[name+"_delta"]=float(q[-1]-q[0])
            textures=[]
            for i,s in enumerate(scenes):
                if not joint[i]:continue
                a=aligned[(s["scene"],"NDVI")][max(0,y-radius):y+radius+1,max(0,x-radius):x+radius+1]
                if a.size>1 and np.isfinite(a).all():textures.append(float(a.std()))
            if len(textures)==n:features["NDVI_local_std_mean"]=float(np.mean(textures))
        if n<minimum:label,prob,reason="undetermined",None,"insufficient_features"
        else:
            good_dates=[d for d,k in zip(dates,joint) if k]
            label,prob,reason=classify(features,data["cultivation_satellite_models"],pilot["code"],good_dates[0],good_dates[-1],n)
        key=f"{y},{x}"
        ref_label=reference.get(key) if reference else None
        comparison=contrast(label,ref_label)
        contrasts[comparison]=contrasts.get(comparison,0.)+area
        totals[label]+=area
        result.append({"row":y,"col":x,"area_m2":area,"class":label,"probability":prob,"reason":reason,
            "joint_observations":n,"features":features,"official_reference":ref_label,"contrast":comparison})
    gap=float(g.area)-sum(totals.values())
    if abs(gap)>max(1e-6,g.area*1e-8):raise ValueError("AOI not fully covered by analysis grid")
    totals["undetermined"]+=gap
    return {"pilot":pilot["code"] if calibration_geometry is None else None,"status":"satellite_inference" if calibration_geometry is None else "external_calibration_features","dates":dates,"crs":crs,"affine":list(tr)[:6],
        "grid_m":tr.a,"total_m2":g.area,"classes":{k:{"m2":v,"ha":v/10000,"percent":100*v/g.area} for k,v in totals.items()},
        "closure_residual_m2":float(g.area)-sum(totals.values()),"contrast_m2":contrasts,
        "model_codes":[m["code"] for m in data["cultivation_satellite_models"] if m["status"]=="approved"],
        "pixels":result,"note":"Classification is independent of official records. No approved model means indeterminate, not noncultivated."}

def main():
    p=argparse.ArgumentParser();p.add_argument("bundle",type=Path);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--reference",type=Path,help="Optional independent official contrast by row,col")
    a=p.parse_args();ref=json.loads(a.reference.read_text()) if a.reference else None
    result=extract(a.bundle,load(),ref)
    a.out.write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in result.items() if k!="pixels"},allow_nan=False))
if __name__=="__main__":main()
