"""Read original Sentinel-2 SAFE pixels through CDSE S3 range requests.
Explicitly scoped candidate validation: no imagery on disk, no canonical SQL writes.
"""
import argparse, ast, hashlib, io, json, math, operator, re, sys, uuid
from collections import OrderedDict
from contextlib import ExitStack
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
from copernicus_candidates import Client, ODATA, ProviderError, digest
from copernicus_secondary import s3_client
from spectral_catalog import INDICES, CORE, resolve, BAND_RESOLUTION

BAND_IDS={"B01":0,"B02":1,"B03":2,"B04":3,"B05":4,"B06":5,"B07":6,"B08":7,"B8A":8,"B09":9,"B10":10,"B11":11,"B12":12}
SAFE_NAME=re.compile(r"S2[A-D]_MSIL2A_(\d{8}T\d{6})_N(\d{4})_R\d{3}_T\d{2}[A-Z]{3}_\d{8}T\d{6}\.SAFE")

def safe_prefix(product):
    name=product.get("Name","")
    path=product.get("S3Path","")
    if not SAFE_NAME.fullmatch(name) or not path.startswith("/eodata/Sentinel-2/") or not path.rstrip("/").endswith("/"+name):
        raise ProviderError("product_identity_or_s3_path_invalid")
    return path.removeprefix("/eodata/").rstrip("/")+"/"

def parse_metadata(xml,name,bands):
    if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():raise ProviderError("unexpected_xml_declaration")
    m=SAFE_NAME.fullmatch(name)
    if not m:raise ProviderError("unsupported_product_name")
    try:root=ET.fromstring(xml)
    except ET.ParseError:raise ProviderError("invalid_safe_xml") from None
    def nodes(tag):return [e for e in root.iter() if e.tag.rsplit("}",1)[-1]==tag]
    def unique(tag):
        values={e.text.strip() for e in nodes(tag) if e.text and e.text.strip()}
        if len(values)!=1:raise ProviderError("ambiguous_or_missing_"+tag)
        return values.pop()
    uris={e.text.strip() for tag in ("PRODUCT_URI","PRODUCT_URI_2A") for e in nodes(tag) if e.text and e.text.strip()}
    if uris!={name}:raise ProviderError("safe_product_name_mismatch")
    baseline=unique("PROCESSING_BASELINE")
    try:
        q=float(unique("BOA_QUANTIFICATION_VALUE"))
        b=float(baseline)
        expected=int(m.group(2))/100
    except ValueError:raise ProviderError("non_numeric_safe_metadata") from None
    if not math.isfinite(q) or q<=0 or not math.isclose(b,expected,abs_tol=1e-9):raise ProviderError("safe_radiometry_or_baseline_mismatch")
    offsets={}
    for e in nodes("BOA_ADD_OFFSET"):
        try:idx=int(e.attrib["band_id"]);value=float(e.text)
        except (KeyError,TypeError,ValueError):raise ProviderError("invalid_boa_offset") from None
        if idx in offsets or not math.isfinite(value):raise ProviderError("ambiguous_boa_offset")
        offsets[idx]=value
    if b>=4 and any(BAND_IDS[k] not in offsets for k in bands):
        raise ProviderError("missing_required_boa_offset")
    if b<4 and offsets and any(BAND_IDS[k] not in offsets for k in bands):
        raise ProviderError("incomplete_boa_offset")
    # Product specification: DN zero is NoData; special index values are read if supplied.
    specials={}
    for node in nodes("Special_Values"):
        children={e.tag.rsplit("}",1)[-1]:e.text for e in node}
        if "SPECIAL_VALUE_TEXT" in children and "SPECIAL_VALUE_INDEX" in children:
            try:specials[(children["SPECIAL_VALUE_TEXT"] or "").upper()]=int(children["SPECIAL_VALUE_INDEX"])
            except (ValueError,TypeError):raise ProviderError("invalid_special_value") from None
    if specials.get("NODATA",specials.get("NO_DATA",0))!=0:raise ProviderError("unexpected_nodata")
    return {"product":name,"processing_baseline":baseline,"quantification":q,"nodata":0,
            "special_values":specials,"bands":{k:{"scale":1/q,"offset":offsets.get(BAND_IDS[k],0)/q} for k in bands}}

