"""Public GFZ GEDI query; actual shots, not granule footprints. Historical calibration candidates."""
import json
from pathlib import Path
from datetime import date, timedelta
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import shape,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
import gedidb as gdb
from biomass_freshness import assess_gedi
from master_aoi import parcel_collection
import os

def main():
    out=Path("gedi-pilot");out.mkdir(exist_ok=True)
    fs=parcel_collection(os.environ.get("TERRITORY") or None)["features"]
    geoms=[shape(f["geometry"]) for f in fs];tree=STRtree(geoms);u=unary_union(geoms)
    target=date(2026,11,30);start=target-timedelta(days=30)
    # Slight buffer: allow reference points near the site for later calibration, never label them in-parcel.
    w,s,e,n=u.bounds
    roi=gpd.GeoDataFrame(geometry=[box(w-.015,s-.015,e+.015,n+.015)],crs="EPSG:4326")
    report={"source":"GFZ gediDB V003","endpoint":"https://s3.gfz.de","target":str(target),"recent_start":str(start),"parcels":len(fs),"status":"not_completed","warning":"Shot center intersections, not complete coverage; historical candidates not current. No biomass model fitted."}
    try:
        provider=gdb.GEDIProvider(storage_type="s3",s3_bucket="dog-ext--gedidb--gedi-l2-l4-v003",url="https://s3.gfz.de")
        df=provider.get_data(variables=["agbd","agbd_se","shot_number","predict_stratum","l4a_quality_flag_rel3","degrade_flag","predictor_limit_flag","response_limit_flag"],query_type="bounding_box",geometry=roi,start_time="2019-04-01",end_time=str(target),return_type="dataframe",l4a_quality_flag_rel3="== 1",degrade_flag="== 0",predictor_limit_flag="== 0",response_limit_flag="== 0")
        if df is None:raise RuntimeError("Provider returned no dataframe")
        df=df.reset_index(drop=False) if not isinstance(df.index,pd.RangeIndex) else df
        report["columns"]=list(df.columns);report["queried_rows"]=len(df)
        if len(df)==0:
            report.update(status="no_qualified_rows",recent_in_parcel=0,historical_in_parcel=0);return
        for k in ("latitude","longitude","time","agbd","agbd_se","shot_number","predict_stratum"):
            if k not in df:raise ValueError("Missing required field "+k)
        # The documented provider time column is datetime; do not guess numeric epochs.
        if pd.api.types.is_numeric_dtype(df["time"]):raise ValueError("Unexpected numeric date representation")
        df["date"]=pd.to_datetime(df["time"],utc=True,errors="coerce").dt.strftime("%Y-%m-%d")
        rows=[];seen=set()
        for r in df.itertuples(index=False):
            if not all(np.isfinite(v) for v in (r.latitude,r.longitude,r.agbd,r.agbd_se)) or r.agbd<0 or r.agbd_se<0 or pd.isna(r.date):continue
            shot=str(r.shot_number)
            if shot in seen:continue
            seen.add(shot)
            ids=[str(fs[int(i)]["id"]) for i in tree.query(Point(r.longitude,r.latitude),predicate="intersects")]
            q=assess_gedi("BIO-01",r.date,str(target),True)
            rows.append({"shot_number":shot,"date":r.date,"lat":float(r.latitude),"lon":float(r.longitude),"agbd":float(r.agbd),"agbd_se":float(r.agbd_se),"stratum":str(r.predict_stratum),"parcel_ids":ids,"freshness":q["status"],"age_days":q["age_days"]})
        (out/"shots.json").write_text(json.dumps(rows,allow_nan=False))
        inside=[r for r in rows if r["parcel_ids"]]
        fresh=[r for r in inside if r["freshness"]=="fresh_valid"]
        report.update(status="query_completed",qualified_rows=len(rows),in_parcel=len(inside),recent_in_parcel=len(fresh),historical_in_parcel=sum(r["freshness"]=="stale" for r in inside),recent_parcels=len({p for r in fresh for p in r["parcel_ids"]}),historical_parcels=len({p for r in inside if r["freshness"]=="stale" for p in r["parcel_ids"]}),latest_inside=max((r["date"] for r in inside),default=None),latest_region=max((r["date"] for r in rows),default=None))
    except Exception as e:
        report["error"]=str(e)[:1000];raise
    finally:
        (out/"summary.json").write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
if __name__=="__main__":main()
