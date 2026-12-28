BEGIN;
CREATE TABLE IF NOT EXISTS worldcereal_parameters (
 code TEXT PRIMARY KEY, parameter TEXT UNIQUE NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO worldcereal_parameters VALUES
('WC-RDM-01','api','https://ewoc-rdm-api.iiasa.ac.at','Official ESA WorldCereal public reference data module.'),
('WC-RDM-02','legend','https://auxdata.terrascope.be/worldcereal/legend/WorldCereal_LC_CT_legend_latest.csv','Official versioned legend; preserve retrieved bytes and hash.'),
('WC-RDM-03','external_search_bbox','[-92.3,7.0,-77.0,18.5]','Central America external calibration search only, not expansion of PILOT-10HA.'),
('WC-RDM-04','page_size','100','Use SkipCount and MaxResultCount as documented.'),
('WC-RDM-05','feature_probe_limit','20','Bounded public sample inspection per intersecting collection.'),
('WC-RDM-06','purpose','step2_binary_calibration','No individual crop type classification in step 2.'),
('WC-RDM-07','source_policy','official_origin_and_license','Public catalog alone does not establish original source or reuse rights.'),
('WC-RDM-08','date_policy','record_difference_nonblocking_experiment','Observation date retained; differences are experimental diagnostic variables.'),
('WC-RDM-09','access','public_read_only','No private uploads, no paid processing, no credentials required.'),
('WC-RDM-10','production_policy','contrast_and_training_only','No official record as input/veto to satellite inference. No model activation based on catalog metadata.');
INSERT OR IGNORE INTO source_access_register VALUES
('SA-07','ESA WorldCereal RDM','https://rdm.esa-worldcereal.org/api','public_integration_pending_probe','Read actual regional collections, legend and sample features.',1,'2026-12-02','User approved incorporation in step 2; crop identity deferred to step 3');
COMMIT;
