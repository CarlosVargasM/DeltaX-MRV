"""Coordinate registry projection from the canonical masters."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
STATUS="ftw_candidate_geometry_reference_only"
def populate(connection,master_path,geometry_path):
    raw=Path(master_path).read_bytes()
    rows=json.loads(raw); sha=hashlib.sha256(raw).hexdigest()
    geometries=json.loads(Path(geometry_path).read_text()) if Path(geometry_path).exists() else {}
    records=geometries.get("cooperatives",{})
    connection.executescript((ROOT/"sql/023_ftw_selection.sql").read_text())
    for row in rows:
        ident=row["id"];ref=row["reference"];target=row.get("reported_area_ha")
        rec=records.get(ident,{})
        candidates=[x for x in row.get("coordinate_references",[]) if x.get("status")==STATUS]
        candidate=rec.get("candidate_reference")
        linked=(len(candidates)==1 and candidate==candidates[0] and rec.get("status")=="validated"
                and rec.get("target_ha")==target and rec.get("reference",{}).get("lat")==ref["lat"]
                and rec.get("reference",{}).get("lon")==ref["lon"]
                and geometries.get("master_sha256")==sha)
        values=(ident,ref["lat"],ref["lon"],candidate["lat"] if linked else None,candidate["lon"] if linked else None,
                target,rec.get("union_area_ha") if linked else None,int(rec["within_tolerance"]) if linked else None,
                rec.get("sha256") if linked else None,geometries.get("run_url") if linked else None,
                STATUS if linked else "geometry_reference_pending",sha)
        connection.execute("INSERT INTO ftw_coordinate_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(cooperative_id) DO UPDATE SET reference_lat=excluded.reference_lat,reference_lon=excluded.reference_lon,candidate_lat=excluded.candidate_lat,candidate_lon=excluded.candidate_lon,target_ha=excluded.target_ha,candidate_area_ha=excluded.candidate_area_ha,within_tolerance=excluded.within_tolerance,geometry_sha256=excluded.geometry_sha256,source_url=excluded.source_url,status=excluded.status,master_sha256=excluded.master_sha256",values)
    return len(rows)
