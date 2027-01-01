"""Aboveground biomass from airborne LiDAR heights with a published equation, without field plots.

Reads the canopy grid published by DeltaX-EarthEngine (data/lidar/airborne) and applies the equation
of Taylor et al. (2015), doi:10.1371/journal.pone.0126748, for lowland tropical forest of the Osa
Peninsula (Costa Rica), which follows Asner and Mascaro (2014). It was fitted on plots of about one
hectare, so the heights are averaged per hectare first. The same land is read in the ESA CCI map.

The equation comes from another forest: the result is an estimate, and only a local inventory would
turn it into a calibrated one. It is a stock on the day of the flight, not an annual capture.
"""
import argparse,json,math
from pathlib import Path
from urllib.request import urlopen
import numpy as np,rasterio
from pyproj import Transformer
from esa_biomass import DOI as ESA_DOI,tile,url

GRID="https://raw.githubusercontent.com/CarlosVargasM/DeltaX-EarthEngine/main/data/lidar/airborne/{}.json"
CARBON_FRACTION=.47      # As the other biomass series of the project
RMSE_CARBON=16.7         # Mg C/ha, error of the equation in its own plots
MIN_MEASURED_HA=.5       # Half of a one-hectare block

def carbon_density(height):
    """Mg C/ha from the mean canopy height in metres: basal area and wood density follow the height."""
    h=np.asarray(height,dtype=float)
    return 3.8358*h**.2807*(h*.6767)**.9721*(-.0008*h+.56)**1.3763

def hectares(cells,crs,cell_m,columns):
    """Mean height and measured area of every block of 100 m."""
    lon,lat,height,part=(np.array([c[columns.index(k)] for c in cells],float) for k in ("lon","lat","canopy_mean_m","measured_fraction"))
    x,y=Transformer.from_crs(4326,crs,always_xy=True).transform(lon,lat);area=part*cell_m**2/1e4;blocks={}
    for key,h,a in zip(zip(np.floor(x/100).astype(int),np.floor(y/100).astype(int)),height,area):
        if math.isfinite(h) and a>0:s=blocks.setdefault(key,[0.,0.]);s[0]+=h*a;s[1]+=a
    return [(s/a,a) for s,a in blocks.values() if a>=MIN_MEASURED_HA]

def esa(cells,columns,year):
    """The ESA map on the same measured land, weighted by its area."""
    points=[(c[columns.index("lon")],c[columns.index("lat")]) for c in cells];weight=np.array([c[columns.index("measured_fraction")] for c in cells])
    out=[]
    for kind in ("AGB","AGB_SD"):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_MAX_RETRY="4",GDAL_HTTP_RETRY_DELAY="3"),rasterio.open("/vsicurl/"+url(year,tile(points[0][1],points[0][0]),kind)) as r:
            out.append(np.array([v[0] for v in r.sample(points)],float)*r.scales[0]+r.offsets[0])
    return {"year":year,"biomass_t_ha":round(float(np.average(out[0],weights=weight)),1),"biomass_sd_t_ha":round(float(np.average(out[1],weights=weight)),1),"doi":ESA_DOI}

def estimate(grid):
    blocks=hectares(grid["cells"],grid["crs"],grid["cell_m"],grid["columns"])
    if not blocks:raise ValueError("No hectare with enough measured land")
    height,area=(np.array(v) for v in zip(*blocks));carbon=carbon_density(height);biomass=float(np.average(carbon,weights=area))/CARBON_FRACTION
    return {"hectares_used":len(blocks),"measured_ha":round(float(area.sum()),3),"mean_canopy_m":round(float(np.average(height,weights=area)),2),
        "biomass_t_ha":round(biomass,1),"plot_rmse_t_ha":round(RMSE_CARBON/CARBON_FRACTION,1),"co2_t_ha":round(biomass*CARBON_FRACTION*44/12,1)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--territory",required=True);p.add_argument("--grid",help="Local copy of the canopy grid");p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if a.grid:grid=json.loads(Path(a.grid).read_text(encoding="utf-8"))
    else:
        with urlopen(GRID.format(a.territory),timeout=60) as r:grid=json.load(r)
    if grid["territory"]["id"]!=a.territory:raise ValueError("Territory mismatch")
    row={"geometry_sha256":grid["territory"]["geometry_sha256"],"kind":"modelled_estimate",
        "heights":{k:grid["source"][k] for k in ("provider","doi","acquisition","credit")},"measured_pct_of_territory":grid["measured_pct"],
        "equation":{"doi":"10.1371/journal.pone.0126748","fitted_in":"Osa Peninsula, Costa Rica","form":"ACD=3.8358*TCH^0.2807*(0.6767*TCH)^0.9721*(0.56-0.0008*TCH)^1.3763"},
        "lidar":estimate(grid),"esa_same_land":esa(grid["cells"],grid["columns"],int(grid["source"]["acquisition"][:4])),
        "warning":"Only the measured part of the territory. The equation belongs to another tropical forest; no local field calibration."}
    result=json.loads(a.out.read_text(encoding="utf-8")) if a.out.exists() else {"schema":"deltax.lidar-biomass/1","territories":{}}
    result["territories"][a.territory]=row
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=1,allow_nan=False)+"\n",encoding="utf-8");print(json.dumps({k:row[k] for k in ("lidar","esa_same_land")}))

if __name__=="__main__":main()
