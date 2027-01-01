"""One row per observed 10 m pixel and acquisition, no temporal/spatial averaging.
Native 20 m indicators are linked by the containing 20 m pixel, not interpolated.
Scene overlap is retained with scene ID. Missing values stay null.
"""
import argparse,calendar,csv,gzip,json
from pathlib import Path
import numpy as np
import rasterio
from shapely.geometry import shape,mapping
from shapely.ops import unary_union
from pyproj import Transformer

N10=("NDVI","EVI","SAVI");N20=("NDRE","NDMI","NBR")
HEADER=["date","datetime","parcel_id","h3_id","scene","crs","x10","y10","x20","y20",*N10,*N20,"radiometry_10m","radiometry_20m"]
def rows_for_scene(item,features):
    import h3
    from parcel_indices import analyse_scene
    from sentinel_indices import SPECS
    bands={}
    def capture(f,name,r,pixels,inside,tr,crs,it):
        bands.setdefault(str(f["id"]),{})[name]=(pixels,inside,tr,crs,r["radiometry_status"])
    _,err=analyse_scene(item,features,on_pixels=capture)
    if err:raise RuntimeError(json.dumps(err))
    for pid,obs in bands.items():
        if "NDVI" not in obs:continue
        _,inside,tr,crs,flag=obs["NDVI"]
        iy,ix=np.nonzero(inside)
        x,y=rasterio.transform.xy(tr,iy,ix,offset="center")
        x=np.asarray(x);y=np.asarray(y)
        lon,lat=Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform(x,y)
        ids=[h3.latlng_to_cell(float(a),float(b),10) for a,b in zip(lat,lon)]
        xx20=np.floor(x/20)*20+10;yy20=np.floor(y/20)*20+10
        vals={}
        for name in N10:
            if name in obs:
                p,m,t,c,f=obs[name]
                if t!=tr or c!=crs or p.shape!=inside.shape:raise RuntimeError("10m mismatch")
                vals[name]=p[iy,ix].astype(float) if f!="review_required" else np.full(len(x),np.nan)
        for name in N20:
            if name not in obs:continue
            p,m,t,c,f=obs[name]
            if c!=crs:raise RuntimeError("CRS mismatch")
            inv=~t;j=np.floor(inv.a*x+inv.b*y+inv.c).astype(int);i=np.floor(inv.d*x+inv.e*y+inv.f).astype(int)
            v=np.full(len(x),np.nan);ok=(i>=0)&(j>=0)&(i<p.shape[0])&(j<p.shape[1])
            if f!="review_required":v[ok]=p[i[ok],j[ok]]
            vals[name]=v
        for n in SPECS:vals.setdefault(n,np.full(len(x),np.nan))
        present=np.any(np.column_stack([np.isfinite(vals[n]) for n in SPECS]),axis=1)
        ts=item["properties"]["datetime"]
        flag20=";".join(sorted({obs[n][4] for n in N20 if n in obs}))
        for k in np.flatnonzero(present):
            yield [ts[:10],ts,pid,ids[k],item["id"],crs.to_string(),float(x[k]),float(y[k]),float(xx20[k]),float(yy20[k]),*[float(vals[n][k]) if np.isfinite(vals[n][k]) else "" for n in (*N10,*N20)],flag,flag20]
def main():
    from parcel_indices import clusters
    from monthly_h3 import discover_all
    from sentinel_indices import SPECS
    p=argparse.ArgumentParser();p.add_argument("--parcels",required=True);p.add_argument("--month",required=True);p.add_argument("--day");p.add_argument("--out",required=True);a=p.parse_args()
    fs=json.loads(Path(a.parcels).read_text())["features"];year,month=map(int,a.month.split("-"));start=a.day or a.month+"-01";end=a.day or a.month+"-"+str(calendar.monthrange(year,month)[1]);out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    n=0;errors=[];counts={k:0 for k in SPECS};example=None;dates=set()
    with gzip.open(out,"wt",newline="") as f:
        w=csv.writer(f);w.writerow(HEADER)
        for key,group in clusters(fs):
            try:
                aoi=mapping(unary_union([shape(g["geometry"]) for g in group]))
                items=discover_all(aoi,start,end)
                for item in items:
                    try:
                        for row in rows_for_scene(item,group):
                            w.writerow(row);n+=1;dates.add(row[0])
                            for k,v in zip((*N10,*N20),row[10:16]):counts[k]+=v!=""
                            if example is None and all(v!="" for v in row[10:16]):example=dict(zip(HEADER,row))
                    except Exception as e:errors.append({"scene":item["id"],"error":str(e)})
            except Exception as e:errors.append({"cluster":key,"error":str(e)})
    report={"month":a.month,"rows":n,"dates":sorted(dates),"indicator_values":counts,"example":example,"errors":errors}
    print(json.dumps(report,allow_nan=False),flush=True)
    out.with_suffix(".json").write_text(json.dumps(report,allow_nan=False))
    if errors:raise SystemExit(1)

# Historical native acquisition mode: existing motor, approved SQL allowlist.
# No persistent catalogue, complete raster, external provider or calibration download.
import base64, hashlib, io, os, re, sqlite3, sys
from datetime import datetime, timezone
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
from contextlib import contextmanager
from migrate_satellite_storage_v2 import migrate_copy

