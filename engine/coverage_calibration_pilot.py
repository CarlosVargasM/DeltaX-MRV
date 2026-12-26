"""Optical diagnostic check on a parcel of the master. Thresholds against annual WorldCover are exploratory only."""
import json,csv,math
from pathlib import Path
import requests,numpy as np,rasterio
from affine import Affine
from rasterio.vrt import WarpedVRT
from rasterio.features import geometry_mask,geometry_window
from rasterio.warp import transform_geom,Resampling
from shapely.geometry import shape,mapping,box
from sentinel_ndvi import STAC,COLLECTION,discover,physical
from reference_parcel import reference_parcels

def corner(lat,lon,size):
    a,b=math.floor(lat/size)*size,math.floor(lon/size)*size
    return ("N" if a>=0 else "S")+f"{abs(a):02d}",("E" if b>=0 else "W")+f"{abs(b):03d}"
def worldcover(point):
    """Three-degree tile named after its south-west corner."""
    return "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_"+"".join(corner(point.y,point.x,3))+"_Map.tif"
def elevation(point):
    a,b=corner(point.y,point.x,1);name=f"Copernicus_DSM_COG_10_{a}_00_{b}_00_DEM"
    return f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif"
def ratio(a,b):
    return np.divide(a,b,out=np.full(a.shape,np.nan),where=np.isfinite(a)&np.isfinite(b)&(np.abs(b)>1e-6))
def read(href,crs,t,w,h,mode=Resampling.nearest):
    with rasterio.open(href) as src:
        with WarpedVRT(src,crs=crs,transform=t,width=w,height=h,dtype="float32",nodata=float("nan"),resampling=mode) as v:
            return v.read(1,masked=True).astype("float64").filled(np.nan)
def bands(item,keys,crs,t,w,h):
    out={}
    for k in keys:
        a=item["assets"][k];raw=read(a["href"],crs,t,w,h)
        out[k]=raw if k=="scl" else physical(raw,a)
        if k!="scl":out[k][out[k]<0]=np.nan
    return out
def pick(geom,year):
    items=discover(geom,f"{year}-03-01",f"{year}-03-31",limit=100)
    if not items:raise ValueError("No March scene "+str(year))
    return min(items,key=lambda i:(i["properties"].get("eo:cloud_cover",101),abs(int(i["properties"]["datetime"][8:10])-11)))
def stats(a,mask):
    v=a[mask&np.isfinite(a)]
    return {"n":int(v.size),"min":float(v.min()),"max":float(v.max()),"mean":float(v.mean()),"negative":int((v<0).sum())} if v.size else {"n":0}
