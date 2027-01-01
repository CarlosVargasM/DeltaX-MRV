-- Working scope approved by the project owner (2026-12-26). It is not a legal boundary.
-- Derived from the canonical masters: a changed geometry needs a new approval.
BEGIN;
CREATE TABLE IF NOT EXISTS territorial_scope_approval (
 cooperative_id TEXT PRIMARY KEY,
 status TEXT NOT NULL CHECK (status='user_approved_monitoring_scope'),
 approved_on TEXT NOT NULL, geometry_sha256 TEXT NOT NULL,
 parcel_count INTEGER NOT NULL, area_ha REAL NOT NULL,
 legal_boundary_verified INTEGER NOT NULL CHECK (legal_boundary_verified=0)
);
-- Shared parcels are counted once in territorial totals.
CREATE TABLE IF NOT EXISTS territorial_scope_totals (
 id INTEGER PRIMARY KEY CHECK (id=1), parcel_records INTEGER NOT NULL, unique_parcels INTEGER NOT NULL,
 area_sum_ha REAL NOT NULL, area_without_shared_parcels_ha REAL NOT NULL, shared_parcels_rule TEXT NOT NULL
);
COMMIT;
