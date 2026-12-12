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
COMMIT;
