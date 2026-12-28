-- User-approved expansion, independent from PILOT-10HA.
CREATE TABLE IF NOT EXISTS san_carlos_candidate_scope (parameter TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR REPLACE INTO san_carlos_candidate_scope VALUES
 ('scope','SAN-CARLOS-DOS-FTW-CANDIDATES'),('target_area_ha','694.4'),
 ('latitude','13.771750'),('longitude','-88.198333'),('year','2025'),
 ('radii_km','2,5,10,20,25,30,40,50'),('selection','whole_fields_nearest_prefix_union'),
 ('source','FTW 2e'),('ownership','unverified'),('start_month','2025-12'),('end_month','2026-12'),
 ('model','SQL056 v2'),('baseline','247 previously selected candidate parcels'),
 ('scope_type','exploratory_candidate_agricultural_fields_not_cooperative_boundary');
