"""Coordinate registry projection from the canonical masters."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
STATUS="ftw_candidate_geometry_reference_only"
APPROVED_STATUS="user_approved_monitoring_scope_not_legal_boundary"
APPROVAL="user_approved_monitoring_scope"
def linked_master_hash(master_path, geometry_hash):
    """Verify current hash or lossless v05 projection after separating non-spatial fields."""
    raw=Path(master_path).read_bytes()
    if hashlib.sha256(raw).hexdigest()==geometry_hash:
        return True
    current=json.loads(raw)
    # Additional monitoring sites do not alter the original FTW cooperative scope.
    current=[r for r in current if r.get("country")=="SV"]
    # The owner's approval changes only the status; the FTW extraction used the same rows.
    current=[{**r,"territory_status":"boundary_pending"} if r.get("territory_status")==APPROVED_STATUS else r for r in current]
    removed={"area_references","registration_references","research_evidence","locality_reference","area_basis"}
    for name in ("DeltaX-Master-Cooperatives-Backup-2026-12-12-v07.json",
                 "DeltaX-Master-Cooperatives-Backup-2026-12-12-v05.json"):
        backup=ROOT.parent/"backups"/name
        if not backup.exists():
            continue
        previous=backup.read_bytes()
        if hashlib.sha256(previous).hexdigest()!=geometry_hash:
            continue
        old=json.loads(previous)
        if any(current==[{k:v for k,v in row.items() if k not in fields} for row in old]
               for fields in (set(),removed,removed|{"reference","coordinate_references","additional_references"})):
            return True
    return False

def scope_approvals(rows,geometries):
    """Approved working scopes. A regenerated geometry is not covered by an earlier approval."""
    result=[]
    for row in rows:
        rec=geometries.get("cooperatives",{}).get(row["id"],{});approval=rec.get("scope_approval") or {}
        if (row.get("territory_status")==APPROVED_STATUS and approval.get("status")==APPROVAL
                and approval.get("geometry_sha256")==rec.get("sha256")):
            result.append((row["id"],APPROVAL,approval["approved_on"],rec["sha256"],rec["parcel_count"],rec["union_area_ha"],0))
    return result

def populate(connection,master_path,geometry_path):
    raw=Path(master_path).read_bytes()
    rows=json.loads(raw); sha=hashlib.sha256(raw).hexdigest()
    geometries=json.loads(Path(geometry_path).read_text()) if Path(geometry_path).exists() else {}
    records=geometries.get("cooperatives",{})
    connection.executescript((ROOT/"sql/023_ftw_selection.sql").read_text())
    connection.executescript((ROOT/"sql/069_territorial_scope_approval.sql").read_text(encoding="utf-8"))
    for row in rows:
        ident=row["id"];target=row.get("reported_area_ha")
        if row.get("entity_type")=="monitoring_site":
            site=geometries["additional_sites"][ident]
            register=json.loads((Path(master_path).parent.parent/"docs/territories/additional-sites.json").read_text(encoding="utf-8"))
            ref=next(x for x in register if x["id"]==ident)
            assert site["country"]==row["country"] and site["area_ha"]==target
            # Canonical master membership determines scope; retain source status.
            assert site["geometry"]["type"] in ("Polygon","MultiPolygon")
            assert ref["boundary"]==site["geometry"]
            geom_sha=hashlib.sha256(json.dumps(site["geometry"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
            values=(ident,ref["latitude"],ref["longitude"],None,None,target,None,None,geom_sha,site["source"],site["status"],sha)
            connection.execute("INSERT INTO ftw_coordinate_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(cooperative_id) DO UPDATE SET reference_lat=excluded.reference_lat,reference_lon=excluded.reference_lon,candidate_lat=excluded.candidate_lat,candidate_lon=excluded.candidate_lon,target_ha=excluded.target_ha,candidate_area_ha=excluded.candidate_area_ha,within_tolerance=excluded.within_tolerance,geometry_sha256=excluded.geometry_sha256,source_url=excluded.source_url,status=excluded.status,master_sha256=excluded.master_sha256",values)
            continue
        rec=records.get(ident,{});ref=rec.get("reference") or row.get("reference") or {}
        candidates=[x for x in row.get("coordinate_references",[]) if x.get("status")==STATUS]
        candidate=rec.get("candidate_reference")
        linked=(bool(candidate) and candidate.get("status")==STATUS
                and ("coordinate_references" not in row or (len(candidates)==1 and candidate==candidates[0]))
                and ("reference" not in row or row["reference"]==ref) and rec.get("status")=="validated"
                and rec.get("target_ha")==target and ref.get("lat") is not None and ref.get("lon") is not None
                and linked_master_hash(master_path,geometries.get("master_sha256")))
        values=(ident,ref.get("lat"),ref.get("lon"),candidate["lat"] if linked else None,candidate["lon"] if linked else None,
                target,rec.get("union_area_ha") if linked else None,int(rec["within_tolerance"]) if linked else None,
                rec.get("sha256") if linked else None,geometries.get("run_url") if linked else None,
                STATUS if linked else "geometry_reference_pending",sha)
        connection.execute("INSERT INTO ftw_coordinate_registry VALUES (?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(cooperative_id) DO UPDATE SET reference_lat=excluded.reference_lat,reference_lon=excluded.reference_lon,candidate_lat=excluded.candidate_lat,candidate_lon=excluded.candidate_lon,target_ha=excluded.target_ha,candidate_area_ha=excluded.candidate_area_ha,within_tolerance=excluded.within_tolerance,geometry_sha256=excluded.geometry_sha256,source_url=excluded.source_url,status=excluded.status,master_sha256=excluded.master_sha256",values)
    approvals=scope_approvals(rows,geometries)
    connection.execute("DELETE FROM territorial_scope_approval")
    connection.executemany("INSERT INTO territorial_scope_approval VALUES (?,?,?,?,?,?,?)",approvals)
    totals=geometries.get("scope_approval")
    connection.execute("DELETE FROM territorial_scope_totals")
    if approvals and totals:
        connection.execute("INSERT INTO territorial_scope_totals VALUES (1,?,?,?,?,?)",
            (totals["parcel_records"],totals["unique_parcels"],totals["area_sum_ha"],totals["area_without_shared_parcels_ha"],totals["shared_parcels_rule"]))
    return len(rows)
