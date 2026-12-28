BEGIN;
UPDATE cultivation_satellite_rules SET value='binary_0.5',criterion='User approved 2026-12-02: classify valid evidence by winning binary class; no abstention based on probability.' WHERE code='CUL-10';
UPDATE cultivation_satellite_rules SET value='no_data_only',criterion='No valid joint measurements is missing data; model or processing failures must be reported as errors, not uncertainty.' WHERE code='CUL-05';
UPDATE cultivation_satellite_rules SET value='postclassification_only',criterion='Neighbour information not a precondition; evaluate 5x5 majority independently.' WHERE code='CUL-08';
UPDATE cultivation_satellite_rules SET value='available_valid_dates',criterion='Use actual available joint observations; no arbitrary minimum date count in corrected binary experiment.' WHERE code='CUL-09';
UPDATE cultivation_calibration_parameters SET value='0.5',criterion='Binary decision at 0.5; historical experimental evidence remains unchanged.' WHERE code IN ('CAL-18','CAL-19');
CREATE TABLE IF NOT EXISTS cultivation_binary_parameters(code TEXT PRIMARY KEY,parameter TEXT UNIQUE NOT NULL,value TEXT NOT NULL,criterion TEXT NOT NULL);
INSERT OR IGNORE INTO cultivation_binary_parameters VALUES
('BIN-01','decision_probability','0.5','ESA WorldCereal binary class decision. Tie assigned cultivated as explicitly approved.'),
('BIN-02','confidence_scale','0_100','Model margin only, not a classification exclusion or uncertainty variable.'),
('BIN-03','majority_window','5','ESA WorldCereal 5x5 postclassification candidate; evaluate before adoption.'),
('BIN-04','protect_margin','85','ESA WorldCereal candidate protection of high-confidence temporary cropland; test transfer, never gate valid data.'),
('BIN-05','split','[0.7,0.2,0.1]','Training, validation and test target proportions; spatial blocks and both classes, disclose actual proportions.'),
('BIN-06','accuracy_reference','[0.85,0.95]','USDA observed major crop accuracy, comparative only.'),
('BIN-07','evaluation_interval','0.95','Statistical validation only; do not imply representative population inference from convenience samples.'),
('BIN-08','cultivated_definition','temporary_and_permanent','FAO cultivated land includes permanent and temporary crops, no species identification.'),
('BIN-09','validation','independent_spatial_holdout','CEOS independent reference and class metrics; historical labels not current field truth.'),
('BIN-10','support','intersection_by_date_union_across_dates','Area-weighted six valid native indices, reproject footprints, count measured support once, no invented data.'),
('BIN-11','features','six_means','Use six area-weighted indicator means across available valid dates; no neighbour prerequisite.'),
('BIN-12','filter_adoption','strict_validation_improvement','5x5 optional comparison; retain original if no improvement on validation polygons, test kept separate.');
COMMIT;
