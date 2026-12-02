"""CDSE OAuth + bounded read-only catalog probe. Never log credentials or tokens."""
import json,os,sys
from datetime import datetime,timezone
from pathlib import Path
import requests
from shapely.geometry import shape
from parameters import load

def main():
    data=load()
    p={r["parameter"]:r["value"] for r in data["copernicus_connection_parameters"]}
    pilot=next(r for r in data["pilot_scope"] if r["code"]=="PILOT-10HA")
    client=os.getenv(p["client_id_env"]);secret=os.getenv(p["client_secret_env"])
    out={"source":"CDSE Sentinel Hub","pilot":pilot["code"],"tested_at":datetime.now(timezone.utc).isoformat(),"credential_presence":bool(client and secret),"oauth_verified":False,"catalog_verified":False,"processing_requested":False}
    try:
        if not client or not secret:raise ValueError("Missing GitHub secret")
        r=requests.post(p["token_url"],data={"grant_type":"client_credentials","client_id":client,"client_secret":secret},timeout=30)
        out["oauth_http_status"]=r.status_code
        if r.status_code!=200:raise ValueError("OAuth rejected")
        token=r.json().get("access_token")
        if not token:raise ValueError("No access token")
        out["oauth_verified"]=True
        out["expires_in_seconds"]=r.json().get("expires_in")
        bbox=list(shape(json.loads(pilot["geometry_geojson"])).bounds)
        query={"bbox":bbox,"datetime":p["start"]+"T00:00:00Z/"+p["end"]+"T23:59:59Z","collections":[p["collection"]],"limit":int(p["limit"])}
        out["query"]=query
        r=requests.post(p["catalog_url"],headers={"Authorization":"Bearer "+token},json=query,timeout=40)
        out["catalog_http_status"]=r.status_code
        if r.status_code!=200:raise ValueError("Catalog rejected")
        features=r.json().get("features",[])
        out["scenes"]=[{"id":f.get("id"),"date":f.get("properties",{}).get("datetime"),"cloud_cover":f.get("properties",{}).get("eo:cloud_cover")} for f in features]
        out["catalog_verified"]=bool(features)
        out["scene_count"]=len(features)
        if not features:raise ValueError("No scenes found in specified date range")
    except ValueError as e:
        out["error"]=str(e) if str(e) in ("Missing GitHub secret","OAuth rejected","No access token","Catalog rejected","No scenes found in specified date range") else "Invalid response or configuration"
    except Exception as e:out["error_type"]=type(e).__name__
    Path("copernicus-connection.json").write_text(json.dumps(out,indent=2))
    print(json.dumps(out))
    return 0 if out["catalog_verified"] else 1
if __name__=="__main__":sys.exit(main())
