BEGIN;
INSERT OR IGNORE INTO source_access_events VALUES
('SAE-02','SA-02','2026-12-01','download_and_reader_verified','GEDI V3: 2 valid HDF5 processed, 0 in-parcel qualified footprints in limited test. ATL08 V7: 2 valid HDF5 processed, 2 preliminary in-parcel samples in 1 parcel. No biomass model validated.','https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46656672755');
UPDATE source_access_register SET status='download_verified',next_action='Expand historical search; verify shot times, version-specific flags and affected strata; renew token before 2027-01-30.',evidence_ref='https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46656672755' WHERE code='SA-02' AND status='authentication_confirmed_download_validation_pending';
COMMIT;
