"""Task 7 authorization gate and circular area preparation. No satellite acquisition on import."""
import hashlib, json, math, os, sqlite3
from cooperative_master import MASTER_URL, cooperative_rows, read_master_bytes
from pathlib import Path
from urllib.parse import urlsplit
from pyproj import CRS, Transformer
from shapely.geometry import Polygon, mapping
from shapely.ops import transform

ROOT = Path(__file__).resolve().parents[1]
def policy(connection=None):
    own = connection is None
    if own:
        connection = sqlite3.connect(":memory:")
        from parameters import initialize
        initialize(connection)
    try:
        p = dict(connection.execute("SELECT parameter,value FROM task7_policy"))
        if (p["version"],p["source"],p["collection"],p["eligible_scl"],p["fallback"]) != ("2026-12-09-v2","CDSE","sentinel-2-l2a","4","forbidden"):
            raise ValueError("Unauthorized Task 7 policy")
        return p
    finally:
        if own: connection.close()

def require_url(url, p=None):
    p = p or policy()
    if url not in (p["token_url"],p["catalog_url"],p["process_url"]):
        raise ValueError("Satellite source prohibited: CDSE official endpoints only")
    u = urlsplit(url)
    if u.scheme != "https" or u.hostname not in ("identity.dataspace.copernicus.eu","sh.dataspace.copernicus.eu") or u.username or u.password:
        raise ValueError("Unauthorized endpoint")
    return url

def post(url, *, p=None, **kwargs):
    import requests
    r = requests.post(require_url(url,p),allow_redirects=False,timeout=120,**kwargs)
    if r.status_code != 200:
        raise RuntimeError("CDSE request failed, HTTP "+str(r.status_code))
    return r

def circle(lat,lon,ha,p):
    radius=math.sqrt(ha*float(p["m2_per_ha"])/math.pi)
    n=int(p["circle_vertices"])
    # Equal-area local projection; polygon approximates circle, with area correction.
    corrected=radius*math.sqrt(2*math.pi/(n*math.sin(2*math.pi/n)))
    poly=Polygon([(corrected*math.cos(2*math.pi*i/n),corrected*math.sin(2*math.pi*i/n)) for i in range(n)])
    crs=CRS.from_proj4(f"+proj=laea +lat_0={lat} +lon_0={lon} +datum=WGS84 +units=m")
    actual=poly.area/float(p["m2_per_ha"])
    if abs(actual-ha)/ha*100>float(p["area_tolerance_percent"]): raise ValueError("Area closure")
    geo=transform(Transformer.from_crs(crs,"EPSG:4326",always_xy=True).transform,poly)
    return radius,json.dumps(mapping(geo),allow_nan=False)

def prepare(connection):
    p=policy(connection)
    if p["registry"] != MASTER_URL: raise ValueError("Registry reference migration required")
    raw=read_master_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    roster=cooperative_rows(raw)
    if {c["id"] for c in roster}!={f"SV-{i:02d}" for i in range(1,int(p["count"])+1)} or len(roster)!=int(p["count"]): raise ValueError("Invalid roster")
    months=[]
    y,m=map(int,p["start_month"].split("-"))
    while f"{y:04d}-{m:02d}"<=p["end_month"]:
        months.append(f"{y:04d}-{m:02d}")
        y,m=(y+1,1) if m==12 else (y,m+1)
    with connection:
        for c in roster:
            ref=c.get("reference") or {}; lat,lon=ref.get("lat"),ref.get("lon")
            ha=c.get("reported_area_ha"); radius=geo=None
            if not isinstance(ha,(int,float)) or not math.isfinite(ha) or ha<=0: status="missing_area"
            elif not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not (-90<lat<90 and -180<=lon<=180): status="missing_coordinates"
            else: status="ready"; radius,geo=circle(lat,lon,ha,p)
            old=connection.execute("SELECT registry_sha256 FROM task7_areas WHERE cooperative_id=?",(c["id"],)).fetchone()
            if old and old[0]!=digest: raise ValueError("Registry changed; retain prior scope version separately")
            connection.execute("INSERT OR IGNORE INTO task7_areas VALUES(?,?,?,?,?,?,?,?,?)",(c["id"],lat,lon,ha,radius,geo,ref.get("scope"),digest,status))
            connection.executemany("INSERT OR IGNORE INTO task7_monthly(cooperative_id,month,status) VALUES(?,?,?)",[(c["id"],m,"pending_processing" if status=="ready" else status) for m in months])
    return dict(connection.execute("SELECT status,COUNT(*) FROM task7_areas GROUP BY status"))

def token(p=None):
    p=p or policy()
    client=os.environ.get(p["client_id_env"]); secret=os.environ.get(p["client_secret_env"])
    if not client or not secret: raise RuntimeError("CDSE credentials unavailable")
    return post(p["token_url"],p=p,data={"grant_type":"client_credentials","client_id":client,"client_secret":secret}).json()["access_token"]

def catalog(access_token,geometry,start,end,p=None):
    p=p or policy()
    body={"collections":[p["collection"]],"intersects":geometry,"datetime":start+"/"+end,"limit":100}
    result=[]; seen=set()
    while True:
        j=post(p["catalog_url"],p=p,headers={"Authorization":"Bearer "+access_token},json=body).json()
        result.extend(j["features"])
        nxt=j.get("context",{}).get("next")
        if nxt is None: break
        if str(nxt) in seen: raise RuntimeError("CDSE catalog pagination repeated")
        seen.add(str(nxt)); body["next"]=nxt
    return result

def process_response(access_token,payload,p=None):
    """Guarded transport only; caller must validate numeric outputs and provenance before storing."""
    p=p or policy()
    data=payload["input"]["data"]
    if len(data)!=1 or data[0]["type"]!=p["collection"]: raise ValueError("Unauthorized data collection")
    if "dataFilter" not in data[0] or "timeRange" not in data[0]["dataFilter"]: raise ValueError("Time range required")
    return post(p["process_url"],p=p,headers={"Authorization":"Bearer "+access_token,"Accept":"application/x-tar"},json=payload).content

if __name__=="__main__":
    import argparse
    from parameters import initialize
    parser=argparse.ArgumentParser(); parser.add_argument("--db",required=True); args=parser.parse_args()
    with sqlite3.connect(args.db) as db:
        initialize(db); print(json.dumps(prepare(db),sort_keys=True))