class Budget:
    def __init__(self,requests,bytes_):
        if requests<1 or bytes_<1:raise ValueError("Explicit positive S3 budgets required")
        self.max_requests=requests;self.max_bytes=bytes_;self.requests=0;self.requested_bytes=0;self.received_bytes=0
    def charge(self,n=0):
        if self.requests+1>self.max_requests or self.requested_bytes+n>self.max_bytes:raise ProviderError("s3_budget_exhausted")
        self.requests+=1;self.requested_bytes+=n
    def report(self):
        return {"s3_requests":self.requests,"s3_max_requests":self.max_requests,"s3_requested_bytes":self.requested_bytes,"s3_received_bytes":self.received_bytes,"s3_max_bytes":self.max_bytes}

def inventory(s3,prefix,budget):
    seen=set();objects={};token=None
    while True:
        budget.charge()
        args={"Bucket":"eodata","Prefix":prefix}
        if token:args["ContinuationToken"]=token
        r=s3.list_objects_v2(**args)
        for row in r.get("Contents",[]):
            key=row["Key"]
            if key in objects or not key.startswith(prefix):raise ProviderError("unexpected_s3_inventory_key")
            if row["Size"]>0:
                if not row.get("ETag"):raise ProviderError("missing_s3_etag")
                objects[key]={"size":int(row["Size"]),"etag":row["ETag"]}
        if not r.get("IsTruncated"):return objects
        token=r.get("NextContinuationToken")
        if not token or token in seen:raise ProviderError("invalid_s3_pagination")
        seen.add(token)

def locate_assets(prefix,objects,bands):
    metadata=prefix+"MTD_MSIL2A.xml"
    if metadata not in objects:raise ProviderError("safe_metadata_missing")
    selected={}
    for band in sorted(set(bands)|{"SCL"}):
        res=20 if band=="SCL" else BAND_RESOLUTION[band]
        suffix=f"_{band}_{res}m.jp2"
        matches=[k for k in objects if k.startswith(prefix+"GRANULE/") and f"/IMG_DATA/R{res}m/" in k and k.endswith(suffix)]
        if len(matches)!=1:raise ProviderError("missing_or_ambiguous_safe_band_"+band)
        selected[band]=matches[0]
    if len({k.split("/IMG_DATA/")[0] for k in selected.values()})!=1:raise ProviderError("mixed_safe_granules")
    return metadata,selected

class RangeReader(io.RawIOBase):
    """GDAL custom opener, strict byte-range budget and small in-memory LRU."""
    def __init__(self,s3,key,meta,budget,block_size=262144,max_blocks=16):
        super().__init__()
        self.s3=s3;self.key=key;self.size=meta["size"];self.etag=meta["etag"];self.budget=budget
        self.block_size=block_size;self.max_blocks=max_blocks;self.pos=0;self.cache=OrderedDict()
    def readable(self):return True
    def seekable(self):return True
    def tell(self):return self.pos
    def seek(self,offset,whence=0):
        if whence==0:pos=offset
        elif whence==1:pos=self.pos+offset
        elif whence==2:pos=self.size+offset
        else:raise ValueError("Unsupported seek")
        if pos<0:raise ValueError("Negative seek")
        self.pos=pos;return pos
    def block(self,block):
        if block in self.cache:
            self.cache.move_to_end(block);return self.cache[block]
        first=block*self.block_size;last=min(self.size,first+self.block_size)-1
        n=last-first+1
        self.budget.charge(n)
        response=self.s3.get_object(Bucket="eodata",Key=self.key,Range=f"bytes={first}-{last}",IfMatch=self.etag)
        body=response["Body"]
        try:
            if response.get("ContentRange")!=f"bytes {first}-{last}/{self.size}" or response.get("ContentLength")!=n or response.get("ETag")!=self.etag:
                raise ProviderError("s3_range_or_etag_mismatch")
            data=body.read(n+1)
            self.budget.received_bytes+=len(data)
            if len(data)!=n:raise ProviderError("s3_range_size_mismatch")
        finally:body.close()
        self.cache[block]=data
        if len(self.cache)>self.max_blocks:self.cache.popitem(last=False)
        return data
    def read(self,n=-1):
        if self.closed:raise ValueError("Closed S3 file")
        if n is None or n<0:n=max(0,self.size-self.pos)
        n=min(n,max(0,self.size-self.pos))
        chunks=[]
        while n:
            block,offset=divmod(self.pos,self.block_size)
            data=self.block(block)
            amount=min(n,len(data)-offset)
            chunks.append(data[offset:offset+amount]);self.pos+=amount;n-=amount
        return b"".join(chunks)
    def readinto(self,b):
        data=self.read(len(b));b[:len(data)]=data;return len(data)

