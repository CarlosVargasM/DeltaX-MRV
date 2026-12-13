"""Step 13: real Copernicus catalogue inventory, no imagery or inferred values.
Uses ONLY the protected geometry master. Catalogue results are not measurements.
"""
import argparse, base64, collections, datetime, gzip, hashlib, json, sqlite3
from pathlib import Path
import requests
from shapely.geometry import shape, box
from shapely.ops import unary_union
from shapely.prepared import prep
from migrate_satellite_storage_v2 import migrate_copy, CORE

ROOT=Path(__file__).resolve().parent
MASTER=ROOT/"DeltaX-Master-Geometries.json"
URL="https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
BEGIN="2015-06-01"
END="2025-06-01"

def canonical(x): return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def sha(x): return hashlib.sha256(x).hexdigest()
def get_geometries():
    raw=MASTER.read_bytes()
    records=json.loads(raw)["cooperatives"]
    assert set(records)=={f"SV-{i:02d}" for i in range(1,26)}
    geoms={}
    for ident,rec in records.items():
        data=gzip.decompress(base64.b64decode(rec["geometry_gzip"]))
        assert sha(data)==rec["sha256"], ident
        fc=json.loads(data)
        assert len(fc["features"])==rec["parcel_count"], ident
        geom=unary_union([shape(f["geometry"]) for f in fc["features"]])
        assert not geom.is_empty and geom.is_valid, ident
        geoms[ident]=geom
    return sha(raw),geoms

def query(session, collection, start,end,bounds):
    minx,miny,maxx,maxy=bounds
    wkt=box(minx,miny,maxx,maxy).wkt
    filt=(f"Collection/Name eq '{collection}' and ContentDate/Start ge {start}T00:00:00.000Z "
          f"and ContentDate/Start lt {end}T00:00:00.000Z and "
          f"OData.CSC.Intersects(area=geography'SRID=4326;{wkt}')")
    url=URL
    params={"$filter":filt,"$top":1000,"$orderby":"ContentDate/Start asc"}
    seen=set()
    while url:
        if url in seen: raise RuntimeError("Repeated pagination link")
        seen.add(url)
        response=session.get(url,params=params,timeout=90)
        response.raise_for_status()
        page=response.json()
        if not isinstance(page.get("value"),list): raise RuntimeError("Malformed provider response")
        yield from page["value"]
        url=page.get("@odata.nextLink")
        params=None

def platform(name):
    prefix=name[:3].upper()
    return {"S2A":"S2A","S2B":"S2B","S2C":"S2C","S1A":"S1A","S1B":"S1B","S1C":"S1C"}.get(prefix)

def run(out,start,end):
    assert BEGIN<=start<end<=END
    out.mkdir(parents=True,exist_ok=False)
    master_hash,geoms=get_geometries()
    prepared={i:prep(g) for i,g in geoms.items()}
    bounds=unary_union(list(geoms.values())).bounds
    original=out/"initial.sqlite"
    with sqlite3.connect(original) as db: db.executescript(CORE.read_text())
    registry=out/"catalogue.sqlite"
    migrate_copy(original,registry)
    now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    counts=collections.Counter()
    by_territory=collections.Counter()
    errors=[]
    session=requests.Session()
    # Preserve complete returned catalogue JSON records for reproducibility.
    with sqlite3.connect(registry) as db, gzip.open(out/"catalogue.jsonl.gz","wt",encoding="utf-8") as stream:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?)",
                   ("CDSE","Copernicus Data Space","ESA/European Commission",URL,"catalogue query","OData v1",now))
        # Separate product versions by product type and processing baseline where identifiable.
        # Products whose version is not explicit stay catalogue-only, not scientific observations.
        for collection in ("SENTINEL-2","SENTINEL-1"):
            try:
                seen=set()
                for product in query(session,collection,start,end,bounds):
                    pid=product["Id"]
                    if pid in seen: continue
                    seen.add(pid)
                    geom=product.get("GeoFootprint")
                    if not geom:
                        counts["missing_footprint"]+=1
                        continue
                    footprint=shape(geom)
                    intersects=[ident for ident,pg in prepared.items() if pg.intersects(footprint)]
                    if not intersects: continue
                    sat=platform(product["Name"])
                    if sat is None:
                        counts["outside_platform_scope"]+=1
                        continue
                    stream.write(canonical({"collection":collection,"platform":sat,
                       "territories":intersects,"product":product})+"\n")
                    counts[sat]+=1
                    for ident in intersects: by_territory[ident]+=1
                    # The registry is a staging copy; catalogue metadata cannot be mistaken for native measurements.
                counts[collection+"_catalogue_complete"]=1
            except Exception as exc:
                errors.append({"collection":collection,"error":str(exc)})
        db.execute("INSERT INTO ingestion_runs(id,started_at,finished_at,software_version,configuration_hash,status,actual_manifest_uri,metrics_json) VALUES (?,?,?,?,?,?,?,?)",
                   ("catalogue:"+start,now,datetime.datetime.now(datetime.timezone.utc).isoformat(),"step13-cdse-v1",
                    sha(canonical({"master":master_hash,"start":start,"end":end}).encode()),
                    "partial" if errors else "catalogue_complete","catalogue.jsonl.gz",canonical(dict(counts))))
        db.commit()
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    original.unlink()
    report={"geometry_master_sha256":master_hash,"territories":len(geoms),"start":start,"end_exclusive":end,
      "provider":URL,"counts":dict(counts),"by_territory":dict(by_territory),
      "catalogue_records":sum(counts[s] for s in ("S2A","S2B","S2C","S1A","S1B","S1C")),
      "native_measurements_loaded":0,"errors":errors,
      "note":"Catalogue inventory only; native imagery retrieval requires authenticated access. No cloud exclusion, no fixed image count, no consolidation."}
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps(report,ensure_ascii=False))
    if errors: raise RuntimeError("Incomplete catalogue; inspect report, do not interpret as no acquisitions")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--start",required=True)
    p.add_argument("--end",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    run(a.output,a.start,a.end)
