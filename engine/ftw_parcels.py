"""Fields of the World (FTW), second edition, CC-BY-4.0.
Predicted agricultural field boundaries, not cadastral ownership.
Source: https://source.coop/ftw/global-data-2e
"""
import argparse, json, math, uuid
from datetime import datetime, timezone
from pathlib import Path
import duckdb
from shapely.geometry import shape, box

BASE="https://data.source.coop/ftw/global-data-2e/vector"
YEARS={2018,2020,2021,2022,2023,2024,2025}
ATTRIBUTION="Fields of the World (FTW) / Taylor Geospatial and partners, CC-BY-4.0"
def zones(bounds):
    w,s,e,n=map(float,bounds)
    if not all(map(math.isfinite,(w,s,e,n))) or not (-180<=w<e<=180 and -90<=s<n<=90) or e-w>6 or n-s>6:
        raise ValueError("Use a valid local WGS84 bbox, max 6 degrees per axis")
    # Include adjacent zone at a boundary; overlap is resolved by source ID.
    return list(range(min(60,max(1,math.floor((w+180)/6)+1)),min(60,max(1,math.floor((e+180)/6)+1))+1))
def urls(year,bounds):
    if year not in YEARS:raise ValueError("Select a year with updated processing")
    return [(z,f"{BASE}/{year}/zone={z:02d}/utm{z:02d}.parquet") for z in zones(bounds)]
def db():
    c=duckdb.connect()
    for ext in ("httpfs","spatial"):
        c.execute(f"INSTALL {ext}");c.execute(f"LOAD {ext}")
    return c
def scan(c,path,bounds,limit):
    w,s,e,n=bounds
    desc=c.execute("DESCRIBE SELECT * FROM read_parquet(?)",[path]).fetchall()
    columns={x[0]:x[1] for x in desc}
    if not {"id","geometry","metrics:area","score"}<=columns.keys():
        raise ValueError("FTW schema differs from expected; inspect source")
    geom='geometry' if columns['geometry'].upper().startswith('GEOMETRY') else 'ST_GeomFromWKB(geometry)'
    where=""
    params=[path]
    if "bbox" in columns and all(k in columns["bbox"].lower() for k in ("xmin","xmax","ymin","ymax")):
        where="bbox.xmax >= ? AND bbox.xmin <= ? AND bbox.ymax >= ? AND bbox.ymin <= ? AND "
        params.extend([w,e,s,n])
    sql=f"""SELECT CAST(id AS VARCHAR), "metrics:area", score, ST_AsGeoJSON({geom})
    FROM read_parquet(?) WHERE {where}
    ST_Intersects({geom},ST_MakeEnvelope(?,?,?,?))
    """
    params.extend([w,s,e,n])
    if limit is not None:
        sql+=" LIMIT ?";params.append(limit)
    return c.execute(sql,params).fetchall()
def candidate_id(year,zone,source_id):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,f"FTW/2e/{year}/{zone}/{source_id}"))
def query(bounds,year=2025,limit=None,connection=None,partitions=None):
    bounds=tuple(map(float,bounds));zones(bounds)
    if limit is not None and limit<1:raise ValueError("limit must be positive or None")
    own=connection is None
    c=connection or db()
    features=[]; seen=set();sources=[]; truncated=False
    try:
        for zone,path in (partitions if partitions is not None else urls(year,bounds)):
            records=scan(c,path,bounds,None if limit is None else limit+1)
            sources.append(str(path))
            if limit is not None and len(records)>limit:truncated=True
            for source_id,area,score,raw in records:
                key=(zone,source_id)
                if key in seen:continue
                seen.add(key)
                geom=json.loads(raw)
                g=shape(geom)
                if g.is_empty or not g.is_valid or g.geom_type not in ("Polygon","MultiPolygon"):continue
                if limit is not None and len(features)>=limit:truncated=True;continue
                area=float(area) if area is not None and math.isfinite(area) else None
                score=float(score) if score is not None and math.isfinite(score) else None
                features.append({"type":"Feature","id":candidate_id(year,zone,source_id),
                    "geometry":geom,"properties":{"source":"FTW","edition":2,"year":year,
                    "zone":zone,"source_id":source_id,"candidate_id":candidate_id(year,zone,source_id),
                    "area_m2":area,"area_ha":area/10000 if area is not None else None,
                    "model_score":score,"status":"candidate_not_validated","deltax_parcel_id":None}})
    finally:
        if own:c.close()
    return {"type":"FeatureCollection","features":features,"metadata":{"source":"FTW 2e",
        "attribution":ATTRIBUTION,"license":"https://creativecommons.org/licenses/by/4.0/",
        "year":year,"bbox":bounds,"partitions":sources,"count":len(features),"truncated":truncated,
        "retrieved_at":datetime.now(timezone.utc).isoformat(),
        "warning":"Predicted field units, not legal parcels. Source IDs are year-specific; assign permanent DeltaX IDs only after field confirmation."}}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--bbox",required=True,help="west,south,east,north (WGS84)")
    p.add_argument("--year",type=int,default=2025);p.add_argument("--limit",type=int,default=None,help="optional caller cap; default returns every candidate")
    p.add_argument("--out",default="ftw-candidates.geojson")
    a=p.parse_args()
    data=query([float(x) for x in a.bbox.split(",")],a.year,a.limit)
    Path(a.out).write_text(json.dumps(data,indent=2,allow_nan=False))
    print(json.dumps(data["metadata"],indent=2))