BANDS=("B01","B02","B03","B04","B05","B06","B07","B08","B8A","B09","B10","B11","B12")
CLASSI=("OPAQUE","CIRRUS","SNOW_ICE")
CDSE="https://eodata.dataspace.copernicus.eu"
CATALOG="https://catalogue.dataspace.copernicus.eu/odata/v1/Products"

def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)

def digest(v):
    return hashlib.sha256(v if isinstance(v,bytes) else canonical(v).encode()).hexdigest()

def utcnow():
    return datetime.now(timezone.utc).isoformat()

def historical_geometries():
    raw=(Path(__file__).parent/"DeltaX-Master-Geometries.json").read_bytes()
    records=json.loads(raw)["cooperatives"]
    if set(records)!={f"SV-{i:02d}" for i in range(1,26)}:
        raise ValueError("Unexpected geometry master scope")
    geoms={}
    for ident,rec in records.items():
        data=gzip.decompress(base64.b64decode(rec["geometry_gzip"]))
        if digest(data)!=rec["sha256"]:raise ValueError("Geometry hash mismatch")
        fs=json.loads(data)["features"]
        if len(fs)!=rec["parcel_count"]:raise ValueError("Parcel count mismatch")
        g=unary_union([shape(x["geometry"]) for x in fs])
        if g.is_empty or not g.is_valid:raise ValueError("Invalid geometry")
        geoms[ident]=g
    return digest(raw),geoms

def sync_step13_allowlist(db):
    """Refresh only the authorized view on a working SQL copy, never observation rows."""
    schema=(Path(__file__).resolve().parent/"sql"/"step13_satellite_storage_v2.sql").read_text(encoding="utf-8")
    marker="CREATE VIEW sentinel2_authorized_variables AS"
    definition=marker+" "+schema.split(marker,1)[1].strip()
    if not definition.endswith(";"):
        raise RuntimeError("Invalid authorized view definition")
    expected={"spectral":13,"derived":5,"classification":3,"tile_metadata":19,"ecmwf":6,"cams":11}
    with db:
        db.execute("SAVEPOINT step13_allowlist")
        try:
            db.execute("DROP VIEW IF EXISTS sentinel2_authorized_variables")
            db.execute(definition)
            actual=dict(db.execute("SELECT variable_group,sum(max_components) FROM sentinel2_authorized_variables GROUP BY variable_group"))
            if actual!=expected or db.execute("SELECT count(*),sum(max_components) FROM sentinel2_authorized_variables").fetchone()!=(57,57):
                raise RuntimeError("Unexpected Sentinel-2 authorization: "+repr(actual))
            db.execute("RELEASE SAVEPOINT step13_allowlist")
        except Exception:
            db.execute("ROLLBACK TO SAVEPOINT step13_allowlist")
            db.execute("RELEASE SAVEPOINT step13_allowlist")
            raise
    return actual

def approved_variables(db,level):
    if level not in ("L1C","L2A"):raise ValueError(level)
    rows=db.execute("SELECT code,variable_group,nominal_resolution_m,max_components FROM sentinel2_authorized_variables WHERE variable_group NOT IN ('instrument_quality','angle_grid','angle_mean') AND "+level.lower()+"=1").fetchall()
    return {r[0]:r[1:] for r in rows}

def native_asset_plan(keys,level,approved):
    """Select native resolution only; do not schedule detector or calibration assets."""
    for key in sorted(keys):
        name=Path(key).name
        if name.endswith(".jp2"):
            m=re.search(r"_(B0[1-9]|B1[012]|B8A|AOT|WVP|SCL)(?:_(10|20|60)m)?\.jp2$",name)
            if m and m.group(1) in approved and "/IMG_DATA/" in key:
                code=m.group(1); res=approved[code][1]
                if (level=="L1C" and m.group(2) is None) or (level=="L2A" and m.group(2)==str(res)):
                    yield key,[(code,"",1)]
            if name=="MSK_CLASSI_B00.jp2" and all(x in approved for x in CLASSI):
                yield key,[(x,"",i) for i,x in enumerate(CLASSI,1)]
            m=re.fullmatch(r"MSK_(CLDPRB|SNWPRB)_20m\.jp2",name)
            if m and m.group(1) in approved:yield key,[(m.group(1),"",1)]
        elif name=="MTD_TL.xml":
            yield key,"xml"
        elif re.match(r"AUX_(ECMWFT|CAMS(?:FO|AN|RE))",name):
            yield key,"grib"
        elif name.endswith(".gml") and re.search(r"MSK_(CLOUDS)",name):
            yield key,"historical_gml"

