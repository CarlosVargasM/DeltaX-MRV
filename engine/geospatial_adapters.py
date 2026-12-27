"""Opt-in shared geospatial adapters: metadata and isolated native numerical reads.

No persistent storage or automatic acquisition is performed here. Production callers
must use both existing central archives and reconcile exact native identities first.
Catalog results are never observations. No product is resampled or substituted.
"""
import argparse
import hashlib
import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

REGISTRY_PATH = Path(__file__).with_name("geospatial_sources.json")
CMR = "https://cmr.earthdata.nasa.gov/search/granules.json"
MPC_SIGN = "https://planetarycomputer.microsoft.com/api/sas/v1/sign"
REGISTRY = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))["products"]


def window(start=None, end=None, today=None):
    """Start inclusive, end exclusive, Chile calendar; static products bypass dates."""
    today = today or datetime.now(ZoneInfo("America/Santiago")).date()
    start, end = date.fromisoformat(start or "2020-01-01"), date.fromisoformat(end or today.isoformat())
    if not date(2020, 1, 1) <= start < end <= today:
        raise ValueError("Dynamic products require 2020-01-01 <= start < end <= today")
    return start.isoformat(), end.isoformat()


def _period(start, end):
    start, end = window(start, end)
    return start + "T00:00:00Z", (date.fromisoformat(end)-timedelta(days=1)).isoformat()+"T23:59:59.999Z"


def _get(url, params=None, method="GET", body=None, headers=None):
    if params:
        url += ("&" if "?" in url else "?") + urlencode(params)
    if urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")
    req = Request(url, data=json.dumps(body).encode() if body is not None else None,
                  headers={"Accept":"application/json","Content-Type":"application/json",
                           "User-Agent":"DeltaX-catalogue/1", **(headers or {})}, method=method)
    with urlopen(req, timeout=90) as response:
        return json.load(response), response.headers


def _geometry(aoi):
    from shapely.geometry import shape
    g = shape(aoi)
    if g.is_empty or not g.is_valid or g.geom_type not in ("Polygon", "MultiPolygon"):
        raise ValueError("Invalid territorial polygon")
    w,s,e,n = g.bounds
    if not (-180<=w<e<=180 and -90<=s<n<=90 and e-w<180):
        raise ValueError("AOI outside supported WGS84 extent")
    return g


def _clean_url(href):
    p = urlsplit(href)
    return urlunsplit((p.scheme,p.netloc,p.path,"",""))


def _dedup(items, identity):
    seen=set()
    for item in items:
        key=identity(item)
        if key in seen:
            continue
        seen.add(key)
        yield item


def stac(key, aoi, start=None, end=None, request=_get):
    spec=REGISTRY[key]
    g=_geometry(aoi)
    url=spec["endpoint"]
    params={"collections":spec["collection"],"bbox":",".join(map(str,g.bounds)),"limit":100}
    if spec["kind"]!="stac_static":
        params["datetime"]="/".join(_period(start,end))
    method,body="GET",None
    visited=set()
    host=urlsplit(url).netloc
    while url:
        signature=json.dumps([url,params,method,body],sort_keys=True)
        if signature in visited:
            raise RuntimeError("Repeated STAC page")
        visited.add(signature)
        response,_=request(url,params,method,body)
        for feature in response["features"]:
            if feature["collection"]!=spec["collection"]:
                raise ValueError("Unexpected STAC collection")
            # Bounding-box response is candidate only; exact polygon overlap checked when supplied.
            if feature.get("geometry"):
                from shapely.geometry import shape
                if not g.intersects(shape(feature["geometry"])):continue
            yield feature
        link=next((x for x in response.get("links",[]) if x.get("rel")=="next"),None)
        if not link:break
        url=urljoin(url,link["href"])
        if urlsplit(url).netloc!=host or urlsplit(url).scheme!="https":
            raise ValueError("Unexpected pagination origin")
        method=link.get("method","GET").upper()
        if method not in ("GET","POST"):raise ValueError("Unsupported STAC method")
        if method=="POST":
            # STAC next-link merge retains the original search parameters when requested.
            original={**(body or {}),**(params or {})}
            body={**original,**link.get("body",{})} if link.get("merge") else link.get("body",{})
        else:body=None
        params=None


