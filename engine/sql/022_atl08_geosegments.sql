BEGIN;
CREATE TABLE IF NOT EXISTS atl08_read_parameters(code TEXT PRIMARY KEY,parameter TEXT NOT NULL UNIQUE,value TEXT NOT NULL,source_url TEXT NOT NULL,criterion TEXT NOT NULL);
INSERT OR IGNORE INTO atl08_read_parameters VALUES
('AT-01','native_along_track_m','20','https://nsidc.org/data/atl08/versions/7','Along-track geosegment, not square raster'),
('AT-02','parent_along_track_m','100','https://nsidc.org/data/atl08/versions/7','Parent quality attributes are not independent 20 m measurements'),
('AT-03','latitude_field','latitude_20m','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Actual geosegment center'),
('AT-04','longitude_field','longitude_20m','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Actual geosegment center'),
('AT-05','height_field','canopy/h_canopy_20m','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Relative canopy height in meters'),
('AT-06','canopy_flag_field','canopy/subset_can_flag','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','1 indicates canopy photons present'),
('AT-07','terrain_flag_field','terrain/subset_te_flag','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','1 indicates terrain photons present'),
('AT-08','photon_present','1','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Require both canopy and ground photons for preliminary candidate'),
('AT-09','layer_clear','0','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Parent likely clear; conservative internal requirement'),
('AT-10','msw_clear','0','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Parent no detected layers; conservative internal requirement'),
('AT-11','height_min_m','0','https://nsidc.org/data/atl08/versions/7','Internal numerical filter; zero height is not proof of absent biomass'),
('AT-12','height_max_exclusive_m','150','https://nsidc.org/data/atl08/versions/7','Conservative existing DeltaX numerical screen, not NASA acceptance threshold'),
('AT-13','candidate_limit','8','https://cmr.earthdata.nasa.gov/search/granules.json','Bounded pilot only; report truncation'),
('AT-14','parent_fields','delta_time,layer_flag,msw_flag,canopy/can_quality_score,terrain/te_quality_score,canopy/h_canopy_uncertainty,canopy/canopy_rh_conf,night_flag,canopy/n_ca_photons,terrain/n_te_photons','https://nsidc.org/data/documentation/atl08-data-dictionary-v07','Preserve native parent quality; no approved biomass inference'),
('AT-15','status','preliminary_only','https://nsidc.org/data/atl08/versions/7','No verification or area extrapolation; no approved height model.');
COMMIT;
