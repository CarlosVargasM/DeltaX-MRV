-- Registro específico de la extracción mensual autorizada; no cambia SQL056.
CREATE TABLE IF NOT EXISTS pilot10_monthly_parameters (parameter TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR REPLACE INTO pilot10_monthly_parameters VALUES
 ('pilot','PILOT-10HA'),('start_month','2025-12'),('end_month','2026-12'),
 ('source','Sentinel-2 Collection 1 L2A via existing Earth Search connection'),
 ('min_coverage','0.70'),('catalogue_limit','100'),
 ('selection','latest_scene_passing_existing_spectral_and_pixel_audit'),
 ('comparison','adjacent_calendar_months_identical_support_only'),
 ('missing_policy','SQL035'),('model','SQL056'),
 ('current_month','partial_until_calendar_end');