def cmr(key,aoi,start=None,end=None,request=_get):
    spec=REGISTRY[key]
    selector={"collection_concept_id":spec["collection_concept_id"]} if spec.get("collection_concept_id") else {"short_name":spec["collection"],"version":spec["version"]}
    params={**selector,
            "bounding_box":",".join(map(str,_geometry(aoi).bounds)),
            "temporal":",".join(_period(start,end)),"page_size":2000}
    token=None;seen=set()
    while True:
        data,headers=request(CMR,params,headers={"CMR-Search-After":token} if token else {})
        batch=data["feed"]["entry"]
        for item in batch:
            if item["id"] in seen:raise RuntimeError("CMR repeated granule/page")
            seen.add(item["id"]);yield item
        hits=headers.get("CMR-Hits")
        if hits is not None and len(seen)==int(hits):break
        if not batch:
            if hits is not None and len(seen)!=int(hits):raise RuntimeError("CMR incomplete search")
            break
        new=headers.get("CMR-Search-After")
        if not new:
            if (hits is not None and len(seen)!=int(hits)) or len(batch)>=params["page_size"]:
                raise RuntimeError("CMR missing continuation")
            break
        if new==token:raise RuntimeError("CMR repeated continuation")
        token=new


def asf(key,aoi,start=None,end=None):
    # ASF's official client handles pagination. No product or scene-count cap.
    import asf_search
    spec=REGISTRY[key]
    start,end=_period(start,end)
    selection={"dataset":[spec["collection"]]} if key=="opera_rtc_s1" else {"platform":[spec["collection"]]}
    g=_geometry(aoi)
    # The ASF endpoint rejects lengthy WKT (431); use an envelope for discovery,
    # then test the original polygon against the returned footprint, never simplify
    # the master used for numerical sampling.
    import ssl
    from shapely.geometry import shape
    session=asf_search.ASFSession()
    ca=ssl.get_default_verify_paths().cafile
    if ca:session.verify=ca
    try:
        results=asf_search.geo_search(**selection,processingLevel=[spec["level"]],
                                      intersectsWith=g.envelope.wkt,start=start,end=end,
                                      session=session)
        for product in results:
            item=product.geojson()
            if item.get("geometry") and not g.intersects(shape(item["geometry"])):continue
            yield item
    finally:session.close()


def discover(key,aoi,start=None,end=None):
    spec=REGISTRY[key]
    _geometry(aoi)
    if spec["kind"]=="mrv_sentinel":
        # Reuse unchanged MRV implementation and its radiometric collection identity.
        from sentinel_ndvi import discover as sentinel_discover
        start,end=_period(start,end)
        items=sentinel_discover(aoi,start[:10],end[:10])
    elif spec["kind"] in ("stac","stac_static"):items=stac(key,aoi,start,end)
    elif spec["kind"]=="cmr":items=cmr(key,aoi,start,end)
    elif spec["kind"]=="asf":items=asf(key,aoi,start,end)
    else:raise ValueError("Source in evaluation; no automatic acquisition")
    def ident(i):
        return i.get("id") or i["properties"]["fileID"]
    for item in _dedup(items,ident):
        yield {"type":"catalog_metadata_not_measurement","source_key":key,"collection":spec["collection"],
               "version":spec["version"],"candidate_id":ident(item),"item":item}


def official_identity(candidate):
    """Exact product identity candidate, NOT proof of cross-provider equivalence."""
    key=candidate["source_key"];item=candidate["item"];props=item.get("properties",{})
    if key in ("s2_earthsearch","cdse_s2_l2a"):
        original=props.get("s2:product_uri") or props.get("productIdentifier")
        # CDSE productIdentifier can be a path: no speculative extraction.
        if original and "/" not in original:return ("Sentinel-2 L2A",original)
    if key in ("landsat_mpc","usgs_landsat_sr","usgs_landsat_st"):
        original=props.get("landsat:product_id")
        # The two USGS science products are not aliases of each other.
        if original:return ("Landsat C2 L2",original)
    return (key,candidate["collection"],candidate["version"],candidate["candidate_id"])


