-- NASA Earthdata authentication checked 2026-12-01; no credential material.
BEGIN;
CREATE TABLE IF NOT EXISTS source_access_events (
 code TEXT PRIMARY KEY, source_code TEXT NOT NULL REFERENCES source_access_register(code),
 event_date TEXT NOT NULL, status TEXT NOT NULL, detail TEXT NOT NULL, evidence_ref TEXT NOT NULL
);
INSERT OR IGNORE INTO source_access_events VALUES
('SAE-01','SA-02','2026-12-01','authentication_confirmed','Token accepted by earthaccess; ATL08 limited query yielded no candidates; GEDI HDF5 reached extraction but reader failed.','https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46656285571');
UPDATE source_access_register SET status='authentication_confirmed_download_validation_pending', next_action='Validate actual HDF5 extraction and version-specific quality; renew token before 2027-01-30.', evidence_ref='https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46656285571' WHERE code='SA-02' AND status='pending';
CREATE TABLE IF NOT EXISTS lidar_quality_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, source_ref TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO lidar_quality_parameters VALUES
('LQ-01','gedi_v3_quality_field','l4a_quality_flag_rel3','https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html','Version 3 quality flag; do not use legacy field.'),
('LQ-02','gedi_quality_valid','1','https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html','Valid model applicability flag.'),
('LQ-03','gedi_degrade_valid','0','https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html','Conservative pilot filter, not universal NASA rule.'),
('LQ-04','gedi_limit_valid','0','https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html','Predictor and response within training bounds.'),
('LQ-05','gedi_v3_blocked_strata','EBT_SA,DBT_SA','https://forum.earthdata.nasa.gov/viewtopic.php?t=8261','Uncorrected affected strata blocked; preserve raw observation and exclusion reason.'),
('LQ-06','token_expiry_date','2027-01-30','User-confirmed Earthdata token creation screen','Non-secret date only; rotate securely before expiry.');
COMMIT;
