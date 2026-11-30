"""ESA CCI Biomass v7: native 100 m pixel overlap, H3-to-parcel aggregation.
Stock of woody aboveground biomass only; not net removal or credits.
"""
import argparse,json,math,tempfile
from pathlib import Path
from collections import defaultdict
from datetime import datetime,timezone
import requests,numpy as np,rasterio
from rasterio.features import geometry_window
from rasterio.warp import transform_geom
from shapely.geometry import shape,box,mapping
from shapely.ops import unary_union
from hexagon_indices import intersections,area

BASE="https://dap.ceda.ac.uk/neodc/esacci/biomass/data/agb/maps/v7.0/geotiff"
DOI="https://doi.org/10.5285/6429d1aafe1e43b9b414e4a5a7f8b903"
def tile(lat,lon):
    y=math.floor(lat/10)*10+10;x=math.floor(lon/10)*10
    return f"{'N' if y>=0 else 'S'}{abs(y):02d}{'E' if x>=0 else 'W'}{abs(x):03d}"
def url(year,t,k):
    return f"{BASE}/{year}/{t}_ESACCI-BIOMASS-L4-{k}-MERGED-100m-{year}-fv7.0.tif"
def download(u,p):
    with requests.get(u,stream=True,timeout=(30,120)) as r:
        r.raise_for_status()
        with p.open("wb") as f:
            for block in r.iter_content(1024*1024):f.write(block)
    if not p.stat().st_size:raise ValueError("Empty raster")
def totals(weights,cf):
    ha=sum(v[0] for v in weights.values())
    biomass=sum(v[0]*v[1] for v in weights.values())
    # Sum SD contributions as a conservative fully correlated scenario.
    sd=sum(v[0]*v[2] for v in weights.values())
    if not weights:return {"covered_ha":0.0,"native_pixels":0,"biomass_t":None,"carbon_t":None,"co2_stock_t":None,"co2_sd_correlated_t":None}
    return {"covered_ha":ha,"native_pixels":len(weights),"biomass_t":biomass,"carbon_t":biomass*cf,
            "co2_stock_t":biomass*cf*44/12,"co2_sd_correlated_t":sd*cf*44/12}
def add(dest,src):
    for k,(ha,v,sd) in src.items():
        if k in dest:
            a,b,c=dest[k]
            if (b,c)!=(v,sd):raise ValueError("Inconsistent pixel")
            dest[k]=(a+ha,v,sd)
        else:dest[k]=(ha,v,sd)
def raster_weights(g,r,s,t):
    if r.crs.to_epsg()!=4326 or s.crs!=r.crs or s.transform!=r.transform or s.shape!=r.shape:
        raise ValueError("Unexpected native raster grid")
    if r.transform.b or r.transform.d:raise ValueError("Rotated raster")
    if not g.intersects(box(*r.bounds)):return {}
    w=geometry_window(r,[mapping(g)],boundless=False)
    av=r.read(1,window=w,masked=True).astype("float64").filled(np.nan)*r.scales[0]+r.offsets[0]
    sv=s.read(1,window=w,masked=True).astype("float64").filled(np.nan)*s.scales[0]+s.offsets[0]
    tr=r.window_transform(w);out={}
    for iy,ix in zip(*np.nonzero(np.isfinite(av)&np.isfinite(sv)&(av>=0)&(sv>=0))):
        x0,y0=tr*(int(ix),int(iy));x1,y1=tr*(int(ix)+1,int(iy)+1)
        ha=area(g.intersection(box(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1))))
        if ha>1e-10:out[(t,int(w.row_off)+int(iy),int(w.col_off)+int(ix))]=(ha,float(av[iy,ix]),float(sv[iy,ix]))
    return out
