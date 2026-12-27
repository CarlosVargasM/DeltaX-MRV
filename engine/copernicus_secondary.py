"""Explicit validation of openEO NDVI and CDSE object inventory; no native archive writes."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path

from copernicus_candidates import digest, ProviderError

OPENEO="https://openeo.dataspace.copernicus.eu"
S3="https://eodata.dataspace.copernicus.eu"

def s3_objects(s3, product_path, max_pages):
    # OData S3Path starts with /eodata/. Only list the selected product, never bulk download.
    if not product_path.startswith("/eodata/Sentinel-2/") or not product_path.rstrip("/").endswith(".SAFE"):
        raise ValueError("Expected a Sentinel-2 SAFE product path returned by OData")
    prefix=product_path[len("/eodata/"):].rstrip("/")+"/"
    objects=[];token=None;seen=set()
    for _ in range(max_pages):
        kwargs={"Bucket":"eodata","Prefix":prefix}
        if token: kwargs["ContinuationToken"]=token
        response=s3.list_objects_v2(**kwargs)
        for entry in response.get("Contents",[]):
            key=entry["Key"]
            if not key.startswith(prefix): raise ProviderError("unexpected_s3_key")
            objects.append({"key":key,"bytes":entry["Size"]})
        if not response.get("IsTruncated"): return objects
        token=response.get("NextContinuationToken")
        if not token or token in seen: raise ProviderError("invalid_s3_pagination")
        seen.add(token)
    raise ProviderError("s3_page_budget_exhausted")

def s3_client():
    import boto3
    from botocore.config import Config
    access,secret=os.getenv("CDSE_S3_ACCESS_KEY"),os.getenv("CDSE_S3_SECRET_KEY")
    if not access or not secret: raise ProviderError("missing_cdse_s3_credentials")
    return boto3.client("s3",endpoint_url=S3,aws_access_key_id=access,aws_secret_access_key=secret,
                        region_name="default",config=Config(retries={"total_max_attempts":1},s3={"addressing_style":"path"}))

def openeo_ndvi(connection,geometry,start,end):
    # Documented CDSE NDVI workflow; the backend's native grid/radiometry remain unverified.
    # This candidate has no valid pixel count; never enters MRV's canonical archive.
    cube=connection.load_collection("SENTINEL2_L2A",
        temporal_extent=[start.isoformat(),end.isoformat()],bands=["B04","B08","SCL"])
    red,nir,scl=cube.band("B04"),cube.band("B08"),cube.band("SCL")
    den=nir+red
    ndvi=(nir-red)/den
    ndvi=ndvi.mask(((scl != 4) & (scl != 5)) | (red < 0) | (nir < 0) | (den <= 0))
    fc={"type":"FeatureCollection","features":[{"type":"Feature","geometry":geometry,"properties":{}}]}
    result=ndvi.aggregate_spatial(geometries=fc,reducer="mean").execute()
    # openEO execute returns JSON-decoded numerical data for aggregate_spatial.
    # Retain only a validated date -> numeric values shape; never accept imagery or arbitrary payloads.
    if not isinstance(result,dict): raise ProviderError("unexpected_openeo_result")
    clean={}
    def numbers(x):
        if x is None: return None
        if type(x) in (int,float) and math.isfinite(x):
            if not -1.000001<=x<=1.000001: raise ProviderError("openeo_ndvi_out_of_range")
            return x
        if isinstance(x,list): return [numbers(v) for v in x]
        raise ProviderError("unexpected_openeo_numeric_result")
    for stamp,value in result.items():
        try: day=dt.date.fromisoformat(stamp[:10])
        except (TypeError,ValueError): raise ProviderError("unexpected_openeo_timestamp") from None
        if not start<=day<end: raise ProviderError("openeo_timestamp_outside_interval")
        clean[stamp]=numbers(value)
    return clean

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    s=sub.add_parser("s3")
    s.add_argument("--inventory",required=True,help="OData catalog report")
    s.add_argument("--product-id",required=True)
    s.add_argument("--max-pages",type=int,required=True)
    o=sub.add_parser("openeo")
    o.add_argument("--territory",required=True)
    o.add_argument("--parcel",required=True)
    o.add_argument("--start",type=dt.date.fromisoformat,required=True)
    o.add_argument("--end",type=dt.date.fromisoformat,required=True)
    for item in (s,o):
        item.add_argument("--report",required=True)
        item.add_argument("--live",action="store_true",help="Authorize one explicitly scoped validation")
    a=p.parse_args()
    if not a.live: p.error("Use --live only with an approved free-account scope")
    try:
        if a.mode=="s3":
            if a.max_pages<1: p.error("Invalid page budget")
            inv=json.loads(Path(a.inventory).read_text())
            selected=[row for row in inv["inventory"] if row["Id"]==a.product_id]
            if len(selected)!=1: p.error("Product must be identified in OData inventory")
            objects=s3_objects(s3_client(),selected[0]["S3Path"],a.max_pages)
            report={"provider":"cdse-s3","product_id":a.product_id,"object_count":len(objects),"objects":objects,"measurements":0}
        else:
            if not a.start<a.end<=dt.datetime.now(dt.timezone.utc).date(): p.error("Invalid date range")
            from master_aoi import parcel_collection
            fc=parcel_collection(a.territory)
            selected=[f for f in fc["features"] if str(f["id"])==a.parcel]
            if len(selected)!=1: p.error("Invalid master parcel")
            from copernicus_credentials import credential_pair
            pair=credential_pair("openeo")
            if not pair: raise ProviderError("missing_openeo_credentials")
            _,cid,secret=pair
            import openeo
            conn=openeo.connect(OPENEO).authenticate_oidc_client_credentials(client_id=cid,client_secret=secret)
            geometry=selected[0]["geometry"]
            report={"provider":"openeo","territory":a.territory,"parcel":a.parcel,"master_sha":fc["metadata"]["geometry_sha256"],
                "geometry_sha":digest(geometry),"indicator":"NDVI","start":str(a.start),"exclusive_end":str(a.end),
                "numeric_candidates":openeo_ndvi(conn,geometry,a.start,a.end),"valid_pixel_counts":None}
        report.update({"canonical_native_writes":0,"native_equivalence":"not_established","account_remaining":None})
    except Exception as exc:
        # Avoid dumping SDK/auth error bodies or credentials into public artifacts/logs.
        report={"provider":a.mode,"failure":exc.code if isinstance(exc,ProviderError) else type(exc).__name__,
                "canonical_native_writes":0,"native_equivalence":"not_established"}
    path=Path(a.report);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k not in ("objects","numeric_candidates")}))
    if "failure" in report: raise SystemExit(2)

if __name__=="__main__": main()
