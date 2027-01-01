BEGIN;
CREATE TABLE IF NOT EXISTS cultivation_satellite_rules (
 code TEXT PRIMARY KEY, parameter TEXT UNIQUE NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO cultivation_satellite_rules VALUES
('CUL-01','primary_source','satellite_only','Six operational indices, temporal and spatial features; reference data cannot alter inference.'),
('CUL-02','reference_role','contrast_only','Official sources are optional independent comparisons, not a prerequisite for detecting crops.'),
('CUL-03','missing_reference','no_effect','Absence or missing official records does not imply noncultivated land.'),
('CUL-04','discrepancy_policy','record_only','Record differences without changing satellite classification.'),
('CUL-05','insufficient_evidence','undetermined','Missing/ambiguous data or no approved calibrated model leaves the pixel undetermined.'),
('CUL-06','closure','100_percent','Cultivated + noncultivated + undetermined reconcile to AOI with no overlap.'),
('CUL-07','grid_m','20','Joint feature support is the coarsest native index grid; no fabricated 10m detail.'),
('CUL-08','spatial_radius_cells','1','Local NDVI texture feature; not a crop decision threshold.'),
('CUL-09','min_feature_observations','3','Minimum samples to extract a temporal feature vector, not sufficient evidence of cultivation.'),
('CUL-10','model_policy','validated_only','Only calibrated models approved for the AOI/date scope may assign crop classes; no default thresholds.'),
('CUL-11','negative_policy','exclude','Use operational arrays only; reject negatives, never zero-fill.');
CREATE TABLE IF NOT EXISTS cultivation_satellite_models (
 code TEXT PRIMARY KEY, status TEXT NOT NULL CHECK(status IN ('draft','approved','retired')),
 version TEXT NOT NULL, scope_code TEXT NOT NULL, valid_from TEXT NOT NULL, valid_to TEXT NOT NULL,
 min_observations INTEGER NOT NULL CHECK(min_observations>=3), min_span_days INTEGER NOT NULL CHECK(min_span_days>0),
 features_json TEXT NOT NULL, coefficients_json TEXT NOT NULL, intercept REAL NOT NULL,
 lower_probability REAL NOT NULL CHECK(lower_probability>=0 AND lower_probability<0.5),
 upper_probability REAL NOT NULL CHECK(upper_probability>0.5 AND upper_probability<=1),
 calibration_evidence TEXT NOT NULL, independent_validation_evidence TEXT NOT NULL
);
-- Deliberately no approved model: no arbitrary agronomic thresholds or invented validation.
COMMIT;