class NativeRangeReader:
    """Range-only reader for imagery: reject a full-asset transfer, including cumulative reads."""
    def __init__(self,client,bucket,key):
        self.client,self.bucket,self.key=client,bucket,key
        head=client.head_object(Bucket=bucket,Key=key)
        self.size=int(head["ContentLength"]);self.etag=head["ETag"]
        self.transferred=0
        self.cache={}
        self.cached_bytes=0
    def __call__(self,path,mode="rb"):
        asset=self
        if str(path)!=asset.key or mode not in ("r","rb"):raise FileNotFoundError(str(path))
        class Handle(io.RawIOBase):
            def __init__(self):super().__init__();self.pos=0
            def readable(self):return True
            def seekable(self):return True
            def tell(self):return self.pos
            def seek(self,offset,whence=0):
                pos=offset if whence==0 else self.pos+offset if whence==1 else asset.size+offset
                if pos<0:raise ValueError("negative position")
                self.pos=pos;return pos
            def read(self,n=-1):
                n=asset.size-self.pos if n<0 else min(n,asset.size-self.pos)
                if n<=0:return b""
                if (self.pos,n) in asset.cache:
                    data=asset.cache[(self.pos,n)];self.pos+=n;return data
                if asset.transferred+n>=asset.size:raise RuntimeError("Full asset transfer blocked")
                end=self.pos+n-1
                r=asset.client.get_object(Bucket=asset.bucket,Key=asset.key,Range=f"bytes={self.pos}-{end}",IfMatch=asset.etag)
                body=r["Body"]
                try:
                    if r["ResponseMetadata"]["HTTPStatusCode"]!=206 or r.get("ContentRange")!=f"bytes {self.pos}-{end}/{asset.size}":
                        raise RuntimeError("Nonpartial response blocked")
                    data=body.read(n+1)
                finally:body.close()
                if len(data)!=n:raise RuntimeError("Incomplete range")
                if asset.cached_bytes+n<=32*1024*1024:
                    asset.cache[(self.pos,n)]=data;asset.cached_bytes+=n
                asset.transferred+=n;self.pos+=n
                return data
            def readinto(self,b):
                data=self.read(len(b));b[:len(data)]=data;return len(data)
        return Handle()

@contextmanager
def open_native_asset(client,bucket,key,plan):
    reader=NativeRangeReader(client,bucket,key)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_PAM_ENABLED="NO",GRIB_NORMALIZE_UNITS="NO"):
        if plan=="grib":
            # Auxiliary GRIB is not a satellite image. Bounded memory, never persisted.
            if reader.size>32*1024*1024:raise ValueError("Auxiliary GRIB exceeds bounded in-memory size")
            obj=client.get_object(Bucket=bucket,Key=key,IfMatch=reader.etag)
            with obj["Body"] as body:data=body.read(reader.size+1)
            if len(data)!=reader.size or not data.startswith(b"GRIB"):raise ValueError("Invalid auxiliary GRIB")
            reader.transferred=len(data)
            with rasterio.io.MemoryFile(data) as mem,mem.open(driver="GRIB") as ds:
                yield reader,ds
        else:
            with rasterio.open(key,opener=reader,driver="JP2OpenJPEG") as ds:
                yield reader,ds

