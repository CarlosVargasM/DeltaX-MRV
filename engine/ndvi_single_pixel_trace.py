"""Trace one actual clear pixel, in order, with a real cloudy positive control."""
import json
from pathlib import Path
import numpy as np
from cloud_quality import config
from pixel_audit import CONFIG
from affine import Affine
from pyproj import Transformer
def main():
    original=Path("monthly-source/monthly")
    corrected=Path("filtered-source")
    result=json.loads((corrected/"ndvi-corrected-results.json").read_text())
    scenes=json.loads((original/"spectral-territorial-report.json").read_text())["results"]
    scene=next(s for s in scenes if s["datetime"].startswith("2026-01"))
    proof=scene["indicators"]["NDVI"]["pixel_audit"]
    month=next(m for m in result["months"] if m["scene"]==scene["scene"])
    p=config()
    with np.load(original/"pixel-evidence"/proof["file"],allow_pickle=False) as z,np.load(corrected/(scene["scene"]+"-cloud-context.npz"),allow_pickle=False) as c:
        h,w=z["inside"].shape;halo=(c["scl"].shape[0]-h)//2
        # Select by archived SCL and probability only, never by final filter success.
        prob=c["probability"][halo:halo+h,halo:halo+w]
        y,x=np.argwhere(z["inside"]&(z["scl"]==4)&(prob==0))[0]
        yy,xx=y+halo,x+halo;scl=int(z["scl"][y,x]);n=float(z["reflectance_nir"][y,x]);red=float(z["reflectance_red"][y,x]);pv=float(prob[y,x])
        meta=json.loads(z["metadata"].item());a,b=Affine(*meta["affine"])*(int(x)+.5,int(y)+.5)
        lon,lat=Transformer.from_crs(meta["crs"],"EPSG:4326",always_xy=True).transform(a,b)
        trace=[]
        def check(name,observed,rejected):
            trace.append({"filter":name,"observed":observed,"result":"excluded" if rejected else "passed"})
            if rejected:raise ValueError("Clear reference pixel failed: "+json.dumps(trace))
        check("nodata",scl,scl==0)
        check("defective",scl,scl==1)
        check("cloud medium/high",scl,scl in (8,9))
        check("cirrus",scl,scl==10)
        check("residual cloud",pv,pv>p["cloud_probability"])
        check("cloud/cirrus buffer",bool(c["EXC_12"][yy,xx]),bool(c["EXC_12"][yy,xx]))
        check("SCL shadow",scl,scl in (2,3))
        check("projected shadow and buffer",bool(c["EXC_13"][yy,xx]),bool(c["EXC_13"][yy,xx]))
        check("unknown context",bool(c["not_evaluated"][yy,xx]),bool(c["not_evaluated"][yy,xx]))
        check("water",scl,scl==6)
        check("snow/ice",scl,scl==11)
        check("nonvegetated candidate",scl,scl!=4)
        check("physical bands",{"B04":red,"B08":n},not(np.isfinite(n) and np.isfinite(red) and n>=0 and red>=0 and n+red>CONFIG["denominator_min"]))
        ndvi=(n-red)/(n+red)
        check("negative NDVI",ndvi,ndvi<CONFIG["calculation_minimum"])
        assert c["valid"][yy,xx]
        output={"scene":scene["scene"],"pixel":{"row":int(y),"column":int(x),"lat":lat,"lon":lon},"trace":trace,"NDVI":ndvi,
                "territorial_specific_filters":"not verified: individual road, roof and infrastructure classes"}
    april=next(s for s in scenes if s["datetime"].startswith("2026-04"))
    with np.load(original/"pixel-evidence"/april["indicators"]["NDVI"]["pixel_audit"]["file"],allow_pickle=False) as z,np.load(corrected/(april["scene"]+"-cloud-context.npz"),allow_pickle=False) as c:
        h,w=z["inside"].shape;halo=(c["scl"].shape[0]-h)//2
        y,x=np.argwhere(z["inside"]&np.isin(z["scl"],[8,9,10]))[0]
        assert not c["valid"][y+halo,x+halo]
        output["positive_control"]={"scene":april["scene"],"row":int(y),"column":int(x),"SCL":int(z["scl"][y,x]),"probability":float(c["probability"][y+halo,x+halo]),"result":"excluded"}
    Path("pixel-filter-trace.json").write_text(json.dumps(output,indent=2,allow_nan=False))
    print("PIXEL_TRACE "+json.dumps(output,allow_nan=False),flush=True)
if __name__=="__main__":main()