def source_href(key,asset):
    href=asset["href"]
    p=urlsplit(href)
    if key=="glo30_direct" and p.scheme=="s3" and p.netloc=="copernicus-dem-30m":
        href="https://copernicus-dem-30m.s3.amazonaws.com"+p.path
        p=urlsplit(href)
    if p.scheme!="https" or p.username or p.password:
        raise ValueError("Only HTTPS source assets")
    if key=="landsat_mpc":
        if not (p.hostname or "").endswith(".blob.core.windows.net"):
            raise ValueError("Unexpected Planetary Computer asset host")
        signed,_=_get(MPC_SIGN,{"href":href})
        actual=urlsplit(signed["href"])
        if (actual.scheme,actual.netloc,actual.path)!=(p.scheme,p.netloc,p.path):
            raise ValueError("Signing changed asset identity")
        return signed["href"]
    return href


def _metadata(key, asset_key, asset, ds, band):
    bands=asset.get("raster:bands",[])
    meta=bands[band-1] if len(bands)>=band else {}
    scale=meta.get("scale",ds.scales[band-1])
    offset=meta.get("offset",ds.offsets[band-1])
    unit=meta.get("unit") or ds.units[band-1]
    # No conversion for QA flags; preserve raw values, source mask and QA asset separately.
    qa=asset_key.lower().startswith(("qa","scl","mask","layover","shadow"))
    if key=="s2_earthsearch" and asset_key in ("red","green","blue","nir","nir08","nir09","rededge1","rededge2","rededge3","swir16","swir22","coastal"):
        if "scale" not in meta or "offset" not in meta:raise ValueError("Missing Sentinel STAC scale/offset")
        unit="1"
    elif key=="glo30_direct" and asset_key=="data":
        unit="m"
    elif key=="landsat_mpc" and not qa:
        if not meta or "scale" not in meta or "offset" not in meta:
            raise ValueError("Missing Landsat STAC scale/offset")
        if asset_key in ("red","green","blue","nir08","swir16","swir22","coastal","nir"):unit="1"
        if asset_key in ("lwir11","lwir","st"):unit="K"
    elif key=="opera_rtc_s1" and asset_key.upper() in ("VV","VH","HH","HV"):unit="gamma0_power"
    if not math.isfinite(float(scale)) or not math.isfinite(float(offset)):raise ValueError("Nonfinite radiometry")
    return {"scale":float(scale),"offset":float(offset),"unit":unit,"qa_asset":qa,
            "native_dtype":ds.dtypes[band-1],"nodata":str(ds.nodatavals[band-1]),
            "stac_nodata":meta.get("nodata"),
            "stac_raster_band":meta}


