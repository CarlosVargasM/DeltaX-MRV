-- Correccion operativa del filtro de NDVI; no cambia SQL056 ni NEG-06/07.
CREATE TABLE IF NOT EXISTS ndvi_correction_rules(parameter TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR REPLACE INTO ndvi_correction_rules VALUES
('eligible_scl','4'),('nonvegetated_scl','5'),('cloud_scl','8,9,10'),('shadow_scl','2,3'),('water_scl','6'),
('method','recalculate_original_DN_scale_offset_on_native_10m_grid'),
('nonvegetated_policy','exclude_candidate_not_zero_not_verified_road_or_roof'),
('comparison','adjacent_months_identical_native_support'),
('additional_cloud_policy','apply_if_present_report_if_absent'),
('historical_policy','use_existing_evidence_no_new_historical_acquisition'),
('infrastructure_policy','require_dated_authorized_polygon_evidence_no_OSM_automatic_exclusion');
