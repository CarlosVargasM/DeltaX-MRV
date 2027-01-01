"""Aboveground woody biomass and stored CO2 of every territory of the master, from ESA CCI Biomass.

The global 100 m maps are built by their authors from radar and spaceborne LiDAR. They give an
annual stock for the whole territory without field measurements, independent from the NDVI model of
DeltaX-EarthEngine. Each value is an estimate of a published map, never a measurement of the site.
The stock of one year is not a capture; the change between years is shown with its uncertainty.
"""
import argparse,json,math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
import numpy as np,rasterio
from rasterio.windows import from_bounds,Window
from shapely.geometry import box
from shapely.ops import unary_union
from shapely.prepared import prep
from esa_biomass import DOI,tile,url
from hexagon_indices import area
from master_aoi import ROOT,geometry_sha256,territory_polygons

YEARS=(2015,2016,2017,2018,2019,2020,2021,2022,2023,2024)
CARBON_FRACTION=.47   # IPCC 2006, tropical woody biomass, as engine/esa_biomass.py
MIN_COVERAGE=.70      # Same screen as the other territorial series

def groups(polygons,cell=.1):
    """Nearby parcels are read together. The union counts shared land once."""
    found={}
    for g in getattr(unary_union(polygons),"geoms",[unary_union(polygons)]):
        c=g.representative_point();found.setdefault((math.floor(c.x/cell),math.floor(c.y/cell)),[]).append(g)
    return [unary_union(v) for _,v in sorted(found.items())]

def pixel_hectares(geometry,transform,window):
    """Hectares of the territory inside every native pixel of the window."""
    out=np.zeros((int(window.height),int(window.width)));inside=prep(geometry)
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            x0,y0=transform*(window.col_off+j,window.row_off+i);x1,y1=transform*(window.col_off+j+1,window.row_off+i+1)
            pixel=box(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1))
            if inside.contains(pixel):out[i,j]=area(pixel)
            elif inside.intersects(pixel):out[i,j]=area(geometry.intersection(pixel))
    return out

def read(source,window):
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_MAX_RETRY="4",GDAL_HTTP_RETRY_DELAY="3",GDAL_HTTP_TIMEOUT="60"),rasterio.open(source) as r:
        return r.read(1,window=window,masked=True).astype("float64").filled(np.nan)*r.scales[0]+r.offsets[0]

def grid(geometry,source):
    with rasterio.open(source) as r:
        if r.crs.to_epsg()!=4326 or r.transform.b or r.transform.d:raise ValueError("Unexpected native grid")
        w=from_bounds(*geometry.bounds,transform=r.transform)
        c,l=math.floor(w.col_off),math.floor(w.row_off)
        return r.transform,Window(c,l,math.ceil(w.col_off+w.width)-c,math.ceil(w.row_off+w.height)-l)

def year_total(parts,year,reader=read):
    """Stock of one year. The deviations are added as if fully correlated, the cautious case."""
    covered=biomass=deviation=total=0.
    for part in parts:
        value,sd=(reader(part["source"](year,k),part["window"]) for k in ("AGB","AGB_SD"))
        ha=part["hectares"];ok=np.isfinite(value)&np.isfinite(sd)&(value>=0)&(sd>=0)&(ha>0)
        total+=float(ha.sum());covered+=float(ha[ok].sum());biomass+=float((ha*value)[ok].sum());deviation+=float((ha*sd)[ok].sum())
    row={"year":year,"status":"no_data","coverage_pct":round(100*covered/total,2) if total else 0,"biomass_t":None,"biomass_t_ha":None,"biomass_sd_t_ha":None,"co2_t":None,"co2_t_ha":None}
    if total and covered/total>=MIN_COVERAGE:
        co2=CARBON_FRACTION*44/12
        row.update(status="calculated",biomass_t=round(biomass,3),biomass_t_ha=round(biomass/covered,3),biomass_sd_t_ha=round(deviation/covered,3),co2_t=round(biomass*co2,3),co2_t_ha=round(biomass/covered*co2,3))
    return row

def change(rows):
    """Difference between the first and last year, and whether it exceeds the uncertainty of the maps."""
    done=[r for r in rows if r["status"]=="calculated"]
    if len(done)<2:return None
    a,b=done[0],done[-1];d=b["biomass_t_ha"]-a["biomass_t_ha"];sd=math.hypot(a["biomass_sd_t_ha"],b["biomass_sd_t_ha"])
    return {"from":a["year"],"to":b["year"],"biomass_t_ha":round(d,3),"sd_t_ha":round(sd,3),"distinguishable":abs(d)>1.96*sd}

def territory(ident,years,root=ROOT):
    ident,polygons=territory_polygons(ident,root);parts=[]
    for g in groups(polygons):
        c=g.representative_point();t=tile(c.y,c.x)
        source=lambda year,k,t=t:"/vsicurl/"+url(year,t,k)
        transform,window=grid(g,source(years[0],"AGB"));parts.append({"source":source,"window":window,"hectares":pixel_hectares(g,transform,window)})
    rows=[year_total(parts,y) for y in years]
    return {"area_ha":round(area(unary_union(polygons)),4),"native_pixels":int(sum((p["hectares"]>0).sum() for p in parts)),"years":rows,"change":change(rows)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--territory",nargs="+",help="Identifiers of the master; every territory by default")
    p.add_argument("--years",nargs="+",type=int,default=list(YEARS));p.add_argument("--workers",type=int,default=8);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();rows=json.loads((ROOT/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))
    master=json.loads((ROOT/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
    names={r["id"]:r["name"] for r in rows};ids=a.territory or list(names);years=sorted(set(a.years))
    if set(ids)-set(names):p.error("Not in the master: "+", ".join(sorted(set(ids)-set(names))))
    with ThreadPoolExecutor(a.workers) as pool:found=dict(zip(ids,pool.map(lambda i:territory(i,years),ids)))
    result={"schema":"deltax.esa-biomass/1","source":"ESA CCI Biomass v7.0","doi":DOI,"calculated_at":datetime.now(timezone.utc).date().isoformat(),
        "kind":"modelled_estimate","variable":"Aboveground woody biomass, annual map of about 100 m","carbon_fraction":CARBON_FRACTION,"min_coverage_pct":100*MIN_COVERAGE,
        "uncertainty":"Standard deviation of the map added as fully correlated. It excludes bias of the global model at the site.",
        "territories":{i:{"name":names[i],"geometry_sha256":geometry_sha256(i,master),**found[i]} for i in ids}}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=1,allow_nan=False)+"\n",encoding="utf-8")
    for i in ids:
        last=[r for r in found[i]["years"] if r["status"]=="calculated"][-1:];print(i,found[i]["area_ha"],last,found[i]["change"],flush=True)

if __name__=="__main__":main()
