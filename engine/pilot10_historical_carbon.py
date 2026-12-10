"""Historical stock over PILOT-10HA only, using the existing ESA CCI algorithm."""
import json, math, tempfile
from pathlib import Path
from contextlib import ExitStack
from shapely.geometry import shape,box
import requests,rasterio
from parameters import load
from esa_biomass import tile,url,raster_weights,totals,common,DOI
def main():
    pilot=next(r for r in load()["pilot_scope"] if r["code"]=="PILOT-10HA")
    g=shape(json.loads(pilot["geometry_geojson"]))
    t=tile(g.centroid.y,g.centroid.x)
    years=(2023,2024);cf=.47;weights={};sources=[]
    for y in years:
        with ExitStack() as stack:
            pair=[]
            for k in ("AGB","AGB_SD"):
                u=url(y,t,k)
                with requests.get(u,headers={"Range":"bytes=0-4095"},stream=True,timeout=(20,30)) as resp:
                    resp.raise_for_status()
                    if resp.status_code!=206: raise RuntimeError("Remote service does not support bounded byte-range reads: "+u)
                r=stack.enter_context(rasterio.open(u));pair.append(r)
                sources.append({"url":u,"year":y,"type":k,"resolution":list(r.res),"crs":str(r.crs)})
            if not box(*pair[0].bounds).covers(g):raise RuntimeError("Wrong raster tile")
            weights[y]=raster_weights(g,*pair,t)
    result={"pilot":pilot["code"],"scope_geometry":json.loads(pilot["geometry_geojson"]),"source":"ESA CCI Biomass v7.0","doi":DOI,"carbon_fraction_assumed":cf,"native_resolution_m":100,"stock":{str(y):totals(weights[y],cf) for y in years},"change":common(weights[years[0]],weights[years[1]],cf),"sources":sources,"native_pixel_evidence":{str(y):[{"tile":k[0],"row":k[1],"col":k[2],"area_ha":v[0],"agb_mg_ha":v[1],"sd_mg_ha":v[2]} for k,v in sorted(weights[y].items())] for y in years},"note":"Historical woody aboveground stock; no current 2026 estimate or credit inference."}
    result.update(origin="external_reference_only",excluded_from_operational_results=True)
    out=Path("evidence/pilot10-esa-reference-2023-2024.json");out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2))
    print(json.dumps({"stock":result["stock"],"change":result["change"]},allow_nan=False))
if __name__=="__main__":main()