def vector_index(name,bands,scl,inside):
    row=INDICES[name]
    shape=inside.shape
    if any(bands[b].shape!=shape for b in row["bands"]) or scl.shape!=shape:raise ProviderError("unaligned_numeric_samples")
    valid=inside & np.isin(scl,row["scl"])
    for b in row["bands"]:valid &= np.isfinite(bands[b]) & (bands[b]>=0)
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
    def ev(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):return n.value
        if isinstance(n,ast.Name) and n.id in row["bands"]:return bands[n.id]
        if isinstance(n,ast.BinOp) and type(n.op) in ops:return ops[type(n.op)](ev(n.left),ev(n.right))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):return -ev(n.operand)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=="sqrt" and len(n.args)==1:return np.sqrt(ev(n.args[0]))
        raise ProviderError("unsupported_registry_expression")
    with np.errstate(divide="ignore",invalid="ignore",over="ignore"):
        den=ev(ast.parse(row["denominator"],mode="eval").body)
        values=ev(ast.parse(row["numerator"],mode="eval").body)/den
        valid &= np.isfinite(den) & ((np.abs(den) if row["denominator_policy"]=="nonzero" else den)>1e-6) & np.isfinite(values)
        result=np.where(valid,values,np.nan).astype("float32")
    return result

def pixel_digest(pixels,inside,transform,crs):
    """Stable fingerprint of grid, parcel support, valid mask and float32 observations."""
    if pixels.shape!=inside.shape:raise ProviderError("pixel_shape_mismatch")
    valid=inside & np.isfinite(pixels)
    h=hashlib.sha256()
    h.update(json.dumps([str(crs),list(transform),list(inside.shape)],separators=(",",":")).encode())
    h.update(np.ascontiguousarray(inside,dtype=np.uint8).tobytes())
    h.update(np.ascontiguousarray(valid,dtype=np.uint8).tobytes())
    h.update(np.ascontiguousarray(np.where(valid,pixels,0),dtype="<f4").tobytes())
    return h.hexdigest()

def compare_native_reports(left,right):
    """No equating unlike products, geometry, variable or grids; exact match only."""
    keys=("product_name","geometry_sha","master_sha")
    if any(not left.get(k) or left.get(k)!=right.get(k) for k in keys):
        raise ProviderError("different_or_unknown_product_geometry")
    results={}
    for name,a in left["numerical_candidates"].items():
        b=right["numerical_candidates"].get(name)
        if not b:results[name]={"status":"missing_in_comparator"};continue
        if a["grid"]!=b["grid"]:results[name]={"status":"different_grid"};continue
        if not a.get("pixel_sha256") or not b.get("pixel_sha256"):results[name]={"status":"missing_pixel_fingerprint"};continue
        left_valid,right_valid=a["parcel"]["valid_pixels"],b["parcel"]["valid_pixels"]
        same=a["pixel_sha256"]==b["pixel_sha256"]
        status=("no_valid_pixels" if not left_valid and not right_valid else "exact_pixel_match") if same else "pixel_mismatch"
        results[name]={"status":status,"left_valid":left_valid,"right_valid":right_valid,
                       "left_mean":a["parcel"].get("mean"),"right_mean":b["parcel"].get("mean"),
                       "formula_engine":b.get("formula_engine","existing_native_pipeline")}
    return results

def summarize_pixels(pixels,inside,transform,crs,feature):
    # Match existing native MRV H3 support, while retaining distinct source/version.
    import h3
    import rasterio
    from pyproj import Transformer
    from hexagon_indices import intersections,summarize
    parts,ha=intersections(feature,10)
    iy,ix=np.nonzero(inside)
    x,y=rasterio.transform.xy(transform,iy,ix,offset="center")
    lon,lat=Transformer.from_crs(crs,4326,always_xy=True).transform(x,y)
    cells={k:[0,0,0.] for k in parts}
    for j,k,la,lo in zip(iy,ix,lat,lon):
        cell=h3.latlng_to_cell(float(la),float(lo),10)
        if cell not in cells:raise ProviderError("h3_pixel_outside_master")
        v=pixels[j,k];cells[cell][0]+=1
        if np.isfinite(v):cells[cell][1]+=1;cells[cell][2]+=float(v)
    total,count,summed=map(sum,zip(*cells.values())) if cells else (0,0,0.)
    if total!=int(inside.sum()) or count!=int(np.isfinite(pixels).sum()):raise ProviderError("native_pixel_h3_mismatch")
    if count and not math.isclose(summed,float(np.nansum(pixels,dtype="float64")),abs_tol=1e-6):raise ProviderError("native_sum_mismatch")
    return {"pixel_sha256":pixel_digest(pixels,inside,transform,crs),"parcel":summarize(total,count,summed),"hexagons":{k:summarize(*v) for k,v in cells.items()},"area_ha":ha,"grid":{"crs":str(crs),"transform":list(transform),"shape":list(inside.shape)}}

