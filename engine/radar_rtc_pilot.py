"""Read terrain-corrected Sentinel-1 radar at its original grid; no biomass inference."""
import json,csv,math
from pathlib import Path
from datetime import date,timedelta
import requests,numpy as np,rasterio
from rasterio.features import geometry_window,geometry_mask
from rasterio.warp import transform_geom
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
from parameters import load
P={r["parameter"]:r["value"] for r in load()["radar_source_parameters"]}
MPC=P["mpc_stac"]
CMR="https://cmr.earthdata.nasa.gov/search/granules.json"
def main(feature=None, start=None, target=None, out=None, sign_cache=None):
    sign_cache={} if sign_cache is None else sign_cache
    out=Path(out or "radar-pilot");out.mkdir(parents=True,exist_ok=True)
    f=feature if feature is not None else json.loads(Path("data/demo/parcel-indicators.geojson").read_text())["features"][0]
    geo=f["geometry"];target=target or date(2026,11,30);start=start or target-timedelta(days=int(P["pilot_max_age_days"]))
    report={"parcel_id":f["id"],"target":str(target),"start":str(start),"status":"not_measured","catalogs":{},"warning":"Radar backscatter is a structural predictor, not direct biomass. No validated model or verified stock."}
    try:
        r=requests.get(CMR,params={"short_name":P["opera_collection"],"bounding_box":",".join(map(str,shape(geo).bounds)),"temporal":str(start)+"T00:00:00Z,"+str(target)+"T23:59:59Z","page_size":100},timeout=45);r.raise_for_status()
        g=r.json()["feed"]["entry"]
        report["catalogs"]["OPERA_RTC"]={"count":len(g),"url":r.url,"latest":max((x.get("time_start","") for x in g),default=None)}
        (out/"opera-catalog.json").write_text(json.dumps(g))
    except Exception as e:report["catalogs"]["OPERA_RTC"]={"error":str(e)[:500]}
    try:
        r=requests.post(MPC,json={"collections":[P["mpc_collection"]],"intersects":geo,"datetime":str(start)+"T00:00:00Z/"+str(target)+"T23:59:59Z","limit":100},timeout=45);r.raise_for_status();items=r.json()["features"]
        items.sort(key=lambda x:x["properties"].get("datetime",""),reverse=True)
        report["catalogs"]["MPC_RTC"]={"count":len(items),"latest":items[0]["properties"].get("datetime") if items else None}
        (out/"rtc-catalog.json").write_text(json.dumps(items))
        for item in items[:int(P["pilot_scene_limit"])]:
            try:
                arrays={};metadata={}
                with rasterio.Env(GDAL_HTTP_TIMEOUT="45",GDAL_HTTP_MAX_RETRY="1",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                    for pol in P["polarizations"].split(","):
                        a=item["assets"][pol]
                        href=a["href"]
                        if "blob.core.windows.net" in href:
                            if href not in sign_cache:
                                resp=requests.get("https://planetarycomputer.microsoft.com/api/sas/v1/sign",params={"href":href},timeout=30);resp.raise_for_status();sign_cache[href]=resp.json()["href"]
                            href=sign_cache[href]
                        with rasterio.open(href) as ds:
                            g=transform_geom("EPSG:4326",ds.crs,geo)
                            win=geometry_window(ds,[g],boundless=False)
                            t=ds.window_transform(win)
                            data=ds.read(1,window=win,masked=True).astype("float64").filled(np.nan)
                            inside=geometry_mask([g],out_shape=data.shape,transform=t,invert=True)
                            if pol=="vv":tr=t;crs=ds.crs;mask=inside
                            elif t!=tr or ds.crs!=crs or data.shape!=mask.shape:raise ValueError("polarization grids differ")
                            # RTC product linear power, not DN. Preserve metadata and physical values.
                            data=data*ds.scales[0]+ds.offsets[0]
                            arrays[pol]=data
                            metadata[pol]={"href":a["href"].split("?")[0],"resolution":list(ds.res),"scale":ds.scales[0],"offset":ds.offsets[0],"nodata":ds.nodata,"stac_raster_bands":a.get("raster:bands"),"units":"linear backscatter; check product specification"}
                good=mask&np.isfinite(arrays["vv"])&np.isfinite(arrays["vh"])&(arrays["vv"]>0)&(arrays["vh"]>0)
                if not good.any():raise ValueError("No valid positive paired RTC pixels")
                vv=arrays["vv"];vh=arrays["vh"]
                with (out/"rtc-pixels.csv").open("w",newline="") as fp:
                    wr=csv.writer(fp);wr.writerow(["scene","datetime","crs","x","y","vv_linear","vh_linear","vv_db","vh_db","vh_vv_ratio","quality"])
                    for y,x in zip(*np.where(mask)):
                        px,py=tr*(x+.5,y+.5)
                        wr.writerow([item["id"],item["properties"]["datetime"],str(crs),px,py,float(vv[y,x]) if good[y,x] else None,float(vh[y,x]) if good[y,x] else None,10*math.log10(vv[y,x]) if good[y,x] else None,10*math.log10(vh[y,x]) if good[y,x] else None,float(vh[y,x]/vv[y,x]) if good[y,x] else None,"preliminary" if good[y,x] else "unavailable"])
                report.update(status="rtc_pixels_read_preliminary",scene=item["id"],datetime=item["properties"]["datetime"],metadata=metadata,native_pixel_spacing_m=[abs(tr.a),abs(tr.e)],inside_pixels=int(mask.sum()),valid_pairs=int(good.sum()),vv_mean_linear=float(vv[good].mean()),vh_mean_linear=float(vh[good].mean()),quality="geometric alignment and finite positive backscatter only; layover/shadow and local validation pending")
                break
            except Exception as e:
                report.setdefault("scene_errors",[]).append({"id":item["id"],"error_type":type(e).__name__,"reason":str(e).split("?")[0][:240]})
                if isinstance(e,requests.HTTPError) and e.response is not None and e.response.status_code==429:
                    report["rate_limited"]=True;break
    except Exception as e:report["catalogs"]["MPC_RTC"]={"error":str(e)[:500]}
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main()
