"""One row per observed 10 m pixel and acquisition, no temporal/spatial averaging.
Native 20 m indicators are linked by the containing 20 m pixel, not interpolated.
Scene overlap is retained with scene ID. Missing values stay null.
"""
import argparse,calendar,csv,gzip,json
from pathlib import Path
import numpy as np
import rasterio,h3
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
from pyproj import Transformer
from parcel_indices import analyse_scene,clusters
from monthly_h3 import discover_all
from sentinel_indices import SPECS

N10=("NDVI","EVI","SAVI");N20=("NDRE","NDMI","NBR")
HEADER=["date","datetime","parcel_id","h3_id","scene","crs","x10","y10","x20","y20",*N10,*N20,"radiometry_10m","radiometry_20m"]
def rows_for_scene(item,features):
    bands={}
    def capture(f,name,r,pixels,inside,tr,crs,it):
        bands.setdefault(str(f["id"]),{})[name]=(pixels,inside,tr,crs,r["radiometry_status"])
    _,err=analyse_scene(item,features,on_pixels=capture)
    if err:raise RuntimeError(json.dumps(err))
    for pid,obs in bands.items():
        if "NDVI" not in obs:continue
        _,inside,tr,crs,flag=obs["NDVI"]
        iy,ix=np.nonzero(inside)
        x,y=rasterio.transform.xy(tr,iy,ix,offset="center")
        x=np.asarray(x);y=np.asarray(y)
        lon,lat=Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform(x,y)
        ids=[h3.latlng_to_cell(float(a),float(b),10) for a,b in zip(lat,lon)]
        xx20=np.floor(x/20)*20+10;yy20=np.floor(y/20)*20+10
        vals={}
        for name in N10:
            if name in obs:
                p,m,t,c,f=obs[name]
                if t!=tr or c!=crs or p.shape!=inside.shape:raise RuntimeError("10m mismatch")
                vals[name]=p[iy,ix].astype(float) if f!="review_required" else np.full(len(x),np.nan)
        for name in N20:
            if name not in obs:continue
            p,m,t,c,f=obs[name]
            if c!=crs:raise RuntimeError("CRS mismatch")
            inv=~t;j=np.floor(inv.a*x+inv.b*y+inv.c).astype(int);i=np.floor(inv.d*x+inv.e*y+inv.f).astype(int)
            v=np.full(len(x),np.nan);ok=(i>=0)&(j>=0)&(i<p.shape[0])&(j<p.shape[1])
            if f!="review_required":v[ok]=p[i[ok],j[ok]]
            vals[name]=v
        for n in SPECS:vals.setdefault(n,np.full(len(x),np.nan))
        present=np.any(np.column_stack([np.isfinite(vals[n]) for n in SPECS]),axis=1)
        ts=item["properties"]["datetime"]
        flag20=";".join(sorted({obs[n][4] for n in N20 if n in obs}))
        for k in np.flatnonzero(present):
            yield [ts[:10],ts,pid,ids[k],item["id"],crs.to_string(),float(x[k]),float(y[k]),float(xx20[k]),float(yy20[k]),*[float(vals[n][k]) if np.isfinite(vals[n][k]) else "" for n in (*N10,*N20)],flag,flag20]
def main():
    p=argparse.ArgumentParser();p.add_argument("--parcels",required=True);p.add_argument("--month",required=True);p.add_argument("--day");p.add_argument("--out",required=True);a=p.parse_args()
    fs=json.loads(Path(a.parcels).read_text())["features"];year,month=map(int,a.month.split("-"));start=a.day or a.month+"-01";end=a.day or a.month+"-"+str(calendar.monthrange(year,month)[1]);out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    n=0;errors=[];counts={k:0 for k in SPECS};example=None;dates=set()
    with gzip.open(out,"wt",newline="") as f:
        w=csv.writer(f);w.writerow(HEADER)
        for key,group in clusters(fs):
            try:
                aoi=mapping(unary_union([shape(g["geometry"]) for g in group]))
                items=discover_all(aoi,start,end)
                for item in items:
                    try:
                        for row in rows_for_scene(item,group):
                            w.writerow(row);n+=1;dates.add(row[0])
                            for k,v in zip((*N10,*N20),row[10:16]):counts[k]+=v!=""
                            if example is None and all(v!="" for v in row[10:16]):example=dict(zip(HEADER,row))
                    except Exception as e:errors.append({"scene":item["id"],"error":str(e)})
            except Exception as e:errors.append({"cluster":key,"error":str(e)})
    report={"month":a.month,"rows":n,"dates":sorted(dates),"indicator_values":counts,"example":example,"errors":errors}
    print(json.dumps(report,allow_nan=False),flush=True)
    out.with_suffix(".json").write_text(json.dumps(report,allow_nan=False))
    if errors:raise SystemExit(1)
if __name__=="__main__":main()
