"""PILOT-10HA: existing DeltaX six-index Ridge applied to archived 2026 observations."""
import argparse,csv,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
from shapely.geometry import shape,box
from shapely.ops import transform
from pyproj import Transformer
from gedi_sentinel_calibration_pilot import ridge_fit,predict,cv
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
MODEL="DELTAX-RIDGE-SIX"
VERSION="2026-12-02-negative-filter"
INPUT="PILOT-10HA-2026-OBS-GEDI-CAL"
HASHES={"spectral.zip":"aa97bcf05de4c3e59638150c746852f49071ec255de0bbb267d3eeded932cf62","calibration.zip":"11e25351801cfda9271928fd48f61ed0044b96189e29524c34155846666a9bfd"}
def run(source):
    with zipfile.ZipFile(source) as bundle:
        raw={k:bundle.read(k) for k in HASHES}
    for k,v in raw.items():
        if hashlib.sha256(v).hexdigest()!=HASHES[k]:raise ValueError("Archive digest differs: "+k)
    z=zipfile.ZipFile(io.BytesIO(raw["spectral.zip"]));cal=zipfile.ZipFile(io.BytesIO(raw["calibration.zip"]))
    rows=json.loads(cal.read("matched.json"))
    good=[r for r in rows if all(np.isfinite(r["indices"][n]["value"]) and r["indices"][n]["value"]>=0 for n in NAMES)]
    X=np.array([[r["indices"][n]["value"] for n in NAMES] for r in good]);y=np.array([r["agbd"] for r in good])
    model=ridge_fit(X,y);mu,sd,beta=model
    geom=json.loads(z.read("smoke-aoi.geojson"))
    g=transform(Transformer.from_crs(4326,32616,always_xy=True).transform,shape(geom))
    scenes=sorted({n.split("/")[-1].rsplit("_",1)[0] for n in z.namelist() if n.endswith(".npz")},key=lambda s:s.split("_")[2])
    records=[];results=[]
    def cell(tr,r,c):
        x=tr[2]+c*tr[0];y=tr[5]+r*tr[4];return box(x,y+tr[4],x+tr[0],y)
    for scene in scenes:
        a={};t={}
        for n in NAMES:
            with np.load(io.BytesIO(z.read(f"pixel-evidence/{scene}_{n}.npz"))) as f:
                a[n]=np.where(f["operational_valid"] & (f["operational"]>=0),f["operational"],np.nan)
                t[n]=json.loads(f["metadata"].item())["affine"]
        assert all(t[n]==t["NDVI"] for n in NAMES[:3]) and all(t[n]==t["NDRE"] for n in NAMES[3:])
        valid10=np.logical_and.reduce([np.isfinite(a[n]) for n in NAMES[:3]])
        valid20=np.logical_and.reduce([np.isfinite(a[n]) for n in NAMES[3:]])
        ten=[(r,c,cell(t["NDVI"],r,c)) for r,c in zip(*np.where(valid10))]
        day=scene.split("_")[2][:8];day=f"{day[:4]}-{day[4:6]}-{day[6:8]}"
        if not day.startswith("2026-"):raise ValueError("Wrong period")
        out=[]
        for r,c in zip(*np.where(valid20)):
            q=g.intersection(cell(t["NDRE"],r,c));parts=[]
            for rr,cc,b in ten:
                if not q.intersects(b):continue
                ar=q.intersection(b).area
                if ar>0:parts.append((rr,cc,ar))
            area=sum(v[2] for v in parts)
            if area<=0:continue
            x=np.array([sum(float(a[n][rr,cc])*w for rr,cc,w in parts)/area for n in NAMES[:3]]+[float(a[n][r,c]) for n in NAMES[3:]])
            density=float(predict(model,x[None,:])[0]);ha=area/10000;bio=density*ha;carbon=bio*.47;co2=carbon*44/12
            out.append(dict(date=day,row=int(r),col=int(c),area_ha=ha,**dict(zip(NAMES,x.tolist())),biomass_density_t_ha=density,biomass_t=bio,carbon_t=carbon,co2_t=co2,outside_training_range=bool(((x<X.min(0))|(x>X.max(0))).any())))
        records.extend(out);results.append(dict(date=day,cells=len(out),covered_ha=sum(r["area_ha"] for r in out),biomass_t=sum(r["biomass_t"] for r in out),carbon_t=sum(r["carbon_t"] for r in out),co2_t=sum(r["co2_t"] for r in out),outside_training_range_cells=sum(r["outside_training_range"] for r in out)))
    last=results[-1]
    report=dict(pilot="PILOT-10HA",origin="deltax_own_model",period_year=2026,model_id=MODEL,model_version=VERSION,input_id=INPUT,model_source="engine/gedi_sentinel_calibration_pilot.py",scope_geometry=geom,area_ha=g.area/10000,training_n=len(good),excluded_negative_training=len(rows)-len(good),model_parameters=dict(indices=NAMES,mu=mu.tolist(),sd=sd.tolist(),beta=beta.tolist(),ridge_lambda=1,carbon_fraction=.47),calibration_cv={k:cv(good,NAMES,k) for k in ("spatial_group","date")},observations=results,stock={"2026":dict(observation_date=last["date"],covered_ha=last["covered_ha"],biomass_t=last["biomass_t"],carbon_t=last["carbon_t"],co2_stock_t=last["co2_t"])},source_artifact_sha256=HASHES,note="Estimaciones experimentales propias. GEDI histórico solo para calibración; seis indicadores propios de 2026; soporte 20m. Error elevado y extrapolación de características en numerosas celdas. No es estimación de cierre anual ni captura neta.")
    return report,records
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--output",required=True);p.add_argument("--pixels");a=p.parse_args()
    report,records=run(a.input)
    Path(a.output).write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
    if a.pixels:
        with open(a.pixels,"w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
if __name__=="__main__":main()
