"""Cross original candidate pixel centers with official MARN polygons and catalog-discovered IO map."""
import csv,json,math
from pathlib import Path
from collections import Counter,defaultdict
import requests,numpy as np,rasterio
from rasterio.transform import rowcol
from rasterio.windows import Window
from pyproj import Transformer
from shapely.geometry import shape
from shapely import points
from shapely.strtree import STRtree
from vegetation_types import P,candidate,source_type
from parameters import load
def request(url,params):
    r=requests.get(url,params=params,timeout=50);r.raise_for_status();j=r.json()
    if "error" in j:raise RuntimeError(str(j["error"])[:300])
    return j
def main():
    out=Path("vegetation-extra");out.mkdir(exist_ok=True)
    rows=list(csv.DictReader(Path("input/vegetation-pilot/pixels.csv").open()))
    if not rows:raise ValueError("No pilot records")
    xy=np.array([[float(r["x"]),float(r["y"])] for r in rows])
    ll=np.zeros_like(xy)
    for crs in sorted({r["crs"] for r in rows}):
        ix=np.array([i for i,r in enumerate(rows) if r["crs"]==crs])
        tx=Transformer.from_crs(crs,"EPSG:4326",always_xy=True);ll[ix]=np.column_stack(tx.transform(xy[ix,0],xy[ix,1]))
    bbox=[float(ll[:,0].min()),float(ll[:,1].min()),float(ll[:,0].max()),float(ll[:,1].max())]
    report={"pixels":len(rows),"sources":{},"warnings":["MARN polygon reference dates and scale not established; no current verification.","IO annual proxy shares optical inputs; no coffee or species inference.","All verified biomass fields remain null."]}
    marn=[[] for r in rows]
    try:
        base=P["marn_ecosystem_url"];meta=request(base,{"f":"json"})
        (out/"marn-layer-metadata.json").write_text(json.dumps(meta,ensure_ascii=False))
        from concurrent.futures import ThreadPoolExecutor
        groups=defaultdict(list)
        for i,(lon,lat) in enumerate(ll):groups[(math.floor(lon/.025),math.floor(lat/.025))].append(i)
        def find_ids(ix):
            v=ll[ix];w,s,e,n=v[:,0].min(),v[:,1].min(),v[:,0].max(),v[:,1].max()
            geom={"xmin":float(w)-1e-7,"ymin":float(s)-1e-7,"xmax":float(e)+1e-7,"ymax":float(n)+1e-7,"spatialReference":{"wkid":4326}}
            params={"f":"json","where":"1=1","geometry":json.dumps(geom),"geometryType":"esriGeometryEnvelope","inSR":4326,"spatialRel":"esriSpatialRelIntersects","returnIdsOnly":"true"}
            try:
                found=request(base+"/query",params).get("objectIds") or []
                if len(found)>4000:raise ValueError("Group polygon limit exceeded")
                return found,None
            except Exception as ex:return [],{"pixels":len(ix),"error":str(ex)[:250]}
        ids=set();query_errors=[]
        with ThreadPoolExecutor(max_workers=4) as pool:
            for i,(found,err) in enumerate(pool.map(find_ids,groups.values())):
                ids.update(found)
                if err:query_errors.append(err)
                print(json.dumps({"marn_group":i+1,"total_groups":len(groups),"ids":len(found),"error":err}),flush=True)
        ids=sorted(ids)
        report["marn_query_groups"]=len(groups);report["marn_query_errors"]=query_errors
        if not ids and query_errors:raise RuntimeError("No successful polygon search")
        def download_group(ids0):
            try:
                q=request(base+"/query",{"f":"geojson","objectIds":",".join(map(str,ids0)),"outFields":"objectid,clasifecosistema,cobertura,clasifunesco","returnGeometry":"true","outSR":4326})
                if q.get("exceededTransferLimit"):raise ValueError("Truncated polygon batch")
                return q.get("features",[]),None
            except Exception as ex:return [],{"ids":len(ids0),"error":str(ex)[:250]}
        features=[];download_errors=[]
        with ThreadPoolExecutor(max_workers=4) as pool:
            for batch,err in pool.map(download_group,[ids[i:i+50] for i in range(0,len(ids),50)]):
                features.extend(batch)
                if err:download_errors.append(err)
        report["marn_download_errors"]=download_errors
        (out/"marn-polygons.geojson").write_text(json.dumps({"type":"FeatureCollection","features":features},ensure_ascii=False))
        usable=[];attrs=[]
        for f in features:
            if f.get("geometry") is None:continue
            g=shape(f["geometry"])
            if not g.is_valid or g.is_empty:continue
            usable.append(g);attrs.append(f["properties"])
        if usable:
            tree=STRtree(usable);matches=tree.query(points(ll[:,0],ll[:,1]),predicate="intersects")
            for pi,gi in zip(*matches):marn[int(pi)].append(attrs[int(gi)])
        labels=Counter()
        for m in marn:
            if not m:labels["unmapped"]+=1
            elif len(m)>1:labels["overlap_unresolved"]+=1
            else:labels[str(m[0].get("cobertura") or "missing_label")]+=1
        report["sources"]["MARN"]={"status":"partial_reference" if query_errors or download_errors else "polygon_intersection_reference_only","catalog_ids":len(ids),"downloaded_polygons":len(features),"usable_polygons":len(usable),"pixel_labels":dict(labels),"reference_date":None,"layer":base}
    except Exception as e:report["sources"]["MARN"]={"status":"unavailable","error":str(e)[:350]}
    io=np.full(len(rows),np.nan);year=None
    try:
        endpoint=P["io_stac_url"];collection=P["io_stac_collection"]
        r=requests.post(endpoint,json={"collections":[collection],"bbox":bbox,"datetime":"2024-01-01T00:00:00Z/2025-12-31T23:59:59Z","limit":100},timeout=45);r.raise_for_status()
        items=r.json()["features"];items.sort(key=lambda x:x["properties"].get("datetime",""),reverse=True)
        (out/"io-stac.json").write_text(json.dumps(items))
        for item in items:
            dt=item["properties"].get("datetime") or item["properties"].get("start_datetime")
            if not dt:continue
            y=int(dt[:4]);a=item["assets"].get("data")
            if not a:continue
            href=a["href"];signed=href
            if "blob.core.windows.net" in href:
                signed=request("https://planetarycomputer.microsoft.com/api/sas/v1/sign",{"href":href})["href"]
            try:
                with rasterio.Env(GDAL_HTTP_TIMEOUT="30",GDAL_HTTP_MAX_RETRY="1",GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"):
                    with rasterio.open(signed) as ds:
                        if not ds.crs or not ds.crs.is_projected or not all(abs(x-10)<.01 for x in ds.res):raise ValueError("not a native 10m projected raster")
                        t=Transformer.from_crs("EPSG:4326",ds.crs,always_xy=True);xx,yy=t.transform(ll[:,0],ll[:,1]);rr,cc=rowcol(ds.transform,xx,yy);rr=np.asarray(rr);cc=np.asarray(cc)
                        good=(rr>=0)&(rr<ds.height)&(cc>=0)&(cc<ds.width)
                        if good.sum()!=len(rows):continue
                        groups=defaultdict(list)
                        for i,(a0,b0) in enumerate(zip(rr,cc)):groups[(int(a0)//512,int(b0)//512)].append(i)
                        values=np.full(len(rows),np.nan)
                        for (a0,b0),ix in groups.items():
                            win=Window(b0*512,a0*512,min(512,ds.width-b0*512),min(512,ds.height-a0*512));z=ds.read(1,window=win,masked=True).astype("float64").filled(np.nan)
                            values[ix]=z[rr[ix]-a0*512,cc[ix]-b0*512]
                        io=values;year=y
                        report["sources"]["IO"]={"status":"read_annual_proxy","year":year,"item":item["id"],"href":href.split("?")[0],"resolution":list(ds.res),"valid":int(np.isfinite(io).sum())}
                        break
            except Exception as e:report.setdefault("io_errors",[]).append({"item":item["id"],"reason":str(e).split("?")[0][:180]})
        if year is None:report["sources"]["IO"]={"status":"unavailable","catalog_candidates":len(items)}
    except Exception as e:report["sources"]["IO"]={"status":"unavailable","error":str(e).split("?")[0][:300]}
    counts=Counter();io_counts=Counter();cross=Counter()
    with (out/"pixels.csv").open("w",newline="") as f:
        cols=list(rows[0])+["io_stac_class","io_stac_year","io_stac_type","combined_candidate","marn_labels","marn_original_attributes","verified_type"]
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
        for i,r in enumerate(rows):
            scl=float(r["scl_20m_context"]) if r["scl_20m_context"] else float("nan")
            wc=float(r["wc_2021"]) if r["wc_2021"] else float("nan")
            obs=int(r["date"][:4]);typ,ref=candidate(scl,False,wc,io[i],year,obs)
            counts[typ]+=1
            if "IO" in ref:io_counts[ref["IO"]]+=1
            names=[str(v.get("cobertura") or "missing_label") for v in marn[i]]
            for n in names:cross[n]+=1
            w.writerow({**r,"io_stac_class":int(io[i]) if np.isfinite(io[i]) else None,"io_stac_year":year,"io_stac_type":ref.get("IO"),"combined_candidate":typ,"marn_labels":";".join(names),"marn_original_attributes":json.dumps(marn[i],ensure_ascii=False),"verified_type":None})
    report.update(candidate_counts=dict(counts),io_types=dict(io_counts),marn_intersection_labels=dict(cross),verified_type_pixels=0,status="reference_only")
    (out/"summary.json").write_text(json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
