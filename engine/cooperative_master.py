"""Read the single authorized cooperative master; no independent roster."""
import json
import os
from pathlib import Path
from urllib.request import urlopen

MASTER_URL = "https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json"

def read_master_bytes():
    # An explicit path permits use of the canonical master in local/offline tests.
    path = os.environ.get("DELTAX_MASTER_COOPERATIVES_PATH")
    if path:
        payload = Path(path).read_bytes()
    else:
        local = Path(__file__).with_name("DeltaX-Master-Cooperatives.json")
        if local.is_file():
            payload = local.read_bytes()
        else:
            with urlopen(MASTER_URL, timeout=30) as response:
                payload = response.read()
    return payload

def cooperative_rows(payload):
    """Every cooperative of the master, whatever their number; monitoring sites are not cooperatives."""
    rows = json.loads(payload)
    if not isinstance(rows, list) or not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Invalid DeltaX cooperative master")
    return [r for r in rows if r.get("entity_type") != "monitoring_site"]

def load_cooperatives():
    rows = cooperative_rows(read_master_bytes())
    geom_path = os.environ.get("DELTAX_MASTER_GEOMETRIES_PATH")
    local = Path(__file__).with_name("DeltaX-Master-Geometries.json")
    if geom_path or local.is_file():
        geometry = json.loads(Path(geom_path or local).read_bytes())
    else:
        with urlopen(MASTER_URL.replace("DeltaX-Master-Cooperatives.json","DeltaX-Master-Geometries.json"), timeout=30) as response:
            geometry = json.load(response)
    for row in rows:
        rec = geometry["cooperatives"][row["id"]]
        if rec["cooperative_id"] != row["id"] or rec["target_ha"] != row["reported_area_ha"]:
            raise ValueError("Geometry reference mismatch")
        row["reference"] = rec["reference"]
    return rows

def seed_cooperatives(connection, rows=None):
    rows = load_cooperatives() if rows is None else rows
    values = []
    for r in rows:
        ref = r.get("reference") or {}
        values.append((r["id"],r["name"],r["short_name"],r["legal_name"],
                       r["activity"],r["location"],r.get("reported_area_ha"),
                       r["area_status"],ref.get("lat"),ref.get("lon"),ref.get("scope"),
                       r.get("territory_id"),r["territory_status"]))
    # Keep locally assigned territory relationships and existing observations.
    connection.executemany("""INSERT INTO cooperative_registry
      (id,name,short_name,legal_name,activity,locality,reported_area_ha,area_status,
       reference_lat,reference_lon,reference_scope,territory_id,territory_status)
      VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
      ON CONFLICT(id) DO UPDATE SET name=excluded.name,short_name=excluded.short_name,
       legal_name=excluded.legal_name,activity=excluded.activity,locality=excluded.locality,
       reported_area_ha=excluded.reported_area_ha,area_status=excluded.area_status,
       reference_lat=excluded.reference_lat,reference_lon=excluded.reference_lon,
       reference_scope=excluded.reference_scope""", values)
    connection.executemany("INSERT OR IGNORE INTO cooperative_monthly(cooperative_id,month) VALUES (?,?)",
                           [(r["id"],f"2026-{month:02d}") for r in rows for month in range(1,13)])