def measure(s3,objects,assets,meta,feature,names,budget,max_pixels):
    import rasterio
    from rasterio.features import geometry_window,geometry_mask
    from rasterio.warp import transform_geom,Resampling
    from rasterio.vrt import WarpedVRT
    # Only virtual, in-memory access. No download to filesystem.
    def opener(key,mode="rb"):
        key=str(key).lstrip("/")
        if key not in objects or mode not in ("r","rb"):raise FileNotFoundError("Unknown read-only SAFE asset")
        return RangeReader(s3,key,objects[key],budget)
    def open_band(key):
        return rasterio.open(assets[key],opener=opener)
    result={}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_PAM_ENABLED="NO"):
        for res in sorted({INDICES[n]["resolution_m"] for n in names}):
            group=[n for n in names if INDICES[n]["resolution_m"]==res]
            ref_band="B04" if res==10 else "B05"
            needed=sorted({b for n in group for b in INDICES[n]["bands"]}|{"SCL",ref_band})
            with ExitStack() as stack:
                sources={k:stack.enter_context(open_band(k)) for k in needed}
                ref=sources[ref_band]
                if ref.crs is None or any(v.crs!=ref.crs for v in sources.values()):raise ProviderError("safe_crs_mismatch")
                if abs(ref.transform.a-res)>1e-6 or abs(ref.transform.e+res)>1e-6 or ref.transform.b!=0 or ref.transform.d!=0:raise ProviderError("safe_native_resolution_mismatch")
                geom=transform_geom("EPSG:4326",ref.crs,feature["geometry"])
                win=geometry_window(ref,[geom],boundless=True);w,h=int(win.width),int(win.height)
                if min(w,h)<1 or w*h>max_pixels:raise ProviderError("explicit_pixel_budget_exhausted")
                tr=ref.window_transform(win)
                inside=geometry_mask([geom],out_shape=(h,w),transform=tr,invert=True)
                raw={}
                for key,src in sources.items():
                    # SAFE DN=0 is invalid; SCL 0 also invalid. Nearest matches native MRV.
                    with WarpedVRT(src,crs=ref.crs,transform=tr,width=w,height=h,dtype="float32",src_nodata=0,nodata=float("nan"),resampling=Resampling.nearest) as vrt:
                        a=vrt.read(1,masked=True).astype("float64").filled(np.nan)
                    if key=="SCL":raw[key]=a;continue
                    b=meta["bands"][key]
                    hs,ho=float(src.scales[0]),float(src.offsets[0])
                    if (hs!=1 or ho!=0) and (not math.isclose(hs,b["scale"],abs_tol=1e-10) or not math.isclose(ho,b["offset"],abs_tol=1e-8)):
                        raise ProviderError("safe_header_radiometry_conflict")
                    for value in meta["special_values"].values():a[a==value]=np.nan
                    raw[key]=a*b["scale"]+b["offset"]
                for name in group:
                    values=vector_index(name,raw,raw["SCL"],inside)
                    result[name]=summarize_pixels(values,inside,tr,ref.crs,feature)
                    result[name]["resolution_m"]=res
    return result

