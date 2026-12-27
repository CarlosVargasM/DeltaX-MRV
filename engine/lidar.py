"""NASA spaceborne LiDAR discovery and ATL08 canopy samples.
Catalog hits are not valid in-parcel shots. HDF5 download may require Earthdata authentication.
"""
import argparse,json,re
from pathlib import Path
from datetime import datetime,timezone
import requests,h5py,numpy as np
from shapely.geometry import shape
from shapely import intersects_xy
from sentinel_ndvi import geometry

CMR="https://cmr.earthdata.nasa.gov/search/granules.json"
PRODUCTS={"GEDI_L4A_V3":{"short_name":"GEDI_L4A_AGB_Density_V3_2508"},
          "GEDI_L4A_V2_1":{"short_name":"GEDI_L4A_AGB_Density_V2_1_2056"},
          "ATL08_V7":{"short_name":"ATL08","version":"007"},
          "ATL03_V7":{"short_name":"ATL03","version":"007"},
          "GEDI_L2A_V3":{"short_name":"GEDI02_A","version":"003"},
          "GEDI_L2B_V3":{"short_name":"GEDI02_B","version":"003"},
          "GEDI_L2A_V2":{"short_name":"GEDI02_A","version":"002"},
          "GEDI_L2B_V2":{"short_name":"GEDI02_B","version":"002"}}
def discover(aoi,start,end,product,limit=None,session=requests):
    if product not in PRODUCTS or (limit is not None and limit<1):raise ValueError("Invalid product or limit")
    if datetime.strptime(start,"%Y-%m-%d")>datetime.strptime(end,"%Y-%m-%d"):raise ValueError("Dates reversed")
    bbox=shape(geometry(aoi)).bounds
    params={**PRODUCTS[product],"bounding_box":",".join(map(str,bbox)),
        "temporal":start+"T00:00:00Z,"+end+"T23:59:59Z","page_size":min(2000,limit) if limit is not None else 2000}
    entries=[];seen=set();token=None;truncated=False
    while True:
        headers={"CMR-Search-After":token} if token else {}
        r=session.get(CMR,params=params,headers=headers)
        r.raise_for_status()
        batch=r.json()["feed"]["entry"]
        if not batch:break
        if any(x["id"] in seen for x in batch):raise RuntimeError("Repeated CMR page")
        seen.update(x["id"] for x in batch);entries.extend(batch)
        response_headers=getattr(r,"headers",{})
        hits=response_headers.get("CMR-Hits")
        next_token=response_headers.get("CMR-Search-After")
        if limit is not None and len(entries)>=limit:
            truncated=len(entries)>limit or (int(hits)>limit if hits is not None else bool(next_token))
            entries=entries[:limit];break
        if hits is not None and len(entries)>=int(hits):break
        if not next_token:
            if (hits is not None and len(entries)<int(hits)) or len(batch)>=params["page_size"]:
                raise RuntimeError("Missing CMR pagination token")
            break
        if next_token==token:raise RuntimeError("Repeated CMR pagination token")
        token=next_token
    return {"product":product,"source":CMR,"query_url":r.url,"retrieved_at":datetime.now(timezone.utc).isoformat(),
       "aoi":aoi,"count":len(entries),"first_page_only":False,"truncated":truncated,
       "granules":[{"id":x["id"],"title":x.get("title"),"start":x.get("time_start"),"end":x.get("time_end"),
          "links":[l.get("href") for l in x.get("links",[]) if l.get("href","").startswith("https://") and not l.get("inherited")]} for x in entries],
       "warning":"Bounding-box granule candidates; not evidence of in-parcel LiDAR coverage."}
def atl08(path,aoi,retain_all=False):
    g=shape(geometry(aoi));out=[]
    with h5py.File(path,"r") as h:
        for beam in h:
            if not re.fullmatch(r"gt[123][lr]",beam):continue
            s=h[beam]["land_segments"]
            keys=["latitude","longitude","canopy/h_canopy"]
            if not all(k in s for k in keys):raise ValueError("Missing ATL08 variables")
            lat,lon,height=(s[k][:] for k in keys)
            geo=np.isfinite(lat)&np.isfinite(lon)&(np.abs(lat)<=90)&(np.abs(lon)<=180)
            good=geo&np.isfinite(height)&(height>=0)&(np.abs(height)<1e20)
            for attr in ("_FillValue","missing_value"):
                if attr in s["canopy/h_canopy"].attrs:
                    good &= height!=float(np.asarray(s["canopy/h_canopy"].attrs[attr]).reshape(-1)[0])
            # Conservative numerical screen only; preserve flags for further version-specific QA.
            ids=np.flatnonzero(geo if retain_all else good);ids=ids[intersects_xy(g,lon[ids],lat[ids])]
            for i in ids:
                row={"beam":beam,"segment_index":int(i),"lat":float(lat[i]),"lon":float(lon[i]),"canopy_height_m":float(height[i]) if np.isfinite(height[i]) else None,"quality":"preliminary_not_validated","quality_pass":bool(good[i])}
                for k in ("msw_flag","cloud_flag_atm","canopy/n_ca_photons","canopy/h_canopy_uncertainty"):
                    if k in s and s[k].ndim==1:
                        v=float(s[k][i]);row[k]=v if np.isfinite(v) and abs(v)<1e20 else None
                out.append(row)
    return {"source":"NASA ICESat-2 ATL08","file":Path(path).name,"aoi":aoi,
        "count":len(out),"samples":out,"sample_mean_canopy_height_m":float(np.mean([r["canopy_height_m"] for r in out if r["quality_pass"]])) if any(r["quality_pass"] for r in out) else None,
        "warning":"Segment centers within AOI; numerical screening only, no parcel-wide height or biomass inference."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--aoi",required=True);p.add_argument("--out",default="lidar-report.json")
    p.add_argument("--start");p.add_argument("--end");p.add_argument("--product",choices=PRODUCTS,default="GEDI_L4A_V3");p.add_argument("--atl08-h5")
    a=p.parse_args();aoi=geometry(json.loads(Path(a.aoi).read_text()))
    if a.atl08_h5:result=atl08(a.atl08_h5,aoi)
    else:
        if not a.start or not a.end:p.error("Dates required for discovery")
        result=discover(aoi,a.start,a.end,a.product)
    Path(a.out).write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in result.items() if k not in ("granules","samples","aoi")},allow_nan=False))
