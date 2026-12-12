BEGIN;
CREATE TABLE IF NOT EXISTS parallel_evidence_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO parallel_evidence_parameters VALUES
('PE-01','area_closure_tolerance_m2','0.000001','Absolute arithmetic tolerance; relative tolerance PE-02 also applies.'),
('PE-02','area_closure_relative','0.000000001','Relative arithmetic tolerance; does not establish ground classification accuracy.'),
('PE-03','coffee_shade_policy','requires_independent_dated_shade_reference','Coffee presence, spectral greenness or canopy height alone cannot establish shade regime.'),
('PE-04','infrastructure_policy','requires_dated_official_geometry','Built cover reference is not a roof or road identification; no width inferred.'),
('PE-05','marn_policy','undated_context_only','Preserve original label and contrasts; do not promote undated official cover to verified current cover.');
COMMIT;