def native_selection(ds,band,geoms):
    if not ds.crs or ds.count<band:raise ValueError("Unknown raster support or component: "+str(ds.crs)+" bands="+str(ds.count))
    selections={}
    for ident,g in geoms.items():
        gg=transform_geom("EPSG:4326",ds.crs,mapping(g))
        try:w=geometry_window(ds,[gg])
        except rasterio.errors.WindowError:continue
        mask=geometry_mask([gg],out_shape=(int(w.height),int(w.width)),transform=ds.window_transform(w),invert=True,all_touched=True)
        rr,cc=np.nonzero(mask)
        if rr.size:
            selections[ident]=(rr.astype("int64")+int(w.row_off))*ds.width+cc.astype("int64")+int(w.col_off)
    if not selections:return None
    # Read each source pixel once from a fixed native block, independently
    # of territory windows. Shared pixels retain all territory memberships.
    from rasterio.windows import Window
    index=np.unique(np.concatenate(list(selections.values())))
    values=np.empty(index.size,dtype=ds.dtypes[band-1])
    rows,cols=np.divmod(index,ds.width)
    block=512
    blocks_per_row=(ds.width+block-1)//block
    keys=(rows//block)*blocks_per_row+cols//block
    order=np.argsort(keys,kind="stable")
    cuts=np.flatnonzero(np.diff(keys[order]))+1
    for pos in np.split(order,cuts):
        br,bc=divmod(int(keys[pos[0]]),blocks_per_row)
        ro,co=br*block,bc*block
        w=Window(co,ro,min(block,ds.width-co),min(block,ds.height-ro))
        tile=ds.read(band,window=w,masked=False)
        values[pos]=tile[rows[pos]-ro,cols[pos]-co]
    return values,{"linear_indices":index.tolist(),"order":"C"}, {i:np.searchsorted(index,v).tolist() for i,v in selections.items()}

def insert_exact(db,table,data):
    keys=list(data)
    db.execute("INSERT INTO "+table+"("+",".join(keys)+") VALUES ("+",".join("?" for _ in keys)+") ON CONFLICT DO NOTHING",tuple(data.values()))

def register_product(db,p,level,now):
    sat=p["Name"][:3]
    if sat not in ("S2A","S2B","S2C"):raise ValueError("Outside authorized platforms")
    match=re.search(r"_N(\d+)_",p["Name"])
    if not match:raise ValueError("Unverified historical processing baseline")
    baseline=match.group(1);version=digest(["CDSE",level,baseline]);aid=digest(["CDSE",p["Id"]])
    insert_exact(db,"sensors",dict(id=sat+"-MSI",platform_id=sat,official_code="MSI",official_name="Multispectral Instrument",technology="optical"))
    insert_exact(db,"product_versions",dict(id=version,source_id="CDSE",official_code="MSI"+level,version=baseline,processing_level=level,format="SAFE"))
    insert_exact(db,"product_sensors",dict(product_version_id=version,sensor_id=sat+"-MSI",sensor_role="primary"))
    insert_exact(db,"acquisitions",dict(id=aid,product_version_id=version,provider_product_id=p["Id"],observed_start=p["ContentDate"]["Start"],observed_end=p["ContentDate"]["End"],retrieved_at=now,processing_baseline=baseline,footprint_geojson=canonical(p["GeoFootprint"]),original_uri="s3://"+p["S3Path"].lstrip("/")))
    insert_exact(db,"acquisition_sensors",dict(acquisition_id=aid,sensor_id=sat+"-MSI",role="primary"))
    return aid,version

def store_native(db,p,aid,version,key,code,component,group,values,selection,territories,info,runid,master_hash,now):
    """Save native arrays, or original UTF-8 metadata tokens; exact bytes and selection."""
    if not territories:return 0
    arr=np.ascontiguousarray(values);payload=arr.tobytes()
    if not arr.size:return 0
    source_uri=info["uri"];assetid=digest([aid,source_uri]);varid=digest([version,code,component,group,info.get("dtype_semantics","numeric")])
    support=digest([aid,assetid,info.get("grid"),group])
    insert_exact(db,"acquisition_assets",dict(id=assetid,acquisition_id=aid,original_filename=Path(key).name,original_uri=source_uri,format=info["format"],asset_role=group,byte_count=info.get("size"),attributes_json=canonical({"etag":info.get("etag")})))
    insert_exact(db,"product_variables",dict(id=varid,product_version_id=version,native_code=code,native_path=code+":"+component,official_name=code,variable_role=group,native_dtype=arr.dtype.str,dimensions_json=canonical(info.get("dimensions",["row","column"])),unit=info.get("unit"),nominal_resolution=info.get("nominal_resolution")))
    insert_exact(db,"spatial_supports",dict(id=support,acquisition_id=aid,support_type=info["support"],native_grid_id=assetid,crs=info.get("crs"),transform_json=canonical(info.get("transform")),dimensions_json=canonical(info.get("grid",[])),resolution_x=info.get("res_x"),resolution_y=info.get("res_y"),coordinate_reference_json=canonical(info.get("reference",{}))))
    sel=canonical({"component":component,**selection});oid=digest([aid,assetid,varid,support,sel])
    existing=db.execute("SELECT payload_sha256,native_dtype FROM satellite_observations WHERE id=?",(oid,)).fetchone()
    if existing and existing!=(digest(payload),arr.dtype.str):
        prior=db.execute("SELECT payload_blob,native_dtype,shape_json FROM satellite_observations WHERE id=?",(oid,)).fetchone()
        detail={"observation":oid,"previous_sha256":existing[0],"candidate_sha256":digest(payload),"previous_dtype":prior[1],"candidate_dtype":arr.dtype.str}
        if prior[1]==arr.dtype.str and len(prior[0])==len(payload) and arr.dtype.kind in "iuf":
            before=np.frombuffer(prior[0],dtype=arr.dtype)
            after=arr.ravel()
            same=(before==after)
            if arr.dtype.kind=="f":same|=np.isnan(before)&np.isnan(after)
            detail["different_values"]=int(np.count_nonzero(~same))
            detail["total_values"]=int(after.size)
        raise RuntimeError("Immutable payload conflict "+canonical(detail))
    insert_exact(db,"satellite_observations",dict(id=oid,source_id="CDSE",indicator=code,observed_at=p["ContentDate"]["Start"],retrieved_at=now,unit=info.get("unit") or "original",spatial_support=info["support"],quality="provider numeric response; original grid not independently verified" if info.get("dtype_semantics")=="process_numeric_float32" else "original source; no exclusions",provenance_json=canonical({"product_id":p["Id"],"source_component":component,"master_hash":master_hash}),variable_id=varid,acquisition_id=aid,asset_id=assetid,support_id=support,storage_kind="block",native_dtype=arr.dtype.str,shape_json=canonical(list(arr.shape)),source_selection_json=sel,payload_blob=payload,payload_sha256=digest(payload),element_count=int(arr.size),byte_count=len(payload),encoding_json=canonical(info),ingestion_run_id=runid))
    for ident,pos in territories.items():
        insert_exact(db,"satellite_observation_territories",dict(observation_id=oid,territory_id=ident,geometry_hash=master_hash,selection_json=canonical(pos),intersection_method="all_touched" if info["support"]=="pixel" else "source_tile_context"))
    return int(arr.size) if not existing else 0

def xml_fields(data,approved):
    root=ET.fromstring(data)
    for e in root.iter():e.tag=e.tag.rsplit("}",1)[-1]
    # Angular grids and means excluded by user.
    for e in root.iter():
        if e.tag in approved and approved[e.tag][0]=="tile_metadata" and e.text is not None:
            # UTF-8 lexical value also preserves nonnumeric method/source strings.
            yield e.tag,"",np.array([e.text.strip().encode()],dtype="S"+str(max(1,len(e.text.strip().encode())))),{"dtype_semantics":"utf8","unit":e.get("unit")}

def native_products(geoms,start,end):
    import requests
    from shapely.geometry import box
    wkt=box(*unary_union(list(geoms.values())).bounds).wkt
    filt=("Collection/Name eq 'SENTINEL-2' and ContentDate/Start ge "+start+"T00:00:00Z and ContentDate/Start lt "+end+"T00:00:00Z and OData.CSC.Intersects(area=geography'SRID=4326;"+wkt+"')")
    url=CATALOG;params={"$filter":filt,"$select":"Id,Name,S3Path,ContentDate,GeoFootprint","$orderby":"ContentDate/Start desc","$top":100};seen=set()
    with requests.Session() as session:
        while url:
            if urlparse(url).hostname!="catalogue.dataspace.copernicus.eu" or url in seen:raise ValueError("Untrusted or repeated page")
            seen.add(url);r=session.get(url,params=params,timeout=90);r.raise_for_status();page=r.json()
            for p in page["value"]:
                if not re.match(r"S2[ABC]_MSIL(?:1C|2A)_",p["Name"]):continue
                if not p.get("GeoFootprint"):raise ValueError("Missing source footprint")
                footprint=shape(p["GeoFootprint"])
                if any(g.intersects(footprint) for g in geoms.values()):yield p
            url=page.get("@odata.nextLink");params=None

def run_historical(args):
    ap=argparse.ArgumentParser(description="Existing motor: approved native Sentinel-2 historical SQL ingestion")
    ap.add_argument("--source-db",type=Path,required=True);ap.add_argument("--db",type=Path,required=True)
    ap.add_argument("--start",required=True);ap.add_argument("--end",required=True)
    a=ap.parse_args(args)
    for d in (a.start,a.end):datetime.strptime(d,"%Y-%m-%d")
    if not "2025-12-01"<=a.start<a.end<="2026-12-14":raise ValueError("Outside authorized period")
    if a.source_db.resolve()==a.db.resolve():raise ValueError("Do not migrate live source in place")
    # Use only configured Copernicus credentials; no other provider or access requested.
    access=os.getenv("CDSE_S3_ACCESS_KEY");secret=os.getenv("CDSE_S3_SECRET_KEY")
    if not access or not secret:raise SystemExit("BLOCKED: existing Copernicus S3 access not configured; zero measurements retrieved")
    import boto3
    client=boto3.client("s3",endpoint_url=CDSE,aws_access_key_id=access,aws_secret_access_key=secret,region_name="default")
    master_hash,geoms=historical_geometries()
    if not a.db.exists():migrate_copy(a.source_db,a.db)
    now=utcnow();runid=digest([master_hash,a.start,a.end,now]);counts={};errors=[]
    with sqlite3.connect(a.db) as db:
        db.execute("PRAGMA foreign_keys=ON")
        sync_step13_allowlist(db)
        insert_exact(db,"sources",dict(id="CDSE",name="Copernicus Data Space",institution="ESA/European Commission",url=CDSE,update_policy="native acquisitions",version="S3 ranges",updated_at=now))
        for ident,g in geoms.items():
            insert_exact(db,"territories",dict(id=ident,country="SV",name=ident,geometry_geojson=canonical(mapping(g)),updated_at=now))
        insert_exact(db,"ingestion_runs",dict(id=runid,started_at=now,software_version="pixel_measurements-historical-v1",configuration_hash=master_hash,status="running"))
        db.commit()
        for p in native_products(geoms,a.start,a.end):
            level="L1C" if "_MSIL1C_" in p["Name"] else "L2A"
            approved=approved_variables(db,level);footprint=shape(p["GeoFootprint"])
            relevant={i:g for i,g in geoms.items() if g.intersects(footprint)}
            bucket,prefix=p["S3Path"].lstrip("/").split("/",1)
            if bucket!="eodata" or not prefix.startswith("Sentinel-2/"):raise ValueError("Unexpected CDSE path")
            keys=[]
            for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket,Prefix=prefix.rstrip("/")+"/"):
                keys.extend(x["Key"] for x in page.get("Contents",[]))
            aid,version=register_product(db,p,level,now)
            seen=set()
            for key,plan in native_asset_plan(keys,level,approved):
                try:
                    info={"uri":"s3://"+bucket+"/"+key}
                    if plan=="historical_gml":
                        raise RuntimeError("Historical vector mask decoder not validated")
                    if plan=="xml":
                        obj=client.get_object(Bucket=bucket,Key=key)
                        with obj["Body"] as body:
                            if obj["ContentLength"]>32*1024*1024:raise ValueError("Unexpected XML size")
                            data=body.read()
                        for code,component,arr,meta in xml_fields(data,approved):
                            if code not in approved:continue
                            seen.add(code)
                            info1={**info,"format":"XML","support":"source_tile_context","grid":list(arr.shape),"reference":meta,"size":len(data),"unit":meta.get("unit"),"dtype_semantics":meta.get("dtype_semantics","numeric")}
                            n=store_native(db,p,aid,version,key,code,component,approved[code][0],arr,{"xml_component":component},{i:{"context":"tile; not parcel statistic"} for i in relevant},info1,runid,master_hash,now)
                            counts[code]=counts.get(code,0)+n
                        continue
                    with open_native_asset(client,bucket,key,plan) as (reader,ds):
                        if plan=="grib":
                            # Match exact original GRIB element/short name only. Do not guess aliases.
                            kind="ecmwf" if Path(key).name.startswith("AUX_ECMWFT") else "cams"
                            plan=[]
                            for b in range(1,ds.count+1):
                                tags=ds.tags(b)
                                matches=[c for c,r in approved.items() if r[0]==kind and c.upper() in {str(tags.get("GRIB_ELEMENT","")).upper(),str(tags.get("GRIB_SHORT_NAME","")).upper()}]
                                if len(matches)==1:plan.append((matches[0],canonical(tags),b))
                            if not plan:raise RuntimeError("Unverified GRIB variable names: "+canonical([ds.tags(b) for b in range(1,min(ds.count,20)+1)])[:2500])
                        for code,component,band in plan:
                            if code not in approved:raise ValueError("Nonapproved code")
                            selected=native_selection(ds,band,relevant)
                            if selected is None:continue
                            values,selection,positions=selected
                            seen.add(code)
                            info1={**info,"format":ds.driver,"support":"pixel","grid":[ds.height,ds.width],"crs":ds.crs.to_wkt(),"transform":list(ds.transform),"res_x":abs(ds.res[0]),"res_y":abs(ds.res[1]),"nominal_resolution":approved[code][1],"size":reader.size,"etag":reader.etag,"band":band,"tags":ds.tags(band),"nodata":str(ds.nodatavals[band-1]),"partial_bytes":reader.transferred}
                            n=store_native(db,p,aid,version,key,code,component,approved[code][0],values,selection,positions,info1,runid,master_hash,now)
                            counts[code]=counts.get(code,0)+n
                except Exception as exc:
                    errors.append({"product":p["Id"],"asset":Path(key).name,"error_type":type(exc).__name__,"detail":str(exc)[:350]})
                    print("S3_ASSET_ERROR",canonical(errors[-1]),flush=True)
            missing=sorted(set(approved)-seen)
            if missing:errors.append({"product":p["Id"],"unverified_or_unavailable":missing})
            db.commit()
        db.execute("UPDATE ingestion_runs SET finished_at=?,status=?,metrics_json=? WHERE id=?",(utcnow(),"partial" if errors else ("complete" if counts else "no_measurements"),canonical({"counts":counts,"errors":errors}),runid))
        db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()!=("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():raise RuntimeError("SQL integrity failed")
    print(canonical({"run":runid,"new_values":counts,"errors":errors,"full_images_downloaded":0}),flush=True)
    if errors or not counts:raise SystemExit(1)


# Step 13 priority: numeric DN through the existing authorized CDSE OAuth access.
# Process responses are transient numeric arrays, never persisted as imagery.
def priority_token():
    import requests
    client=os.getenv("COPERNICUS_CLIENT_ID");secret=os.getenv("COPERNICUS_CLIENT_SECRET")
    if not client or not secret:raise RuntimeError("Existing Copernicus OAuth credentials unavailable")
    r=requests.post("https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",data={"grant_type":"client_credentials","client_id":client,"client_secret":secret},timeout=60,allow_redirects=False)
    if r.status_code!=200:raise RuntimeError("CDSE OAuth HTTP "+str(r.status_code))
    return r.json()["access_token"]

PRIORITY_API="https://sh.dataspace.copernicus.eu/api/v1/process"
def priority_groups(db,level):
    approved=approved_variables(db,level)
    aliases={"CLDPRB":("CLD","PERCENT"),"SNWPRB":("SNW","PERCENT")}
    groups={}
    for code,(kind,res,n) in approved.items():
        # The published Process API does not expose the original WVP layer.
        if kind not in ("spectral","derived") or code=="WVP":continue
        band,unit=aliases.get(code,(code,"DN"))
        groups.setdefault(res,[]).append((code,band,unit,kind))
    return groups

def priority_window(access,p,level,epsg,res,groups,bounds):
    import requests,tarfile
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    w,s,e,n=bounds;width=round((e-w)/res);height=round((n-s)/res)
    expected=re.sub(r"\.SAFE$","",p["Name"],flags=re.I)
    day=p["ContentDate"]["Start"][:10]
    names=[g[1] for g in groups]+["dataMask"]
    units=[g[2] for g in groups]+["DN"]
    script="//VERSION=3\n"+"""
function setup(){return {input:[{bands:BANDS,units:UNITS}],output:{id:"default",bands:COUNT,sampleType:"FLOAT32"},mosaicking:"TILE"};}
function preProcessScenes(c){c.scenes.tiles=c.scenes.tiles.filter(t=>String(t.dataPath||"").split("/").map(s=>s.replace(/\.SAFE$/i,"")).includes(PRODUCT)&&String(t.date||"").slice(0,10)===DAY);return c;}
function evaluatePixel(samples){if(samples.length!==1)return EMPTY;let s=samples[0];return VALUES;}
function updateOutputMetadata(scenes,inputMetadata,outputMetadata){outputMetadata.userData={tiles:scenes.tiles};}
""".replace("BANDS",canonical(names)).replace("UNITS",canonical(units)).replace("COUNT",str(len(names))).replace("PRODUCT",canonical(expected)).replace("DAY",canonical(day)).replace("EMPTY","["+ ",".join(["NaN"]*len(groups)+["0"])+"]").replace("VALUES","["+ ",".join("s."+k for k in names)+"]")
    request={"input":{"bounds":{"bbox":[w,s,e,n],"properties":{"crs":f"http://www.opengis.net/def/crs/EPSG/0/{epsg}"}},"data":[{"type":"sentinel-2-"+level.lower(),"dataFilter":{"timeRange":{"from":day+"T00:00:00Z","to":day+"T23:59:59Z"}},"processing":{"upsampling":"NEAREST","downsampling":"NEAREST","harmonizeValues":False}}]},"output":{"width":width,"height":height,"responses":[{"identifier":"default","format":{"type":"image/tiff"}},{"identifier":"userdata","format":{"type":"application/json"}}]},"evalscript":script}
    r=requests.post(PRIORITY_API,headers={"Authorization":"Bearer "+access,"Accept":"application/x-tar"},json=request,timeout=180,allow_redirects=False)
    if r.status_code!=200:raise RuntimeError("CDSE Process HTTP "+str(r.status_code))
    response_hash=digest(r.content)
    with tarfile.open(fileobj=io.BytesIO(r.content)) as tar:
        meta=json.load(tar.extractfile("userdata.json"))
        tiles=meta.get("tiles",[])
        if len(tiles)!=1 or expected not in [re.sub(r"\.SAFE$","",part,flags=re.I) for part in str(tiles[0].get("dataPath","")).split("/")] or str(tiles[0].get("date",""))[:10]!=day:
            raise RuntimeError("Source acquisition identity mismatch")
        numeric=tar.extractfile("default.tif").read()
    with MemoryFile(numeric) as mem,mem.open() as ds:
        if ds.crs.to_epsg()!=epsg or ds.width!=width or ds.height!=height or ds.count!=len(names) or not ds.transform.almost_equals(from_origin(w,n,res,res)):
            raise RuntimeError("Unexpected source response grid")
        arr=ds.read()
    if not np.isin(arr[-1],[0,1]).all():raise RuntimeError("Invalid dataMask")
    return arr,response_hash,tiles[0]

def run_priority(args):
    from shapely.ops import transform
    from shapely.geometry import box
    from rasterio.transform import from_origin
    import math
    ap=argparse.ArgumentParser(description="Step 13 priority numeric data")
    ap.add_argument("--source-db",type=Path,required=True);ap.add_argument("--db",type=Path,required=True)
    ap.add_argument("--start",required=True);ap.add_argument("--end",required=True)
    a=ap.parse_args(args)
    for d in (a.start,a.end):datetime.strptime(d,"%Y-%m-%d")
    if not "2025-12-01"<=a.start<a.end<="2026-12-14":raise ValueError("Outside authorized period")
    if a.source_db.resolve()==a.db.resolve():raise ValueError("Protected original")
    access=priority_token();master_hash,geoms=historical_geometries()
    if not a.db.exists():migrate_copy(a.source_db,a.db)
    now=utcnow();runid=digest([master_hash,a.start,a.end,now,"priority"]);counts={};errors=[];attempted=0
    with sqlite3.connect(a.db) as db:
        db.execute("PRAGMA foreign_keys=ON")
        sync_step13_allowlist(db)
        insert_exact(db,"sources",dict(id="CDSE",name="Copernicus Data Space",institution="ESA/European Commission",url=PRIORITY_API,update_policy="native acquisitions",version="OAuth Process API",updated_at=now))
        for ident,g in geoms.items():
            insert_exact(db,"territories",dict(id=ident,country="SV",name=ident,geometry_geojson=canonical(mapping(g)),updated_at=now))
        insert_exact(db,"ingestion_runs",dict(id=runid,started_at=now,software_version="pixel_measurements-priority-v1",configuration_hash=master_hash,status="running"))
        db.commit()
        try:
            for p in native_products(geoms,a.start,a.end):
                attempted+=1
                level="L1C" if "_MSIL1C_" in p["Name"] else "L2A"
                tile=re.search(r"_T(\d{2}[A-Z]{3})_",p["Name"])
                if not tile:
                    errors.append({"product":p["Id"],"reason":"Unknown tile grid"});continue
                tile=tile.group(1);epsg=(32600 if tile[2]>="N" else 32700)+int(tile[:2])
                project=Transformer.from_crs(4326,epsg,always_xy=True).transform
                footprint=shape(p["GeoFootprint"])
                relevant={i:transform(project,g.intersection(footprint)) for i,g in geoms.items() if g.intersects(footprint)}
                relevant={i:g for i,g in relevant.items() if not g.is_empty and g.area>0}
                if not relevant:continue
                # Disjoint fixed native-resolution blocks; shared pixels stored once.
                for res,groups in priority_groups(db,level).items():
                    blocks={};step=512*res
                    for ident,g in relevant.items():
                        w,s,e,n=g.bounds
                        for bx in range(math.floor(w/step),math.ceil(e/step)):
                            for by in range(math.floor(s/step),math.ceil(n/step)):
                                block=box(bx*step,by*step,(bx+1)*step,(by+1)*step)
                                cut=g.intersection(block)
                                if not cut.is_empty and cut.area>0:blocks.setdefault((bx,by),{})[ident]=cut
                    for (bx,by),parts in sorted(blocks.items()):
                        try:
                            # Crop the request to actual intersecting cells, aligned to the grid.
                            w,s,e,n=unary_union(list(parts.values())).bounds
                            w=max(bx*step,math.floor(w/res)*res);s=max(by*step,math.floor(s/res)*res)
                            e=min((bx+1)*step,math.ceil(e/res)*res);n=min((by+1)*step,math.ceil(n/res)*res)
                            if e<=w or n<=s:continue
                            bounds=(w,s,e,n);width=round((e-w)/res);height=round((n-s)/res)
                            tr=from_origin(w,n,res,res)
                            selected={i:np.flatnonzero(geometry_mask([mapping(g)],out_shape=(height,width),transform=tr,invert=True,all_touched=True)) for i,g in parts.items()}
                            selected={i:v for i,v in selected.items() if v.size}
                            if not selected:continue
                            union=np.unique(np.concatenate(list(selected.values())))
                            positions={i:np.searchsorted(union,v).tolist() for i,v in selected.items()}
                            arr,response_hash,tile_meta=priority_window(access,p,level,epsg,res,groups,bounds)
                            # Keep every returned selected value, including zero and source-reported no-data.
                            mask=arr[-1].ravel()[union].astype("uint8")
                            if not np.any(mask==1):raise RuntimeError("No source data confirmed in requested block")
                            # Register only after a real numeric response.
                            aid,version=register_product(db,p,level,now)
                            for b,(code,api_name,unit,group) in enumerate(groups):
                                values=arr[b].ravel()[union]
                                if not np.isfinite(values[mask==1]).all():raise RuntimeError("Nonfinite value where source reports data")
                                info={"uri":PRIORITY_API+"#"+p["Id"]+"/"+code+"/"+str(res)+"/"+str(bx)+"/"+str(by),"format":"numeric Process API response","support":"pixel","grid":[height,width],"crs":f"EPSG:{epsg}","transform":list(tr),"res_x":res,"res_y":res,"nominal_resolution":res,"unit":unit,"dtype_semantics":"process_numeric_float32","response_sha256":response_hash,"source_tile":tile_meta,"harmonizeValues":False,"resampling":"NEAREST at nominal resolution","source_grid_verification":"nominal UTM grid; original SAFE grid not independently checked","dataMask_packed_hex":np.packbits(mask,bitorder="little").tobytes().hex(),"dataMask_length":len(mask),"dataMask_note":"zero denotes provider-reported missing coverage; raw source fill not independently verified"}
                                count=store_native(db,p,aid,version,api_name,code,"",group,values,{"linear_indices":union.tolist(),"order":"C"},positions,info,runid,master_hash,now)
                                counts[code]=counts.get(code,0)+count
                            db.commit()
                            print(canonical({"product":p["Name"],"resolution":res,"territories":len(positions),"stored":sum(counts.values())}),flush=True)
                        except Exception as ex:
                            db.rollback()
                            errors.append({"product":p["Id"],"resolution":res,"block":[bx,by],"error":str(ex) if isinstance(ex,RuntimeError) else type(ex).__name__})
                            if "HTTP 401" in str(ex):
                                access=priority_token()
                            if "HTTP 429" in str(ex) or "HTTP 403" in str(ex):raise
        except Exception as ex:
            errors.append({"fatal":str(ex) if isinstance(ex,RuntimeError) else type(ex).__name__})
        # Verify stored bytes, not catalogue records.
        verified=0;verified_by={}
        for code,payload,sha,n in db.execute("SELECT indicator,payload_blob,payload_sha256,element_count FROM satellite_observations WHERE ingestion_run_id=?",(runid,)):
            if digest(payload)!=sha:raise RuntimeError("Payload checksum mismatch")
            verified+=n;verified_by[code]=verified_by.get(code,0)+n
        report={"attempted_products":attempted,"verified_values":verified,"verified_by_variable":verified_by,"errors":errors,"authorized_count":57,"unavailable_via_current_process_api":sorted({r[0] for r in db.execute("SELECT code FROM sentinel2_authorized_variables")}-{"B01","B02","B03","B04","B05","B06","B07","B08","B8A","B09","B10","B11","B12","AOT","SCL","CLDPRB","SNWPRB"}),"WVP":"not exposed by documented Process API","full_images_saved":0,"catalogues_saved":0}
        db.execute("UPDATE ingestion_runs SET finished_at=?,status=?,metrics_json=? WHERE id=?",(utcnow(),"priority_partial" if errors or not verified else "priority_numeric_complete",canonical(report),runid));db.commit()
        if db.execute("PRAGMA integrity_check").fetchone()!=("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():raise RuntimeError("SQL integrity failure")
        print("STEP13_VERIFIED "+canonical(report),flush=True)
        if not verified or errors:raise SystemExit(1)

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="historical":run_historical(sys.argv[2:])
    elif len(sys.argv)>1 and sys.argv[1]=="priority":run_priority(sys.argv[2:])
    else:main()

