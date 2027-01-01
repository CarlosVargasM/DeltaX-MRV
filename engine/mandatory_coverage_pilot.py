"""Real coverage inventory: SCL + historical WC + mapped infrastructure hints.
No candidate class is a verified biomass observation."""
import json,csv,math
from pathlib import Path
from collections import Counter
from datetime import datetime,timezone
import requests,numpy as np,rasterio
from shapely.geometry import shape,mapping,box,LineString,Polygon,Point
from shapely.ops import transform
from shapely.strtree import STRtree
from pyproj import Transformer
from rasterio.features import geometry_window,geometry_mask
from rasterio.warp import transform_geom
from affine import Affine
from coverage_calibration_pilot import worldcover,read,bands,ratio
from coverage_gate import screen_grid,label,summary,verified_product_status
from sentinel_ndvi import STAC,COLLECTION
from reference_parcel import reference_parcels
from parameters import load
P={r['parameter']:r['value'] for r in load()['infrastructure_source_parameters']}

def osm(bounds,crs):
    w,s,e,n=bounds;bb=f"{s},{w},{n},{e}"
    query=f'[out:json][timeout:40];(way["building"]({bb});way["highway"]({bb});way["amenity"="parking"]({bb}););out geom;'
    errors=[]
    raw=None
    # Public OSM sources; a refused query does not mean absent infrastructure.
    for endpoint in (P["overpass_primary"],P["overpass_secondary"]):
        try:
            r=requests.get(endpoint,params={"data":query},headers={"User-Agent":"DeltaX-MRV research pilot (read-only)"},timeout=35)
            r.raise_for_status();raw=r.json();raw["endpoint"]=endpoint;break
        except Exception as exc:errors.append(str(exc).split("?")[0][:200])
    if raw is None:
        import xml.etree.ElementTree as ET
        endpoint=P["osm_map"]
        r=requests.get(endpoint,params={"bbox":f"{w},{s},{e},{n}"},headers={"User-Agent":"DeltaX-MRV research pilot (read-only)"},timeout=45)
        r.raise_for_status();root=ET.fromstring(r.content)
        nodes={x.attrib["id"]:{"lon":float(x.attrib["lon"]),"lat":float(x.attrib["lat"])} for x in root.findall("node")}
        elements=[]
        for x in root.findall("way"):
            tags={a.attrib["k"]:a.attrib["v"] for a in x.findall("tag")}
            if not ("building" in tags or "highway" in tags or tags.get("amenity")=="parking"):continue
            ids=[a.attrib["ref"] for a in x.findall("nd")]
            if not all(i in nodes for i in ids):continue
            elements.append({"id":x.attrib["id"],"tags":tags,"geometry":[nodes[i] for i in ids],"timestamp":x.attrib.get("timestamp")})
        raw={"endpoint":endpoint,"elements":elements,"previous_errors":errors,"note":"Read-only OSM map snapshot; completeness and feature dates not verified."}
    tf=Transformer.from_crs("EPSG:4326",crs,always_xy=True)
    result=[]
    for e in raw.get("elements",[]):
        tags=e.get("tags",{});pts=[(p["lon"],p["lat"]) for p in e.get("geometry",[])]
        if len(pts)<2:continue
        if tags.get("amenity")=="parking":kind="parking"
        elif "building" in tags:kind="building"
        elif "highway" in tags:kind="road"
        else:continue
        # Road centerline, never infer its width; closed building/parking polygons only.
        if kind=="road":g=LineString(pts)
        elif len(pts)>=4 and pts[0]==pts[-1]:g=Polygon(pts)
        else:continue
        g=transform(tf.transform,g)
        if not g.is_valid or g.is_empty:continue
        surface=tags.get("surface")
        result.append({"id":str(e["id"]),"kind":kind,"surface":surface,"geom":g})
    return result,raw
