"""Read-only interface to the existing satellite SQL archive. No external fallback."""
import json,os,sqlite3
from datetime import datetime,timezone
from pathlib import Path
from shapely.geometry import shape,box
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel

router=APIRouter(prefix="/api/satellite")
class Search(BaseModel):
    collections:list[str]|None=None
    datetime:str
    intersects:dict|None=None
    bbox:list[float]|None=None
    limit:int|None=None

def archive():
    configured=os.environ.get("DELTAX_SATELLITE_DB")
    if not configured or not Path(configured).is_file():
        raise HTTPException(503,"MRV satellite archive is not mounted")
    db=sqlite3.connect(Path(configured).resolve().as_uri()+"?mode=ro",uri=True,check_same_thread=False)
    db.row_factory=sqlite3.Row
    return db

@router.get("/archive-inventory")
def archive_inventory():
    """Expose mounted partitions by actual schema, not by filename."""
    paths=[]
    if os.environ.get("DELTAX_SATELLITE_DB"):
        paths.append(Path(os.environ["DELTAX_SATELLITE_DB"]))
    if os.environ.get("DELTAX_MRV_SQL_DIR"):
        paths.extend(Path(os.environ["DELTAX_MRV_SQL_DIR"]).glob("*.sqlite"))
    result=[]
    for p in sorted({p.resolve() for p in paths if p.is_file()}):
        db=sqlite3.connect(p.as_uri()+"?mode=ro",uri=True)
        try:
            tables={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
            kind="native" if {"acquisitions","satellite_observations","product_versions"}<=tables else "territorial" if "task7_pixels" in tables else "other"
            result.append({"partition":p.name,"schema":kind,"tables":sorted(tables)})
        finally:db.close()
    if not result:raise HTTPException(503,"MRV SQL partitions not mounted")
    return {"source":"DeltaX-MRV","partitions":result}

def instant(s):
    return datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(timezone.utc)

@router.get("/collections")
def collections():
    db=archive()
    try:
        rows=db.execute("""SELECT p.official_code,p.processing_level,COUNT(DISTINCT a.id) AS acquisitions
        FROM product_versions p JOIN acquisitions a ON a.product_version_id=p.id
        WHERE EXISTS (SELECT 1 FROM satellite_observations o WHERE o.acquisition_id=a.id AND o.storage_kind IN (\'scalar\',\'vector\',\'matrix\',\'block\'))
        GROUP BY p.official_code,p.processing_level ORDER BY p.official_code,p.processing_level""")
        return {"collections":[dict(r) for r in rows],"source":"DeltaX-MRV"}
    finally:db.close()

@router.post("/search")
def search(req:Search):
    try:
        start,end=map(instant,req.datetime.split("/"))
        area=shape(req.intersects) if req.intersects else box(*req.bbox)
        if start>end or not area.is_valid or area.is_empty:raise ValueError()
    except Exception:
        raise HTTPException(400,"Invalid geographic or temporal scope")
    features=[]
    db=archive()
    try:
        rows=db.execute("""SELECT DISTINCT a.*,p.official_code,p.processing_level
        FROM acquisitions a JOIN product_versions p ON p.id=a.product_version_id
        WHERE EXISTS (SELECT 1 FROM satellite_observations o WHERE o.acquisition_id=a.id AND o.storage_kind IN ('scalar','vector','matrix','block'))""")
        for a in rows:
            code=str(a["official_code"]).upper()
            level=str(a["processing_level"] or "").upper()
            sentinel=(("S2" in code or "SENTINEL-2" in code or "SENTINEL_2" in code or code=="MSIL2A") and ("L2A" in code or "L2A" in level or "LEVEL-2A" in level))
            collection="sentinel-2-l2a" if sentinel else str(a["official_code"])
            requested={x.casefold() for x in (req.collections or [])}
            if requested and "*" not in requested and not requested.intersection({collection.casefold(),code.casefold()}):continue
            if not a["footprint_geojson"]:continue
            try:
                date=instant(a["observed_start"]);geom=json.loads(a["footprint_geojson"])
                if not start<=date<=end or not area.intersects(shape(geom)):continue
                meta=json.loads(a["metadata_json"] or "{}")
            except (ValueError,TypeError):continue
            props=dict(meta.get("properties") or {})
            props["datetime"]=a["observed_start"]
            props["archive_acquisition_id"]=a["id"]
            props["archive_source"]="DeltaX-MRV"
            props.setdefault("platform",meta.get("platform"))
            props.setdefault("eo:cloud_cover",meta.get("eo:cloud_cover",meta.get("CLOUDY_PIXEL_PERCENTAGE")))
            features.append({"type":"Feature","id":a["provider_product_id"],"collection":collection,"geometry":geom,"properties":props,"assets":{},"links":[]})
    except sqlite3.Error as e:
        raise HTTPException(503,"MRV archive schema unavailable") from e
    finally:db.close()
    features.sort(key=lambda f:f["properties"]["datetime"])
    return {"type":"FeatureCollection","features":features,"numberMatched":len(features),"links":[],"source":"DeltaX-MRV","scope":"stored acquisitions only; absence is not proof of no satellite acquisition"}

@router.get("/observations")
def observations(territory:str,indicator:str|None=None,start:str|None=None,end:str|None=None):
    """Stream original archived payloads and territory association; no filtering by quality."""
    import base64
    from fastapi.responses import StreamingResponse
    db=archive()
    try:
        if not db.execute("SELECT 1 FROM territories WHERE id=?",(territory,)).fetchone():
            raise HTTPException(404,"Territory absent from MRV archive")
        sql="""SELECT o.*,t.geometry_hash,t.selection_json,t.intersection_method
            FROM satellite_observations o JOIN satellite_observation_territories t ON t.observation_id=o.id
            WHERE t.territory_id=?"""
        args=[territory]
        for clause,value in [(" AND o.indicator=?",indicator),(" AND o.observed_at>=?",start),(" AND o.observed_at<=?",end)]:
            if value is not None:sql+=clause;args.append(value)
        sql+=" ORDER BY o.observed_at,o.id,t.geometry_hash"
        cursor=db.execute(sql,args)
    except Exception:
        db.close();raise
    def lines():
        try:
            for row in cursor:
                d=dict(row);blob=d.pop("payload_blob",None)
                if blob is not None:d["payload_base64"]=base64.b64encode(blob).decode("ascii")
                d.update(archive_source="DeltaX-MRV",requested_territory=territory)
                yield json.dumps(d,ensure_ascii=False,allow_nan=False)+"\n"
        finally:db.close()
    return StreamingResponse(lines(),media_type="application/x-ndjson")
