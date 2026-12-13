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

def download_odata(p,temp):
    # Official alternative to S3. Use only existing repository secrets.
    token=os.getenv("CDSE_ACCESS_TOKEN")
    if not token:
        login,password=os.getenv("CDSE_USERNAME"),os.getenv("CDSE_PASSWORD")
        if not login or not password:
            raise RuntimeError("No authorized CDSE S3 or OData credentials configured")
        response=requests.post("https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token",
            data={"client_id":"cdse-public","grant_type":"password","username":login,"password":password},timeout=60)
        if response.status_code!=200:raise RuntimeError("CDSE identity HTTP "+str(response.status_code))
        token=response.json()["access_token"]
    url="https://download.dataspace.copernicus.eu/odata/v1/Products("+p["Id"]+")/$value"
    archive=temp/"original.zip"
    with requests.get(url,headers={"Authorization":"Bearer "+token},stream=True,timeout=180) as response:
        if response.status_code!=200:raise RuntimeError("CDSE OData download HTTP "+str(response.status_code))
        with archive.open("wb") as f:
            for chunk in response.iter_content(1024*1024):f.write(chunk)
    import zipfile
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        bands=[k for k in names if k.endswith("_B02_10m.jp2")]
        metadata=[k for k in names if k.endswith("/MTD_MSIL2A.xml") or k.endswith("/MTD_TL.xml")]
        if len(bands)!=1 or not any(k.endswith("/MTD_MSIL2A.xml") for k in metadata) or not any(k.endswith("/MTD_TL.xml") for k in metadata):
            raise RuntimeError("Unexpected native SAFE archive layout")
        local=temp/"B02.jp2"
        with z.open(bands[0]) as src,local.open("wb") as dst:
            import shutil
            shutil.copyfileobj(src,dst)
        # Preserve canonical original S3 path as provenance even when downloaded over OData.
        prefix=p["S3Path"].lstrip("/").split("/",1)[1].rstrip("/")
        def key(name):
            parts=name.split("/")
            if parts[0].endswith(".SAFE"):parts=parts[1:]
            return prefix+"/"+"/".join(parts)
        return local,key(bands[0]),{key(k):z.read(k) for k in metadata},[key(k) for k in names]

def download_native(p,temp):
    # Only existing, authorized repository secrets are used. Never log secret material.
    access=os.getenv("CDSE_S3_ACCESS_KEY")
    secret=os.getenv("CDSE_S3_SECRET_KEY")
    if not access or not secret:
        return download_odata(p,temp)
    import boto3
    s3=boto3.client("s3",endpoint_url="https://eodata.dataspace.copernicus.eu",
                    aws_access_key_id=access,aws_secret_access_key=secret,region_name="default")
    bucket,prefix=p["S3Path"].lstrip("/").split("/",1)
    keys=[]
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket,Prefix=prefix.rstrip("/")+"/"):
        keys.extend(x["Key"] for x in page.get("Contents",[]))
    bands=[k for k in keys if k.endswith("_B02_10m.jp2")]
    if len(bands)!=1:raise RuntimeError("Expected one native B02 asset; found "+str(len(bands)))
    metadata=[k for k in keys if k.endswith("/MTD_MSIL2A.xml") or k.endswith("/MTD_TL.xml")]
    if not any(k.endswith("/MTD_MSIL2A.xml") for k in metadata):raise RuntimeError("Missing product XML")
    if not any(k.endswith("/MTD_TL.xml") for k in metadata):raise RuntimeError("Missing tile XML")
    local=temp/"B02.jp2"
    s3.download_file(bucket,bands[0],str(local))
    assets={}
    for i,k in enumerate(metadata):
        dest=temp/(str(i)+"-"+Path(k).name)
        s3.download_file(bucket,k,str(dest))
        assets[k]=dest.read_bytes()
    return local, bands[0], assets, keys