def common(a,b,cf):
    keys=set(a)&set(b);aa={k:a[k] for k in keys};bb={k:b[k] for k in keys}
    for k in keys:
        if abs(a[k][0]-b[k][0])>1e-8:raise ValueError("Common pixel area differs")
    if not keys:return {"common_ha":0.0,"stock_start_tco2":None,"stock_end_tco2":None,"stock_change_tco2":None,"change_sd_correlated_upper_tco2":None}
    x=totals(aa,cf);y=totals(bb,cf)
    return {"common_ha":x["covered_ha"],"stock_start_tco2":x["co2_stock_t"],"stock_end_tco2":y["co2_stock_t"],
        "stock_change_tco2":y["co2_stock_t"]-x["co2_stock_t"],
        "change_sd_correlated_upper_tco2":x["co2_sd_correlated_t"]+y["co2_sd_correlated_t"]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--parcels",required=True);p.add_argument("--out-dir",required=True)
    p.add_argument("--years",nargs=2,type=int,default=[2023,2024]);p.add_argument("--carbon-fraction",type=float,default=.47)
    a=p.parse_args();cf=a.carbon_fraction;years=a.years
    if not 0<cf<=1 or not 2015<=years[0]<years[1]<=2024:p.error("Invalid years or carbon fraction")
    fs=json.loads(Path(a.parcels).read_text())["features"];out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
    geoms=[shape(f["geometry"]) for f in fs];union=unary_union(geoms);ha=area(union)
    if abs(sum(area(g) for g in geoms)-ha)>1e-5:raise ValueError("Overlapping parcels; resolve before stock totals")
    w,s,e,n=union.bounds
    tiles=sorted({tile(y+.001,x+.001) for y in range(math.floor(s/10)*10,math.floor(n/10)*10+1,10) for x in range(math.floor(w/10)*10,math.floor(e/10)*10+1,10)})
    units=[];parcels=[];sources=[];total={y:{} for y in years}
    with tempfile.TemporaryDirectory() as d:
        from contextlib import ExitStack
        with ExitStack() as stack:
            rasters={}
            for year in years:
                for t in tiles:
                    pair=[]
                    for k in ("AGB","AGB_SD"):
                        u=url(year,t,k);f=Path(d)/(str(year)+t+k+".tif");download(u,f)
                        r=stack.enter_context(rasterio.open(f));pair.append(r)
                        sources.append({"url":u,"bytes":f.stat().st_size,"crs":str(r.crs),"resolution":list(r.res),"nodata":r.nodata,"bounds":list(r.bounds)})
                    rasters[year,t]=pair
            for year in years:
                footprint=unary_union([box(*rasters[year,t][0].bounds) for t in tiles])
                if not footprint.covers(union):raise ValueError("Selected tiles do not cover requested geography: "+str([(t,tuple(rasters[year,t][0].bounds)) for t in tiles]))
            for t in tiles:
                x=rasters[years[0],t][0];y=rasters[years[1],t][0]
                if x.transform!=y.transform or x.shape!=y.shape or x.crs!=y.crs:raise ValueError("Interannual grids differ")
            for f in fs:
                pid=str(f["id"]);parts,pha=intersections(f,10);pw={y:{} for y in years}
                for c,part in parts.items():
                    g=shape(part["geometry"]);ww={y:{} for y in years}
                    for year in years:
                        for t in tiles:add(ww[year],raster_weights(g,*rasters[year,t],t))
                        add(pw[year],ww[year])
                    units.append({"parcel_id":pid,"h3_id":c,"area_ha":part["area_ha"],"stock":{str(y):totals(ww[y],cf) for y in years},"change":common(ww[years[0]],ww[years[1]],cf)})
                for y in years:
                    direct={}
                    for t in tiles:add(direct,raster_weights(shape(f["geometry"]),*rasters[y,t],t))
                    if bool(direct)!=bool(pw[y]) or (direct and not math.isclose(totals(direct,cf)["biomass_t"],totals(pw[y],cf)["biomass_t"],rel_tol=1e-5,abs_tol=1e-5)):raise ValueError("H3 biomass rollup mismatch")
                    add(total[y],pw[y])
                parcels.append({"parcel_id":pid,"area_ha":pha,"stock":{str(y):totals(pw[y],cf) for y in years},"change":common(pw[years[0]],pw[years[1]],cf)})
    summary={"source":"ESA CCI Biomass v7.0","doi":DOI,"retrieved_at":datetime.now(timezone.utc).isoformat(),"years":years,
        "parcels":len(fs),"hex_parcel_units":len(units),"area_ha":ha,"carbon_fraction_assumed":cf,"stock":{str(y):totals(total[y],cf) for y in years},
        "change":common(total[years[0]],total[years[1]],cf),"sources":sources,
        "warning":"Native ~100 m forest woody AGB product. Fractional pixel overlap allocates stock, not independent subpixel estimates. No extrapolation for missing pixels. SD fully correlated scenario, not a confidence interval; excludes model bias, land-use applicability and carbon fraction uncertainty. Stock change is not verified sequestration or credits."}
    (out/"carbon-summary.json").write_text(json.dumps(summary,allow_nan=False))
    (out/"carbon-parcels.json").write_text(json.dumps({"summary":summary,"results":parcels},allow_nan=False))
    (out/"carbon-hexagons.json").write_text(json.dumps({"summary":summary,"results":units},allow_nan=False))
    print(json.dumps(summary,allow_nan=False))
    if not summary["change"]["common_ha"]:raise SystemExit("No common biomass coverage; no carbon estimate")
if __name__=="__main__":main()