def native_pixels(key,asset_key,asset,aoi,band=1,href=None):
    """Yield original native-grid numeric cells only, no files or resampling.
    Mask = source no-data + AOI intersection; not a scientific cloud/layover screen.
    A caller must retain QA assets and apply product-specific policy downstream.
    """
    import numpy as np
    import rasterio
    from rasterio.features import geometry_mask,geometry_window
    from rasterio.errors import WindowError
    from rasterio.warp import transform_geom
    from rasterio.windows import Window,intersection
    _geometry(aoi)
    if key not in ("s2_earthsearch","landsat_mpc","glo30_direct","opera_rtc_s1"):
        raise ValueError("Product needs its own native reader")
    if asset_key.lower() in ("visual","preview","thumbnail","tci"):
        raise ValueError("Visualization asset excluded")
    href=href or source_href(key,asset)
    def remote_opener(path, mode="rb"):
        from http_range_reader import HTTPRangeReader
        if path!=href:raise FileNotFoundError("Only requested native asset may be opened")
        return HTTPRangeReader(href)
    # Local originals are allowed only when explicitly provided by the caller.
    # Use Python TLS for HTTP ranges instead of disabling GDAL certificate verification.
    kwargs={"opener":remote_opener} if href.startswith("https://") else {}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_TIMEOUT="45"):
        with rasterio.open(href,**kwargs) as ds:
            if not ds.crs or not 1<=band<=ds.count:raise ValueError("Missing native grid or band")
            geom=transform_geom("EPSG:4326",ds.crs,aoi)
            try:
                w=geometry_window(ds,[geom])
                w=intersection(w,Window(0,0,ds.width,ds.height))
            except WindowError:return
            meta=_metadata(key,asset_key,asset,ds,band)
            grid={"crs":ds.crs.to_wkt(),"transform":list(ds.transform)[:6],
                  "width":ds.width,"height":ds.height}
            gid=hashlib.sha256(json.dumps(grid,sort_keys=True).encode()).hexdigest()
            # Fixed read chunks are an IO implementation detail, not a limit on AOI.
            for y in range(int(w.row_off),int(w.row_off+w.height),512):
                for x in range(int(w.col_off),int(w.col_off+w.width),512):
                    block=Window(x,y,min(512,int(w.col_off+w.width)-x),min(512,int(w.row_off+w.height)-y))
                    data=ds.read(band,window=block,masked=True)
                    mask=geometry_mask([geom],out_shape=data.shape,transform=ds.window_transform(block),invert=True,all_touched=True)
                    invalid=np.ma.getmaskarray(data)
                    for r,c in zip(*np.where(mask)):
                        raw=data.data[r,c].item()
                        valid=not invalid[r,c] and bool(np.isfinite(raw))
                        if meta["stac_nodata"] is not None:
                            valid=valid and raw!=float(meta["stac_nodata"])
                        value=None
                        if valid and meta["unit"] is not None and not meta["qa_asset"]:
                            # MRV-compatible Sentinel radiometry, without scene resampling.
                            if key=="s2_earthsearch" and meta["unit"]=="1":
                                from sentinel_ndvi import physical
                                value=float(physical(np.array([raw]),asset)[0])
                            else:value=float(raw*meta["scale"]+meta["offset"])
                        yield {"grid_id":gid,"grid":grid,"col":x+int(c),"row":y+int(r),
                               "raw":raw if np.isfinite(raw) else None,"physical":value,"source_valid":bool(valid),
                               "quality":"source_mask_only","asset":_clean_url(asset["href"]),
                               "band":band,"asset_key":asset_key,"metadata":meta}


def master_inventory(root):
    """Read all current approved territories; verify digests using the authoritative reader."""
    from master_aoi import territory_polygons,geometry_sha256
    from shapely.ops import unary_union
    from shapely.geometry import mapping
    root=Path(root)
    rows=json.loads((root/"engine/DeltaX-Master-Cooperatives.json").read_text())
    geom_file=root/"engine/DeltaX-Master-Geometries.json"
    master=json.loads(geom_file.read_text());items={}
    for row in rows:
        tid=row["id"]
        if tid in items:raise ValueError("Duplicate master territory")
        _,polys=territory_polygons(tid,root)
        geom=unary_union(polys)
        _geometry(mapping(geom))
        items[tid]={"country":row["country"],"geometry":mapping(geom),
                    "geometry_sha256":geometry_sha256(tid,master)}
    if set(items)!=set(master["cooperatives"])|set(master["additional_sites"]):
        raise ValueError("Master list and geometry records disagree")
    return {"master_sha256":hashlib.sha256(geom_file.read_bytes()).hexdigest(),"territories":items}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master-root",type=Path,required=True)
    p.add_argument("--territory",required=True,help="Any ID from the current master, or all")
    p.add_argument("--source",choices=REGISTRY,required=True)
    p.add_argument("--start");p.add_argument("--end",help="Exclusive date (Chile)")
    p.add_argument("--catalog-only",action="store_true",required=True)
    a=p.parse_args(argv)
    master=master_inventory(a.master_root)
    selected=master["territories"] if a.territory=="all" else {a.territory:master["territories"][a.territory]}
    for tid,g in selected.items():
        for c in discover(a.source,g["geometry"],a.start,a.end):
            print(json.dumps({"territory":tid,"geometry_sha256":g["geometry_sha256"],
                              "master_sha256":master["master_sha256"],
                              "source_key":c["source_key"],"candidate_id":c["candidate_id"],
                              "collection":c["collection"],"version":c["version"],
                              "official_identity_candidate":official_identity(c),
                              "type":c["type"]},allow_nan=False),flush=True)

if __name__=="__main__":main()
