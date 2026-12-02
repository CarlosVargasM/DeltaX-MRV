BEGIN;
INSERT OR IGNORE INTO worldcereal_parameters VALUES
('WC-RDM-11','experiment_collection','2021_glo_ewocval_poly_111','ESA WorldCereal commissioned validation dataset, IIASA, CC BY per collection metadata, DOI 10.5281/zenodo.7825628.'),
('WC-RDM-12','experiment_extract_flag','1','Use extraction-enabled samples in initial experiment; record exclusions.'),
('WC-RDM-13','experiment_class','temporary_crops','Map only explicit cultivated class, not species outputs. Tree cover alone is ambiguous.'),
('WC-RDM-14','holdout_policy','fixed_marn_and_external_blocks','Reuse pinned MARN features and original holdout; separate new samples by spatial block; compare baseline and augmented models on same holdouts.'),
('WC-RDM-15','experiment_approval','draft_only','No approval or current truth claim from historical references.');
COMMIT;
