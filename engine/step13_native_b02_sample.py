"""Native B02 sample from Copernicus Data Space. No resampling or aggregation.
A single L2A product is an integrity gate, not the complete historical load.
"""
import argparse, datetime, hashlib, json, os, re, sqlite3, tempfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.warp import transform_geom
from shapely.geometry import mapping, shape
from shapely.ops import unary_union
import requests
from step13_cdse_catalogue import get_geometries, query, canonical, sha
from migrate_satellite_storage_v2 import CORE, migrate_copy

def select_product(geoms):
    bounds=geoms["SV-01"].bounds
    with requests.Session() as session:
        for p in query(session,"SENTINEL-2","2024-06-01","2025-06-01",bounds):
            if re.match(r"S2[ABC]_MSIL2A_",p["Name"]) and p.get("GeoFootprint") and shape(p["GeoFootprint"]).intersects(geoms["SV-01"]):
                return p
    raise RuntimeError("No candidate L2A product for SV-01 in selected sample period")

class PartialAsset:
    """Read-only seekable S3 range reader; prohibit transfer of the whole band."""
    def __init__(self,s3,bucket,key,head):
        self.s3,self.bucket,self.key=s3,bucket,key
        self.size=int(head["ContentLength"])
        self.etag=head.get("ETag")
        self.transferred=0
        self.requests=0
        if self.size<2 or not self.etag:raise RuntimeError("Missing asset size or identity")
    def open(self,path,mode="rb"):
        import io
        asset=self
        if mode not in ("r","rb") or str(path)!=asset.key:
            raise FileNotFoundError(str(path))
        class Handle(io.RawIOBase):
            def __init__(self):super().__init__();self.pos=0
            def readable(self):return True
            def seekable(self):return True
            def tell(self):return self.pos
            def seek(self,offset,whence=0):
                p=offset if whence==0 else self.pos+offset if whence==1 else asset.size+offset
                if p<0:raise ValueError("Negative seek")
                self.pos=p;return p
            def read(self,n=-1):
                n=asset.size-self.pos if n<0 else min(n,asset.size-self.pos)
                if n<=0:return b""
                if asset.transferred+n>=asset.size:
                    raise RuntimeError("Partial-read policy: full-band transfer prohibited")
                end=self.pos+n-1
                response=asset.s3.get_object(Bucket=asset.bucket,Key=asset.key,
                    Range=f"bytes={self.pos}-{end}",IfMatch=asset.etag)
                body=response["Body"]
                try:
                    if response["ResponseMetadata"]["HTTPStatusCode"]!=206 or response.get("ContentRange")!=f"bytes {self.pos}-{end}/{asset.size}":
                        raise RuntimeError("Provider did not honor byte-range read")
                    data=body.read(n+1)
                finally:body.close()
                if len(data)!=n:raise RuntimeError("Truncated range")
                asset.transferred+=n;asset.requests+=1;self.pos+=n
                return data
            def readinto(self,b):
                data=self.read(len(b));b[:len(data)]=data;return len(data)
        return Handle()
    def __call__(self,path,mode="rb"):return self.open(path,mode)

def download_native(p,temp):
    access=os.getenv("CDSE_S3_ACCESS_KEY")
    secret=os.getenv("CDSE_S3_SECRET_KEY")
    if not access or not secret:
        raise RuntimeError("Selective native S3 access requires configured CDSE credentials; full SAFE download disabled")
    import boto3
    s3=boto3.client("s3",endpoint_url="https://eodata.dataspace.copernicus.eu",
                    aws_access_key_id=access,aws_secret_access_key=secret,region_name="default")
    bucket,prefix=p["S3Path"].lstrip("/").split("/",1)
    keys=[]
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket,Prefix=prefix.rstrip("/")+"/"):
        keys.extend(x["Key"] for x in page.get("Contents",[]))
    bands=[k for k in keys if k.endswith("_B02_10m.jp2")]
    if len(bands)!=1:raise RuntimeError("Expected one native B02 asset")
    metadata=[k for k in keys if k.endswith("/MTD_MSIL2A.xml") or k.endswith("/MTD_TL.xml")]
    if not any(k.endswith("/MTD_MSIL2A.xml") for k in metadata) or not any(k.endswith("/MTD_TL.xml") for k in metadata):
        raise RuntimeError("Missing original calibration metadata")
    assets={}
    for k in metadata:
        response=s3.get_object(Bucket=bucket,Key=k)
        with response["Body"] as body:assets[k]=body.read()
    asset=PartialAsset(s3,bucket,bands[0],s3.head_object(Bucket=bucket,Key=bands[0]))
    return asset,bands[0],assets,keys