def execute(out):
    h,geoms=get_geometries()
    p=select_product(geoms)
    (out/"source-product.json").write_text(json.dumps(p,ensure_ascii=False,indent=2))
    report={"master_sha256":h,"product_id":p["Id"],"product_name":p["Name"],
            "measurements_loaded":0,"scope":"single native B02 band integrity sample"}
    try:
        with tempfile.TemporaryDirectory() as d:
            local,key,xml,keys=download_native(p,Path(d))
            # Save original metadata bytes, not the entire source image.
            md=out/"original-metadata";md.mkdir()
            meta_manifest=[]
            for i,(k,data) in enumerate(xml.items()):
                f=md/(str(i)+"-"+Path(k).name)
                f.write_bytes(data)
                meta_manifest.append({"source_key":k,"file":str(f.relative_to(out)),"sha256":sha(data)})
            (out/"assets.json").write_text(json.dumps({"source_asset_keys":keys,"metadata":meta_manifest},indent=2))
            with rasterio.open(local) as ds:
                if ds.count!=1 or ds.crs is None:raise RuntimeError("Unexpected native raster")
                selected={}
                for ident,g in geoms.items():
                    gg=transform_geom("EPSG:4326",ds.crs,mapping(g))
                    try:w=geometry_window(ds,[gg])
                    except rasterio.errors.WindowError:continue
                    mask=geometry_mask([gg],out_shape=(int(w.height),int(w.width)),transform=ds.window_transform(w),invert=True,all_touched=True)
                    rr,cc=np.nonzero(mask)
                    if rr.size:selected[ident]=(rr.astype(np.int64)+int(w.row_off))*ds.width+cc.astype(np.int64)+int(w.col_off)
                if not selected:raise RuntimeError("No intersecting native pixels")
                index=np.unique(np.concatenate(list(selected.values())))
                # Read native data, including fill, zero and negative values where present.
                native=ds.read(1,masked=False)
                values=np.ascontiguousarray(native.ravel()[index])
                payload=values.tobytes()
                positions={i:np.searchsorted(index,v).tolist() for i,v in selected.items()}
                info={"dtype":values.dtype.str,"shape":[int(values.size)],"native_shape":[ds.height,ds.width],
                      "crs":ds.crs.to_wkt(),"transform":list(ds.transform),"nodata":ds.nodata,
                      "raster_tags":ds.tags(),"band_tags":ds.tags(1),"scale_metadata":ds.scales,"offset_metadata":ds.offsets,
                      "calibration_xml":meta_manifest,"source_asset_sha256":sha(local.read_bytes()),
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
                    db.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?)",("CDSE","Copernicus Data Space","ESA","https://dataspace.copernicus.eu/","native acquisitions","OData/S3",now))
                    db.execute("INSERT INTO sensors(id,platform_id,official_code,official_name,technology) VALUES (?,?,?,?,?)",(sat+"-MSI",sat,"MSI","Multispectral Instrument","optical"))
                    db.execute("INSERT INTO product_versions(id,source_id,official_code,version,processing_level,format) VALUES (?,?,?,?,?,?)",("pv","CDSE","MSIL2A",version,"L2A","SAFE/JP2"))
                    db.execute("INSERT INTO product_sensors VALUES (?,?,?)",("pv",sat+"-MSI","primary"))
                    db.execute("INSERT INTO product_variables(id,product_version_id,native_code,native_path,official_name,variable_role,native_dtype,dimensions_json,unit,nominal_resolution) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ("v","pv","B02","*/R10m/*_B02_10m.jp2","Blue band","measurement",values.dtype.str,"[\"row\",\"column\"]","1",10))
                    db.execute("INSERT INTO acquisitions(id,product_version_id,provider_product_id,observed_start,observed_end,retrieved_at,processing_baseline,footprint_geojson,original_uri,metadata_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ("a","pv",p["Id"],p["ContentDate"]["Start"],p["ContentDate"]["End"],now,version,canonical(p["GeoFootprint"]),"https://catalogue.dataspace.copernicus.eu/odata/v1/Products("+p["Id"]+")",canonical(p)))
                    db.execute("INSERT INTO acquisition_sensors VALUES (?,?,?)",("a",sat+"-MSI","primary"))
                    db.execute("INSERT INTO acquisition_assets(id,acquisition_id,original_filename,original_uri,format,asset_role,byte_count,source_checksum,attributes_json,manifest_json) VALUES (?,?,?,?,?,?,?,?,?,?)",
                               ("f","a",Path(key).name,"s3://eodata/"+key.split("eodata/",1)[-1],"JP2","native band",local.stat().st_size,info["source_asset_sha256"],canonical(info),canonical({"keys":keys,"metadata":meta_manifest})))
                    db.execute("INSERT INTO spatial_supports(id,acquisition_id,support_type,native_grid_id,crs,transform_json,dimensions_json,resolution_x,resolution_y) VALUES (?,?,?,?,?,?,?,?,?)",
                               ("s","a","pixel",p["Id"]+":B02",info["crs"],canonical(info["transform"]),canonical(info["native_shape"]),abs(ds.res[0]),abs(ds.res[1])))
                    db.execute("INSERT INTO ingestion_runs(id,started_at,finished_at,software_version,configuration_hash,status,metrics_json) VALUES (?,?,?,?,?,?,?)",("run",now,now,"sample-v1",h,"sample",canonical({"pixels":int(values.size)})))
                    cols="id,source_id,indicator,observed_at,retrieved_at,unit,spatial_support,quality,provenance_json,variable_id,acquisition_id,asset_id,support_id,storage_kind,native_dtype,shape_json,source_selection_json,payload_blob,payload_sha256,element_count,byte_count,encoding_json,ingestion_run_id"
                    args=("obs","CDSE","B02",p["ContentDate"]["Start"],now,"1","native pixel","raw; QA not yet ingested",canonical({"product":p["Id"]}),"v","a","f","s","block",values.dtype.str,canonical([int(values.size)]),canonical({"linear_indices":index.tolist(),"order":"C"}),payload,sha(payload),int(values.size),len(payload),canonical(info),"run")
                    db.execute("INSERT INTO satellite_observations("+cols+") VALUES ("+",".join("?" for _ in args)+")",args)
                    for ident,positions_in_block in positions.items():
                        db.execute("INSERT INTO satellite_observation_territories VALUES (?,?,?,?,?)",("obs",ident,h,canonical(positions_in_block),"all_touched"))
                    db.commit()
                    raw,sel,dtype=db.execute("SELECT payload_blob,source_selection_json,native_dtype FROM satellite_observations WHERE id='obs'").fetchone()
                    recovered=np.frombuffer(raw,dtype=np.dtype(dtype))
                    assert raw==payload and json.loads(sel)["linear_indices"]==index.tolist()
                    assert np.array_equal(recovered,native.ravel()[index])
                    assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
                    assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
                report.update({"measurements_loaded":int(values.size),"territories":len(positions),"bytes_native":len(payload),"payload_sha256":sha(payload),"roundtrip":"exact","status":"sample_passed"})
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
