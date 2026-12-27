"""Read-only inventory of existing MRV and EarthEngine authorized SQL partitions.

No missing product is inferred from a partial archive or from a catalogue. No database
is created. Intended for use with the real, complete mounts supplied by their owner.
"""
import argparse,json,sqlite3
from pathlib import Path

class ArchiveUnavailable(RuntimeError):pass

def open_existing(path):
    p=Path(path)
    if not p.is_file():raise ArchiveUnavailable("Existing central SQL partition not available")
    db=sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)
    db.execute("PRAGMA query_only=ON")
    return db

def _inspect(db,engine):
    if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise ArchiveUnavailable("Archive integrity check failed")
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if engine=="MRV":
        required={"acquisitions","product_versions","satellite_observations"}
        if not required<=tables:raise ArchiveUnavailable("MRV native schema not verified")
        rows=db.execute("""SELECT p.source_id,p.official_code,p.version,p.processing_level,
               count(DISTINCT a.id),count(o.id)
               FROM product_versions p JOIN acquisitions a ON p.id=a.product_version_id
               LEFT JOIN satellite_observations o ON o.acquisition_id=a.id
               GROUP BY p.source_id,p.official_code,p.version,p.processing_level""").fetchall()
        dup=db.execute("""SELECT count(*) FROM (SELECT product_version_id,provider_product_id
               FROM acquisitions GROUP BY product_version_id,provider_product_id HAVING count(*)>1)""").fetchone()[0]
        return {"groups":[dict(zip(("source","code","version","processing_level","acquisitions","observation_records"),r)) for r in rows],
                "duplicate_acquisition_groups":dup,"observation_record_semantics":"MRV rows may contain native arrays/blocks"}
    if engine=="EarthEngine":
        required={"acquisition","observation","variable","grid","progress","territory"}
        if not required<=tables:raise ArchiveUnavailable("EarthEngine native grid schema not verified")
        rows=db.execute("""SELECT a.source,a.collection,count(DISTINCT a.asset),count(o.asset)
              FROM acquisition a LEFT JOIN observation o ON o.source=a.source AND o.asset=a.asset
              GROUP BY a.source,a.collection""").fetchall()
        dup=db.execute("""SELECT count(*) FROM (SELECT source,asset FROM acquisition
                     GROUP BY source,asset HAVING count(*)>1)""").fetchone()[0]
        return {"groups":[dict(zip(("source","collection","acquisitions","observation_records"),r)) for r in rows],
                "duplicate_acquisition_groups":dup,"observation_record_semantics":"EarthEngine native cell records"}
    raise ValueError("Unknown engine")

def inventory(mrv_paths,ee_paths):
    if not mrv_paths or not ee_paths:raise ArchiveUnavailable("Both independent central archive mounts required")
    if any(not Path(p).is_file() for p in [*mrv_paths,*ee_paths]):
        raise ArchiveUnavailable("At least one authorized partition unavailable")
    all_paths=[Path(p).resolve() for p in [*mrv_paths,*ee_paths]]
    if len({(p.stat().st_dev,p.stat().st_ino) for p in all_paths})!=len(all_paths):
        raise ArchiveUnavailable("Partitions overlap or refer to same physical file")
    out={"scope":"provided SQL partitions only; not proof of complete central archive nor missing dates",
         "cross_engine_reconciliation":"pending native identity, grid, geometry and units","MRV":[],"EarthEngine":[]}
    for engine,paths in (("MRV",mrv_paths),("EarthEngine",ee_paths)):
        for p in paths:
            db=open_existing(p)
            try:
                db.execute("BEGIN")
                out[engine].append({"partition":Path(p).name,**_inspect(db,engine)})
            finally:db.close()
    return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mrv-db",action="append",required=True)
    p.add_argument("--earthengine-db",action="append",required=True)
    a=p.parse_args(argv)
    try:print(json.dumps(inventory(a.mrv_db,a.earthengine_db),allow_nan=False))
    except (ArchiveUnavailable,sqlite3.Error) as ex:p.error(str(ex))
if __name__=="__main__":main()
