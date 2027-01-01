BEGIN;
UPDATE cultivation_calibration_parameters SET value='record_difference_nonblocking_experiment',criterion='User decision 2026-12-02: reference date proximity or distance is a test variable, not a blocker for experimental calibration. Preserve unknown dates as unknown; no inference of current truth.' WHERE code='CAL-08';
INSERT OR IGNORE INTO cultivation_calibration_parameters VALUES
('CAL-13','experiment_start','2026-01-01','Same seasonal acquisition window as pilot, without requiring identical reference dates.'),
('CAL-14','experiment_end','2026-04-30','Seasonal window end.'),
('CAL-15','experiment_observations','3','Choose nearest clear scene dates to the three pinned pilot dates; actual dates recorded.'),
('CAL-16','experiment_workers','6','Concurrent independent external sample reads.'),
('CAL-17','experiment_l2','1.0','Exploratory regularization, not validated threshold.'),
('CAL-18','experiment_lower','0.2','Exploratory abstention threshold, not production.'),
('CAL-19','experiment_upper','0.8','Exploratory abstention threshold, not production.'),
('CAL-20','experiment_holdout_fraction','0.33','Spatial group holdout; report weak reference agreement, never call it independently confirmed ground truth.'),
('CAL-21','experiment_spatial_block_m','5000','Group nearby external samples together to reduce leakage.');
COMMIT;
