"""One-scene cloud screening check on a parcel of the master, no paid service or cloud credentials.
Generate s2cloudless probability from matching public L1C TOA bands.
Never substitute a different acquisition or Sen2Cor probability.
"""
import json, os, re, sys, math, xml.etree.ElementTree as ET
from pathlib import Path
import requests, numpy as np, rasterio
from rasterio.features import geometry_window
from rasterio.warp import transform_geom, Resampling
from rasterio.vrt import WarpedVRT
from affine import Affine
from shapely.geometry import mapping, shape
from s2cloudless import S2PixelCloudDetector
from parameters import load
from parcel_indices import analyse_scene
from sentinel_ndvi import STAC, COLLECTION
from reference_parcel import reference_parcels

BUCKET="gcp-public-data-sentinel-2"
BANDS=("B01","B02","B04","B05","B08","B8A","B09","B10","B11","B12")
ALL_BANDS=("B01","B02","B03","B04","B05","B06","B07","B08","B8A","B09","B10","B11","B12")
def objects(prefix):
    names=[]; token=None
    while True:
        args={"prefix":prefix,"fields":"items(name),nextPageToken"}
        if token:args["pageToken"]=token
        r=requests.get(f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o",params=args,timeout=60)
        r.raise_for_status(); j=r.json();names.extend(x["name"] for x in j.get("items",[]))
        token=j.get("nextPageToken")
        if not token:return names

def href(name):
    from urllib.parse import quote
    return f"https://storage.googleapis.com/{BUCKET}/"+quote(name,safe="/")

def l1c(item):
    p=item["properties"]; product=p.get("s2:product_uri") or p.get("s2:product_id") or p.get("sentinel:product_id")
    m=re.search(r"(S2[A-Z])_MSIL2A_(\d{8}T\d{6})_N\d{4}_(R\d{3})_T(\d{2}[A-Z]{3})_",str(product))
    if not m:raise ValueError("L2A product URI unavailable: cannot prove L1C match")
    sat,time,orbit,tile=m.groups()
    prefix=f"tiles/{tile[:2]}/{tile[2]}/{tile[3:]}/{sat}_MSIL1C_{time}_"
    names=objects(prefix)
    products=sorted({n.split("/")[4] for n in names if f"_{orbit}_T{tile}_" in n})
    if not products:raise ValueError("No public L1C product matching acquisition, orbit and tile")
    # Prefer latest generation of the same acquisition, record exact product.
    selected=max(products,key=lambda x:x.split("_")[-1])
    root=prefix.rsplit("/",1)[0]+"/"+selected+"/"
    files=[n for n in names if n.startswith(root)]
    xml=[n for n in files if n.endswith("/MTD_MSIL1C.xml")]
    if len(xml)!=1:raise ValueError("Missing unique L1C radiometry metadata")
    r=requests.get(href(xml[0]),timeout=60);r.raise_for_status()
    tree=ET.fromstring(r.content)
    def local(e):return e.tag.split("}")[-1]
    quant=[float(e.text) for e in tree.iter() if local(e)=="QUANTIFICATION_VALUE"]
    if len(quant)!=1 or quant[0]<=0:raise ValueError("Missing TOA quantification")
    offsets={int(e.attrib["band_id"]):float(e.text) for e in tree.iter() if local(e)=="RADIO_ADD_OFFSET"}
    baseline=int(selected.split("_")[3][1:])
    if baseline>=400 and any(ALL_BANDS.index(b) not in offsets for b in BANDS):
        raise ValueError("Missing mandatory radiometric offsets")
    assets={}
    for b in BANDS:
        paths=[n for n in files if "/IMG_DATA/" in n and n.endswith("_"+b+".jp2")]
        if len(paths)!=1:raise ValueError("Missing unique L1C band "+b)
        assets[b]=href(paths[0])
    return selected,assets,quant[0],offsets

def main():
    out=Path("result");out.mkdir(exist_ok=True)
    report={"status":"not_completed","source":"public Sentinel-2 L1C / s2cloudless","pilot_only":True}
    try:
        f=reference_parcels()[0]
        scene=f["properties"]["NDVI_scene"]
        report.update(parcel_id=f["id"],scene=scene,date=f["properties"]["NDVI_date"])
        url=STAC.rsplit("/",1)[0]+f"/collections/{COLLECTION}/items/{scene}"
        r=requests.get(url,timeout=60);r.raise_for_status();item=r.json()
        if item["id"]!=scene or item["collection"]!=COLLECTION:raise ValueError("Unexpected scene")
        product,assets,q,offsets=l1c(item)
        report.update(l1c_product=product,toa_quantification=q,toa_offsets=offsets,assets=assets)
        params={x["parameter"]:x["value"] for x in load()["cloud_filter_parameters"]}
        halo=math.ceil((params["shadow_projection_distance"]+max(params["cloud_buffer"],params["shadow_buffer"],params["cirrus_buffer"]))/10)+6
        with rasterio.open(item["assets"]["red"]["href"]) as ref:
            geom=transform_geom("EPSG:4326",ref.crs,f["geometry"])
            win=geometry_window(ref,[geom],boundless=True)
            # Align to even 10m pixel boundaries to cover both 10 and 20m pilot grids.
            x=2*math.floor(win.col_off/2)-halo;y=2*math.floor(win.row_off/2)-halo
            w=2*math.ceil((win.col_off+win.width)/2)-x+halo
            h=2*math.ceil((win.row_off+win.height)/2)-y+halo
            t=ref.transform*Affine.translation(x,y);crs=ref.crs
        arr=[]
        with rasterio.Env(GDAL_HTTP_TIMEOUT="60",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
            for b in BANDS:
                with rasterio.open(assets[b]) as src:
                    with WarpedVRT(src,crs=crs,transform=t,width=w,height=h,dtype="float32",src_nodata=0,nodata=float("nan"),resampling=Resampling.bilinear) as vrt:
                        raw=vrt.read(1,masked=True).filled(np.nan)
                # Harmonized reflectance: remove offset; negative TOA values are clamped to zero.
                arr.append(np.maximum((raw+offsets.get(ALL_BANDS.index(b),0))/q,0))
        a=np.stack(arr,axis=-1);valid=np.isfinite(a).all(axis=-1)
        if not valid.any():raise ValueError("No valid L1C observations")
        safe=np.where(valid[...,None],a,0).astype("float32")
        pr=S2PixelCloudDetector(all_bands=False).get_cloud_probability_maps(safe[None,...])[0]*100
        pr=np.where(valid,pr,np.nan).astype("float32")
        path=out/"probability.tif"
        with rasterio.open(path,"w",driver="GTiff",width=w,height=h,count=1,dtype="float32",crs=crs,transform=t,nodata=float("nan"),compress="deflate") as dst:
            dst.write(pr,1);dst.update_tags(source="s2cloudless",l1c_product=product,l2a_scene=scene)
        manifest={scene:{"scene_id":scene,"datetime":item["properties"]["datetime"],"source":"s2cloudless","source_image_id":product,"probability_href":str(path.resolve())}}
        mp=out/"manifest.json";mp.write_text(json.dumps(manifest,indent=2))
        os.environ.pop("DELTAX_S2CLOUDLESS_MANIFEST",None)
        base,e1=analyse_scene(item,[f])
        os.environ["DELTAX_S2CLOUDLESS_MANIFEST"]=str(mp.resolve())
        pilot,e2=analyse_scene(item,[f])
        report.update(baseline=base,pilot=pilot,baseline_errors=e1,pilot_errors=e2,probability_pixels=int(valid.sum()),probability_min=float(np.nanmin(pr)),probability_max=float(np.nanmax(pr)))
        b=base[f["id"]]; a=pilot[f["id"]]
        if e1 or e2 or set(a)!={"NDVI","EVI","SAVI","NDRE","NDMI","NBR"} or set(a)!=set(b):
            raise ValueError("Incomplete six-indicator comparison")
        if any(a[k]["valid_pixels"]>b[k]["valid_pixels"] for k in a):
            raise ValueError("Complementary mask must not increase valid pixels")
        if not any(v["valid_pixels"] for v in a.values()):
            raise ValueError("No accepted pilot pixels; inspect exclusion results")
        report["status"]="real_pilot_executed_not_locally_validated"
    except Exception as ex:
        report["error"]=str(ex)
        raise
    finally:
        (out/"cloud-pilot.json").write_text(json.dumps(report,indent=2,allow_nan=False))
        print(json.dumps({k:report[k] for k in ("status","scene","error") if k in report}),flush=True)
if __name__=="__main__":main()
