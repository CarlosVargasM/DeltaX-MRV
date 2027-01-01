"""Staged, copy-only SQLite migration for approved step 13. No live database writes."""
from contextlib import closing
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT / "sql" / "step13_satellite_storage_v2.sql"
CORE = ROOT / "shared_registry_schema.sql"
ORIGINAL = ("id","territory_id","source_id","indicator","observed_at","retrieved_at",
            "value","unit","missing_reason","spatial_support","geometry_geojson",
            "resolution_m","uncertainty","quality","provenance_json")
PROTECTED = ("territories","sources","meteorological_observations",
             "institutional_observations","deltax_results")
NEW = ("platforms","sensors","product_versions","product_sensors","product_variables",
       "acquisitions","acquisition_sensors","acquisition_assets","spatial_supports",
       "satellite_observation_territories","ingestion_runs")

def quote(s):
    return '"' + s.replace('"','""') + '"'

def columns(db, name):
    return tuple(r[1] for r in db.execute("PRAGMA table_info(" + quote(name) + ")"))

def fingerprint(db, name, cols=None):
    cols = tuple(cols or columns(db, name))
    selection = ",".join(map(quote,cols))
    h = hashlib.sha256()
    count = 0
    for row in db.execute("SELECT "+selection+" FROM "+quote(name)+" ORDER BY "+selection):
        h.update(repr(tuple(row)).encode("utf-8"))
        h.update(b"\n")
        count += 1
    return count, h.hexdigest()

def integrity(db):
    if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
        raise RuntimeError("SQLite integrity failure")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise RuntimeError("Foreign key integrity failure")

def migrate_copy(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if not source.is_file() or source == destination or destination.exists():
        raise ValueError("Require existing source and NEW distinct destination")
    if not destination.parent.is_dir():
        raise ValueError("Destination directory must exist")
    fd, temp_name = tempfile.mkstemp(prefix=".step13-", suffix=".sqlite", dir=destination.parent)
    os.close(fd)
    temp = Path(temp_name)
    db = None
    try:
        with closing(sqlite3.connect(source.as_uri()+"?mode=ro",uri=True)) as original, original:
            db = sqlite3.connect(temp)
            original.backup(db)
        db.execute("PRAGMA foreign_keys=ON")
        integrity(db)
        table_names = [r[0] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        if not set(PROTECTED+("satellite_observations",)).issubset(table_names):
            raise RuntimeError("Unexpected baseline schema")
        if set(NEW).intersection(table_names) or columns(db,"satellite_observations") != ORIGINAL:
            raise RuntimeError("Unexpected or already migrated satellite schema")
        # Refuse to drop a table with unmanaged dependents; review them explicitly.
        for name in table_names:
            if name != "satellite_observations" and any(r[2]=="satellite_observations"
                for r in db.execute("PRAGMA foreign_key_list("+quote(name)+")")):
                raise RuntimeError("Dependent foreign key: "+name)
        for typ,name,sql in db.execute("SELECT type,name,sql FROM sqlite_master WHERE type IN ('view','trigger','index') AND sql IS NOT NULL"):
            if "satellite_observations" in sql.lower() and name != "idx_satellite_observations_lookup":
                raise RuntimeError("Unmanaged dependency: "+typ+" "+name)
        before = {t:fingerprint(db,t) for t in table_names if t!="satellite_observations"}
        original_schema = {r[0]:r[1] for r in db.execute(
            "SELECT name,sql FROM sqlite_master WHERE type='table'") if r[0] in before}
        satellite_before = fingerprint(db,"satellite_observations",ORIGINAL)
        db.executescript("BEGIN IMMEDIATE;\n" + SCHEMA.read_text(encoding="utf-8"))
        if len(columns(db,"satellite_observations")) != 31:
            raise RuntimeError("Expected 31 satellite columns")
        if set(NEW)-{r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}:
            raise RuntimeError("Missing new table")
        if satellite_before != fingerprint(db,"satellite_observations",ORIGINAL):
            raise RuntimeError("Legacy observation mismatch")
        for name, digest in before.items():
            if fingerprint(db,name)!=digest or db.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone()[0]!=original_schema[name]:
                raise RuntimeError("Protected table changed: "+name)
        if db.execute("SELECT count(*) FROM platforms").fetchone()[0]!=22:
            raise RuntimeError("Incorrect platform scope")
        integrity(db)
        db.commit()
        db.close()
        db=None
        # Atomic no-overwrite publication of the copy, on the same filesystem.
        os.link(temp,destination)
        return {"destination":str(destination),"legacy_satellite_rows":satellite_before[0],
                "protected_tables_verified":len(before),"new_tables":len(NEW),
                "satellite_columns":31,"platforms":22,"integrity":"ok"}
    finally:
        if db is not None:
            db.close()
        temp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("destination",type=Path)
    a=p.parse_args()
    print(json.dumps(migrate_copy(a.source,a.destination),ensure_ascii=False))

if __name__=="__main__":
    main()