def main():
    out=Path("mandatory-coverage-pilot");out.mkdir(exist_ok=True)
    fs=reference_parcels()
    f=fs[0];WC=worldcover(shape(f["geometry"]).representative_point());sid=f["properties"]["NDMI_scene"]
    r=requests.get(STAC.rsplit("/",1)[0]+f"/collections/{COLLECTION}/items/{sid}",timeout=60);r.raise_for_status();item=r.json()
    report={"scene":sid,"date":item["properties"]["datetime"],"target_parcel":f["id"],"status":"partial","policy":verified_product_status(),"warnings":["SCL native 20 m; 10 m grid has inherited context. WorldCover 2021 and OSM snapshot are hints only.","Road lines are not road widths; no automatic zero or verified model. Historical map cannot confirm current cover.","Optical SCL only in this pilot; residual clouds not verified."] }
    with rasterio.Env(GDAL_HTTP_TIMEOUT="45",GDAL_HTTP_MAX_RETRY="2",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
        with rasterio.open(item["assets"]["rededge1"]["href"]) as ref:
            geom=shape(transform_geom("EPSG:4326",ref.crs,f["geometry"]))
            # Include nearby settlement and roads, not just agricultural parcel.
            region=geom.envelope.buffer(float(P["pilot_halo_m"])).envelope
            win=geometry_window(ref,[mapping(region)],boundless=True);w,h=int(win.width),int(win.height)
            t=ref.window_transform(win);crs=ref.crs
        bounds=shape(transform_geom(crs,"EPSG:4326",mapping(region))).bounds
        objects=[]
        try:
            objects,raw=osm(bounds,crs)
            (out/"osm-source.json").write_text(json.dumps(raw))
            report["osm"]={"status":"retrieved","endpoint":raw.get("endpoint"),"objects":dict(Counter(x["kind"] for x in objects)),"road_surfaces":dict(Counter(x["surface"] or "unknown" for x in objects if x["kind"]=="road")),"retrieved_at":datetime.now(timezone.utc).isoformat()}
        except Exception as ex:report["osm"]={"status":"unavailable","error":str(ex)[:500]}
        tree=STRtree([o["geom"] for o in objects]) if objects else None
        t10=t*Affine.scale(.5,.5)
        wc=read(WC,crs,t10,w*2,h*2)
        children=wc.reshape(h,2,w,2).transpose(0,2,1,3).reshape(h,w,4)
        mixed=np.isfinite(children).all(axis=-1)&(children.min(axis=-1)!=children.max(axis=-1))
        report["reference_class_counts"]={str(int(k)):int((wc==k).sum()) for k in np.unique(wc[np.isfinite(wc)])}
        for scale,tf,ww,hh,refwc in [(20,t,w,h,children),(10,t10,w*2,h*2,wc[...,None])]:
            data=bands(item,("scl","nir","red","green","blue","swir16"),crs,tf,ww,hh)
            inside=np.ones((hh,ww),bool);parcel=geometry_mask([mapping(geom)],out_shape=inside.shape,transform=tf,invert=True)
            classes,blocked=screen_grid(data["scl"],inside)
            s=summary(classes,blocked,inside,scale)
            s["cloud_qc_available"]=False
            report[f"grid_{scale}m"]=s
            report[f"parcel_{scale}m"]=summary(classes,blocked,parcel,scale)
            n,r,g,b,sw=(data[k] for k in ("nir","red","green","blue","swir16"))
            ndvi=ratio(n-r,n+r);ndwi=ratio(g-n,g+n);bsi=ratio(sw+r-n-b,sw+r+n+b)
            hints=Counter();parcel_hints=Counter()
            path=out/f"pixels-{scale}m.csv"
            with path.open("w",newline="") as fp:
                keys=["scene","date","crs","grid_m","scl_native_m","x","y","inside_parcel","scl","candidate","worldcover_2021_classes","historical_mixed","infrastructure_hints","ndvi","ndwi","bsi_native_limiting_m","bsi_diagnostic","coverage_status","biomass_t","co2_stock_t"]
                wr=csv.DictWriter(fp,fieldnames=keys);wr.writeheader()
                for iy,ix in zip(*np.where(inside)):
                    x0,y0=tf*(int(ix),int(iy));x1,y1=tf*(int(ix)+1,int(iy)+1);pixel=box(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1))
                    evidence=[]
                    for j in ([] if tree is None else tree.query(pixel,predicate="intersects")):
                        obj=objects[int(j)]
                        if obj["kind"]=="road":
                            evidence.append({"kind":"road_centerline","id":obj["id"],"surface":obj["surface"]})
                        else:
                            overlap=pixel.intersection(obj["geom"]).area/pixel.area
                            if overlap>0:evidence.append({"kind":obj["kind"],"id":obj["id"],"surface":obj["surface"],"mapped_fraction":round(overlap,6)})
                    kind,st=label(classes[iy,ix],blocked[iy,ix])
                    # Keep spectral class and infrastructure evidence separate; mapped feature is not confirmed cover.
                    for k in set(x["kind"] for x in evidence):
                        hints[k]+=1
                        if parcel[iy,ix]:parcel_hints[k]+=1
                    wcvalues=sorted(set(int(v) for v in refwc[iy,ix] if np.isfinite(v)))
                    def val(z):return float(z) if np.isfinite(z) else None
                    wr.writerow({"scene":sid,"date":item["properties"]["datetime"],"crs":str(crs),"grid_m":scale,"scl_native_m":20,"x":(x0+x1)/2,"y":(y0+y1)/2,"inside_parcel":bool(parcel[iy,ix]),"scl":int(classes[iy,ix]),"candidate":kind,"worldcover_2021_classes":";".join(map(str,wcvalues)),"historical_mixed":len(wcvalues)>1,"infrastructure_hints":json.dumps(evidence,separators=(",",":")),"ndvi":val(ndvi[iy,ix]),"ndwi":val(ndwi[iy,ix]),"bsi_native_limiting_m":20,"bsi_diagnostic":val(bsi[iy,ix]) if scale==20 else None,"coverage_status":st,"biomass_t":None,"co2_stock_t":None})
            s["mapped_hint_counts"]=dict(hints);report[f"parcel_{scale}m"]["mapped_hint_counts"]=dict(parcel_hints)
        report["status"]="screened_all_pixels_no_verified_biomass"
    (out/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main()