def fit_proxy(a,labels,positive,good):
    # Spatial half-holdout, proxy labels only. No thresholds deployed.
    x=np.indices(a.shape)[1];train=good&np.isfinite(a)&np.isfinite(labels)&(labels>0)&(x<a.shape[1]//2);test=good&np.isfinite(a)&np.isfinite(labels)&(labels>0)&~(x<a.shape[1]//2)
    y=labels==positive
    counts={s:{"positive":int((m&y).sum()),"negative":int((m&~y).sum())} for s,m in (("train",train),("test",test))}
    if min(v for c in counts.values() for v in c.values())<20:return {"status":"insufficient_proxy_labels","counts":counts}
    def score(m,t):
        pred=a>t
        return float(((pred&m&y).sum()/(m&y).sum()+(~pred&m&~y).sum()/(m&~y).sum())/2)
    candidates=np.unique(np.quantile(a[train],np.linspace(0,1,101)))
    t=max(candidates,key=lambda v:score(train,v))
    return {"status":"exploratory_proxy_only","threshold":float(t),"train_balanced_accuracy":score(train,t),"holdout_balanced_accuracy":score(test,t),"counts":counts}
def main():
    out=Path("coverage-pilot");out.mkdir(exist_ok=True)
    f=reference_parcels()[0];point=shape(f["geometry"]).representative_point();WC,DEM=worldcover(point),elevation(point)
    sid=f["properties"]["NDMI_scene"]
    r=requests.get(STAC.rsplit("/",1)[0]+f"/collections/{COLLECTION}/items/{sid}",timeout=60);r.raise_for_status();current=r.json()
    report={"parcel_id":f["id"],"scene":sid,"status":"partial","worldcover_source":WC,"dem_source":DEM,"notes":["WorldCover 2021 annual proxy not ground truth or 2026 independent confirmation; shares Sentinel inputs.","SCL only; complementary cloud filtering not evaluated for these scenes.","DEM screen is local slope illumination only, not cast shadow.","No production thresholds or biomass zero assigned."]}
    try:
        with rasterio.Env(GDAL_HTTP_TIMEOUT="40",GDAL_HTTP_MAX_RETRY="2",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            with rasterio.open(current["assets"]["rededge1"]["href"]) as ref:
                geom=transform_geom("EPSG:4326",ref.crs,f["geometry"]);win=geometry_window(ref,[geom],boundless=True)
                halo=40;w=int(win.width)+2*halo;h=int(win.height)+2*halo
                t=ref.transform*Affine.translation(win.col_off-halo,win.row_off-halo);crs=ref.crs
            t10=t*Affine.scale(.5,.5)
            inside=geometry_mask([geom],out_shape=(h,w),transform=t,invert=True)
            inside10=geometry_mask([geom],out_shape=(2*h,2*w),transform=t10,invert=True)
            bounds=rasterio.transform.array_bounds(h,w,t)
            roi=transform_geom(crs,"EPSG:4326",mapping(box(*bounds)))
            ref10=None
            try:
                ref10=read(WC,crs,t10,2*w,2*h)
                ref20=read(WC,crs,t,w,h)
                children=ref10.reshape(h,2,w,2).transpose(0,2,1,3).reshape(h,w,4)
                mixed=np.isfinite(children).all(axis=-1)&(children.min(axis=-1)!=children.max(axis=-1))
                report["worldcover_2021_parcel_classes"]={str(int(k)):int((inside10&(ref10==k)).sum()) for k in np.unique(ref10[inside10]) if np.isfinite(k)}
                report["mixed_2021_proxy_pixels"]=int((mixed&inside).sum())
            except Exception as ex:
                report["worldcover_error"]=str(ex)[:500];ref20=np.full((h,w),np.nan);mixed=np.zeros((h,w),bool)
            scenes={"2026":current}
            for year in (2025,2021):
                try:scenes[str(year)]=pick(roi,year)
                except Exception as ex:report[str(year)+"_error"]=str(ex)[:500]
            results={};reports={}
            for year,item in scenes.items():
                try:
                    b=bands(item,("nir","red","blue","green","swir16","swir22","scl"),crs,t,w,h)
                    a=bands(item,("nir","green","scl"),crs,t10,2*w,2*h)
                    n,r,g,bl,s1,s2=(b[k] for k in ("nir","red","green","blue","swir16","swir22"))
                    v={"MNDWI":ratio(g-s1,g+s1),"BSI":ratio(s1+r-n-bl,s1+r+n+bl),"NDBI":ratio(s1-n,s1+n),"NBR":ratio(n-s2,n+s2),"NDMI":ratio(n-s1,n+s1),"NDVI":ratio(n-r,n+r)}
                    v["NDSI"]=v["MNDWI"].copy()
                    good=np.isin(b["scl"],[4,5,6,11]);good10=np.isin(a["scl"],[4,5,6,11])
                    ndwi=ratio(a["green"]-a["nir"],a["green"]+a["nir"])
                    reports[year]={"scene":item["id"],"date":item["properties"]["datetime"],"scl_parcel":{str(int(k)):int((inside&(b["scl"]==k)).sum()) for k in np.unique(b["scl"][inside]) if np.isfinite(k)},"parcel":{k:stats(x,inside&good) for k,x in v.items()},"NDWI":stats(ndwi,inside10&good10)}
                    results[year]=(b,v,good,ndwi,good10,item)
                except Exception as ex:report[year+"_processing_error"]=str(ex)[:500]
            report["scenes"]=reports
            if "2026" not in results:raise RuntimeError("Current scene failed")
            b,v,good,ndwi,good10,item=results["2026"]
            dnbr=np.full((h,w),np.nan)
            if "2025" in results:
                bb,vv,gg,*_=results["2025"];dnbr=np.where(good&gg,vv["NBR"]-v["NBR"],np.nan);report["dNBR_2025_2026"]=stats(dnbr,inside)
            if "2021" in results and ref10 is not None:
                bb,vv,gg,nd,gg10,_=results["2021"]
                report["proxy_calibration"]={"NDWI_water":fit_proxy(nd,ref10,80,gg10),"MNDWI_water":fit_proxy(vv["MNDWI"],ref20,80,gg),"BSI_bare":fit_proxy(vv["BSI"],ref20,60,gg),"NDBI_built":fit_proxy(vv["NDBI"],ref20,50,gg),"NDSI_snow":fit_proxy(vv["NDSI"],ref20,70,gg)}
            illumination=np.full((h,w),np.nan)
            try:
                # Sample DEM at native nominal 30 m then gradients; nearest onto 20 m diagnostic grid.
                tw=math.ceil(w*20/30)+2;th=math.ceil(h*20/30)+2;td=t*Affine.translation(-1,-1)*Affine.scale(1.5,1.5)
                z=read(DEM,crs,td,tw,th);gy,gx=np.gradient(z,30,30)
                az=math.radians(item["properties"]["view:sun_azimuth"]);el=math.radians(item["properties"]["view:sun_elevation"])
                inc=(math.sin(el)-gx*math.cos(el)*math.sin(az)+gy*math.cos(el)*math.cos(az))/np.sqrt(1+gx*gx+gy*gy)
                from rasterio.warp import reproject
                reproject(inc,illumination,src_transform=td,src_crs=crs,dst_transform=t,dst_crs=crs,src_nodata=np.nan,dst_nodata=np.nan,resampling=Resampling.nearest)
                report["terrain_illumination"]=stats(illumination,inside)
            except Exception as ex:report["terrain_error"]=str(ex)[:500]
            def val(x):return float(x) if np.isfinite(x) else None
            with (out/"parcel-20m.csv").open("w",newline="") as fp:
                fields=["x","y","scl","worldcover_2021","mixed_2021_proxy","illumination_30m","dNBR",*v]
                wr=csv.DictWriter(fp,fieldnames=fields);wr.writeheader()
                for y,x in zip(*np.where(inside)):
                    px,py=t*(x+.5,y+.5)
                    wr.writerow({"x":px,"y":py,"scl":val(b["scl"][y,x]),"worldcover_2021":val(ref20[y,x]),"mixed_2021_proxy":bool(mixed[y,x]),"illumination_30m":val(illumination[y,x]),"dNBR":val(dnbr[y,x]),**{k:val(np.where(good,z,np.nan)[y,x]) for k,z in v.items()}})
            with (out/"parcel-10m.csv").open("w",newline="") as fp:
                wr=csv.writer(fp);wr.writerow(["x","y","NDWI","worldcover_2021"])
                for y,x in zip(*np.where(inside10)):
                    px,py=t10*(x+.5,y+.5);wr.writerow([px,py,val(ndwi[y,x]) if good10[y,x] else None,val(ref10[y,x]) if ref10 is not None else None])
            report["status"]="diagnostic_pilot_executed_not_validated";report["crs"]=str(crs)
    finally:
        (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main()