def execute(out):
    h,geoms=get_geometries()
    p=select_product(geoms)
    (out/"source-product.json").write_text(json.dumps(p,ensure_ascii=False,indent=2))
    report={"master_sha256":h,"product_id":p["Id"],"product_name":p["Name"],
            "measurements_loaded":0,"scope":"single native B02 band integrity sample"}
    try:
        with tempfile.TemporaryDirectory() as d:
            asset,key,xml,keys=download_native(p,Path(d))
            # Save original metadata bytes, not the entire source image.
            md=out/"original-metadata";md.mkdir()
            meta_manifest=[]
            for i,(k,data) in enumerate(xml.items()):
                f=md/(str(i)+"-"+Path(k).name)
                f.write_bytes(data)
                meta_manifest.append({"source_key":k,"file":str(f.relative_to(out)),"sha256":sha(data)})
            (out/"assets.json").write_text(json.dumps({"source_asset_keys":keys,"metadata":meta_manifest},indent=2))
            with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_PAM_ENABLED='NO'):
              with rasterio.open(key,opener=asset,driver='JP2OpenJPEG') as ds:
                if ds.count!=1 or ds.crs is None:raise RuntimeError("Unexpected native raster")
                selected={}; selected_values={}
                for ident,g in geoms.items():
                    gg=transform_geom("EPSG:4326",ds.crs,mapping(g))
                    try:w=geometry_window(ds,[gg])
                    except rasterio.errors.WindowError:continue
                    mask=geometry_mask([gg],out_shape=(int(w.height),int(w.width)),transform=ds.window_transform(w),invert=True,all_touched=True)
                    rr,cc=np.nonzero(mask)
                    if rr.size:
                        selected[ident]=(rr.astype(np.int64)+int(w.row_off))*ds.width+cc.astype(np.int64)+int(w.col_off)
                        window=ds.read(1,window=w,masked=False)
                        selected_values[ident]=window[rr,cc].copy()
                if not selected:raise RuntimeError("No intersecting native pixels")
                index=np.unique(np.concatenate(list(selected.values())))
                # Read native data, including fill, zero and negative values where present.
                values=np.empty(index.size,dtype=np.dtype(ds.dtypes[0]))
                assigned=np.zeros(index.size,dtype=bool)
                for ident,indices in selected.items():
                    pos=np.searchsorted(index,indices)
                    incoming=selected_values[ident]
                    if not np.array_equal(values[pos[assigned[pos]]],incoming[assigned[pos]]):
                        raise RuntimeError('Inconsistent overlapping native pixels')
                    values[pos]=incoming;assigned[pos]=True
                assert assigned.all()
                values=np.ascontiguousarray(values)
                payload=values.tobytes()
                positions={i:np.searchsorted(index,v).tolist() for i,v in selected.items()}
                info={"dtype":values.dtype.str,"shape":[int(values.size)],"native_shape":[ds.height,ds.width],
                      "crs":ds.crs.to_wkt(),"transform":list(ds.transform),"nodata":ds.nodata,
                      "raster_tags":ds.tags(),"band_tags":ds.tags(1),"scale_metadata":ds.scales,"offset_metadata":ds.offsets,
                      "calibration_xml":meta_manifest,"source_asset_etag":asset.etag,"source_asset_size":asset.size,"source_asset_sha256":None,"partial_bytes_transferred":asset.transferred,"range_requests":asset.requests,
                      "selection_rule":"native raster cells intersecting geometry; rasterio all_touched; no cloud filtering"}
                initial=out/"initial.sqlite";target=out/"sample.sqlite"
                with sqlite3.connect(initial) as db:db.executescript(CORE.read_text())
                migrate_copy(initial,target);initial.unlink()
                now=datetime.datetime.now(datetime.timezone.utc).isoformat()
                sat=p["Name"][:3];baseline=re.search(r"_N(\d+)_",p["Name"])
                version=baseline.group(1) if baseline else None
                if not version:raise RuntimeError("Missing processing baseline")
                with sqlite3.connect(target) as db:
                    db.execute("PRAGMA foreign_keys=ON")
                    for ident,g in geoms.items():db.execute("INSERT INTO territories VALUES (?,?,?,?,?,?)",(ident,"SV",ident,None,canonical(mapping(g)),now))
                    db.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?)",("CDSE","Copernicus Data Space","ESA","https://dataspace.copernicus.eu/","native acquisitions","S3 byte ranges",now))
                    db.execute("INSERT INTO sensors(id,platform_id,official_code,official_name,technology) VALUES (?,?,?,?,?)",(sat+"-MSI",sat,"MSI","Multispectral Instrument","optical"))
                    db.execute("INSERT INTO product_versions(id,source_id,official_code,version,processing_level,format) VALUES (?,?,?,?,?,?)",("pv","CDSE","MSIL2A",version,"L2A","SAFE/JP2"))
                    db.execute("INSERT INTO product_sensors VALUES (?,?,?)",("pv",sat+"-MSI","primary"))
                    db.execute("INSERT INTO product_variables(id,product_version_id,native_code,native_path,official_name,variable_role,native_dtype,dimensions_json,unit,nominal_resolution) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ("v","pv","B02","*/R10m/*_B02_10m.jp2","Blue band","measurement",values.dtype.str,"[\"row\",\"column\"]","1",10))
                    db.execute("INSERT INTO acquisitions(id,product_version_id,provider_product_id,observed_start,observed_end,retrieved_at,processing_baseline,footprint_geojson,original_uri,metadata_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ("a","pv",p["Id"],p["ContentDate"]["Start"],p["ContentDate"]["End"],now,version,canonical(p["GeoFootprint"]),"https://catalogue.dataspace.copernicus.eu/odata/v1/Products("+p["Id"]+")",canonical(p)))
                    db.execute("INSERT INTO acquisition_sensors VALUES (?,?,?)",("a",sat+"-MSI","primary"))
                    db.execute("INSERT INTO acquisition_assets(id,acquisition_id,original_filename,original_uri,format,asset_role,byte_count,source_checksum,attributes_json,manifest_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ("f","a",Path(key).name,"s3://"+asset.bucket+"/"+key,"JP2","native band",asset.size,None,canonical(info),canonical({"keys":keys,"metadata":meta_manifest})))
                    db.execute("INSERT INTO spatial_supports(id,acquisition_id,support_type,native_grid_id,crs,transform_json,dimensions_json,resolution_x,resolution_y) VALUES (?,?,?,?,?,?,?,?,?)",
                               ("s","a","pixel",p["Id"]+":B02",info["crs"],canonical(info["transform"]),canonical(info["native_shape"]),abs(ds.res[0]),abs(ds.res[1])))
                    db.execute("INSERT INTO ingestion_runs(id,started_at,finished_at,software_version,configuration_hash,status,metrics_json) VALUES (?,?,?,?,?,?,?)",("run",now,now,"sample-v2-selective",h,"sample",canonical({"pixels":int(values.size)})))
                    cols="id,source_id,indicator,observed_at,retrieved_at,unit,spatial_support,quality,provenance_json,variable_id,acquisition_id,asset_id,support_id,storage_kind,native_dtype,shape_json,source_selection_json,payload_blob,payload_sha256,element_count,byte_count,encoding_json,ingestion_run_id"
                    args=("obs","CDSE","B02",p["ContentDate"]["Start"],now,"1","native pixel","raw; QA not yet ingested",canonical({"product":p["Id"]}),"v","a","f","s","block",values.dtype.str,canonical([int(values.size)]),canonical({"linear_indices":index.tolist(),"order":"C"}),payload,sha(payload),int(values.size),len(payload),canonical(info),"run")
                    db.execute("INSERT INTO satellite_observations("+cols+") VALUES ("+",".join("?" for _ in args)+")",args)
                    for ident,positions_in_block in positions.items():
                        db.execute("INSERT INTO satellite_observation_territories VALUES (?,?,?,?,?)",("obs",ident,h,canonical(positions_in_block),"all_touched"))
                    db.commit()
                    raw,sel,dtype=db.execute("SELECT payload_blob,source_selection_json,native_dtype FROM satellite_observations WHERE id='obs'").fetchone()
                    recovered=np.frombuffer(raw,dtype=np.dtype(dtype))
                    assert raw==payload and json.loads(sel)["linear_indices"]==index.tolist()
                    assert all(np.array_equal(recovered[np.searchsorted(index,indices)],selected_values[ident]) for ident,indices in selected.items())
                    assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
                    assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
                report.update({"measurements_loaded":int(values.size),"territories":len(positions),"bytes_native":len(payload),"payload_sha256":sha(payload),"roundtrip":"exact","status":"sample_passed","source_asset_bytes":asset.size,"partial_bytes_transferred":asset.transferred,"range_requests":asset.requests,"full_images_downloaded":0})
    except Exception as exc:
        # Exception type and narrowly selected messages only; never echo credential-bearing requests.
        report.update({"status":"blocked_or_failed","error_type":type(exc).__name__,
                       "reason":str(exc) if isinstance(exc,RuntimeError) else "See error type; provider or reader failed."})
        (out/"report.json").write_text(json.dumps(report,indent=2))
        print(json.dumps(report))
        raise SystemExit(1)
    (out/"report.json").write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--output",type=Path,required=True);a=ap.parse_args()
    a.output.mkdir(parents=True,exist_ok=False);execute(a.output)