def compare_element84(scope,feature,max_pixels=100000):
    """Select only an explicit identical product URI, not merely the same day/tile.
    For expanded indices an independent COG read uses native formulas for the core
    and the scalar registry for the remaining indices. Expanded results remain candidates.
    """
    from sentinel_ndvi import discover,COLLECTION
    from parcel_indices import analyse_scene
    import datetime as dt
    day=dt.datetime.strptime(SAFE_NAME.fullmatch(scope["product_name"]).group(1),"%Y%m%dT%H%M%S").date().isoformat()
    scenes=discover(feature["geometry"],day,day,limit=100)
    def exact(item):
        props=item.get("properties",{})
        values=[props.get(k) for k in ("s2:product_uri","s2:product_id","sentinel:product_id","sentinel:product_uri")]
        return item.get("collection")==COLLECTION and scope["product_name"] in values
    selected=[it for it in scenes if exact(it)]
    if len(selected)!=1:raise ProviderError("exact_element84_product_not_verified")
    item=selected[0];captured={}
    if any(n not in CORE for n in scope["numerical_candidates"]):
        from copernicus_element84_compare import measure_cogs
        captured,errors=measure_cogs(item,feature,list(scope["numerical_candidates"]),max_pixels,pixel_digest)
        right={"product_name":scope["product_name"],"geometry_sha":scope["geometry_sha"],"master_sha":scope["master_sha"],"numerical_candidates":captured}
        results=compare_native_reports(scope,right)
        for n,error in errors.items():
            if n in results:results[n]["comparator_error"]=error
        return {"element84_scene_id":item["id"],"results":results,"candidate_only":True,
                "comparison_scope":"same_product_same_grid_scl_and_formula_only",
                "note":"No proof of optional cloud-model or monthly aggregation equivalence. No-valid-pixel matches do not count as verified."}
    def capture(f,name,r,pixels,inside,tr,crs,it):
        if name not in scope["numerical_candidates"]:return
        captured[name]={"grid":{"crs":str(crs),"transform":list(tr),"shape":list(inside.shape)},
                        "pixel_sha256":pixel_digest(pixels,inside,tr,crs),"parcel":{"valid_pixels":r["valid_pixels"],"quality":r["quality"],"mean":r.get("mean")},
                        "radiometry_status":r["radiometry_status"]}
    _,errors=analyse_scene(item,[feature],on_pixels=capture,vegetation=False)
    if errors:raise ProviderError("element84_native_comparison_read_failed")
    right={"product_name":scope["product_name"],"geometry_sha":scope["geometry_sha"],"master_sha":scope["master_sha"],"numerical_candidates":captured}
    return {"element84_scene_id":item["id"],"results":compare_native_reports(scope,right),
            "candidate_only":True,"note":"Exact pixel fingerprints only. Matching one product/parcel does not establish universal equivalence."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--territory",required=True);p.add_argument("--parcel",required=True);p.add_argument("--product-id",required=True,type=uuid.UUID)
    p.add_argument("--indicator",action="append",default=[]);p.add_argument("--max-s3-requests",type=int,required=True)
    p.add_argument("--max-s3-bytes",type=int,required=True);p.add_argument("--max-pixels",type=int,required=True)
    p.add_argument("--report",default="validation/s3_native_report.json");p.add_argument("--live",action="store_true");p.add_argument("--compare-element84",action="store_true")
    a=p.parse_args()
    from master_aoi import parcel_collection
    fc=parcel_collection(a.territory);fs=[f for f in fc["features"] if str(f["id"])==a.parcel]
    if len(fs)!=1 or min(a.max_s3_requests,a.max_s3_bytes,a.max_pixels)<1:p.error("Unknown parcel or invalid explicit budget")
    names=list(INDICES) if "all" in a.indicator else list(dict.fromkeys(resolve(n) for n in (a.indicator or CORE)))
    scope={"territory":a.territory,"parcel":a.parcel,"master_sha":fc["metadata"]["geometry_sha256"],"geometry_sha":digest(fs[0]["geometry"]),"product_id":str(a.product_id),"indicators":names,"provider":"cdse-s3-safe","canonical_native_writes":0,"native_equivalence":"not_established","live":a.live}
    budget=Budget(a.max_s3_requests,a.max_s3_bytes)
    if not a.live:
        print(json.dumps({**scope,**budget.report()}));return
    try:
        s3=s3_client()
        catalog=Client(1);product=catalog.call(ODATA+"("+str(a.product_id)+")",provider="odata")
        if str(product.get("Id","")).lower()!=str(a.product_id):raise ProviderError("odata_product_id_mismatch")
        prefix=safe_prefix(product);objects=inventory(s3,prefix,budget)
        bands={b for n in names for b in INDICES[n]["bands"]}|({"B04"} if any(INDICES[n]["resolution_m"]==10 for n in names) else set())|({"B05"} if any(INDICES[n]["resolution_m"]==20 for n in names) else set())
        xml_key,assets=locate_assets(prefix,objects,bands)
        with RangeReader(s3,xml_key,objects[xml_key],budget) as body:meta=parse_metadata(body.read(),product["Name"],bands)
        scope.update({"product_name":product["Name"],"product_time":product.get("ContentDate"),"radiometry":meta,"assets":{k:{"key":v,**objects[v]} for k,v in assets.items()},
                      "numerical_candidates":measure(s3,objects,assets,meta,fs[0],names,budget,a.max_pixels),"catalog_http_requests":catalog.requests})
        if a.compare_element84:
            try:scope["element84_comparison"]=compare_element84(scope,fs[0],a.max_pixels)
            except Exception as ex:scope["element84_comparison"]={"failure":ex.code if isinstance(ex,ProviderError) else type(ex).__name__}
    except Exception as ex:scope["failure"]=ex.code if isinstance(ex,ProviderError) else type(ex).__name__
    report={**scope,**budget.report()}
    path=Path(a.report);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k not in ("numerical_candidates","assets","radiometry")}))
    if "failure" in report:sys.exit(2)
if __name__=="__main__":main()
