-- FTW common cooperative selection. Original San Carlos Dos method, applied to master inputs.
BEGIN;
CREATE TABLE IF NOT EXISTS ftw_selection_parameters (
 code TEXT PRIMARY KEY, value TEXT NOT NULL, unit TEXT NOT NULL,
 source_ref TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO ftw_selection_parameters VALUES
 ('source_year','2025','year','SQL058 San Carlos candidate scope / FTW 2e','1.0'),
 ('radii_km','2,5,10,20,25,30,40,50','km','SQL058 San Carlos candidate scope','1.0'),
 ('query_limit','10000','parcels','select_parcels.py original','1.0'),
 ('relative_tolerance','0.01','fraction','select_parcels.py original','1.0'),
 ('area_target','reported_area_ha','master field','DeltaX-Master-Cooperatives.json','1.0'),
 ('reference','reference','master field','DeltaX-Master-Cooperatives.json','1.0'),
 ('selection','whole_fields_nearest_prefix_union','method','SQL058 San Carlos candidate scope','1.0'),
 ('area_method','local WGS84 LAEA union','method','select_parcels.py original','1.0');
-- Approved graduated search, supersedes only the previous radius parameter.
UPDATE ftw_selection_parameters SET value='0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1,1.25,1.5,1.75,2,2.25,2.5,2.75,3,3.25,3.5,3.75,4,4.25,4.5,4.75,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50',source_ref='Approved 76-stage radius schedule 2026-12-12',version='1.1' WHERE code='radii_km' AND version='1.0';
INSERT OR IGNORE INTO ftw_selection_parameters VALUES
 ('optimizer','bounded_subset_sum_exact_union','method','Approved combination optimization 2026-12-12','1.2'),
 ('optimizer_area_units','4000','units per target area','Deterministic DP discretization; exact geometry check','1.2'),
 ('optimizer_overlap_passes','3','passes per candidate pool','Compensate summed area vs exact union','1.2'),
 ('optimizer_shared_policy','prefer_no_previous_shared_ids','method','Evaluate excluding other previous geometries first; report remaining overlaps','1.2');
CREATE TABLE IF NOT EXISTS ftw_geometry_runs (
 run_id TEXT PRIMARY KEY, master_sha256 TEXT NOT NULL, started_at TEXT NOT NULL,
 parameters_json TEXT NOT NULL, source_commit TEXT NOT NULL, evidence_url TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ftw_geometry_results (
 run_id TEXT NOT NULL REFERENCES ftw_geometry_runs(run_id),
 cooperative_id TEXT NOT NULL, target_ha REAL, reference_lat REAL, reference_lon REAL,
 union_area_ha REAL, difference_ha REAL, within_tolerance INTEGER,
 parcel_count INTEGER NOT NULL, geometry_sha256 TEXT, status TEXT NOT NULL,
 attempts_json TEXT NOT NULL, error TEXT, PRIMARY KEY(run_id,cooperative_id)
);
CREATE TABLE IF NOT EXISTS ftw_coordinate_registry (
 cooperative_id TEXT PRIMARY KEY, reference_lat REAL NOT NULL, reference_lon REAL NOT NULL,
 candidate_lat REAL, candidate_lon REAL, target_ha REAL, candidate_area_ha REAL,
 within_tolerance INTEGER, geometry_sha256 TEXT, source_url TEXT, status TEXT NOT NULL,
 master_sha256 TEXT NOT NULL
);
COMMIT;
