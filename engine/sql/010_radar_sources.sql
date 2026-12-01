-- DeltaX: source and quality controls for calibrated SAR and mapped infrastructure.
BEGIN;
INSERT OR IGNORE INTO coverage_reference_sources VALUES
('CR-05','Planetary Computer Sentinel-1 RTC','10 m grid spacing; effective radar resolution is not 10 m','Terrain-corrected VV/VH predictor; no direct biomass','https://planetarycomputer.microsoft.com/dataset/sentinel-1-rtc'),
('CR-06','NASA OPERA RTC-S1 V1','30 m posting','Terrain-corrected gamma0 SAR predictor; catalog candidates not validated observations','https://www.jpl.nasa.gov/go/opera/products/rtc-product/');
CREATE TABLE IF NOT EXISTS radar_source_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, criterion TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO radar_source_parameters VALUES
('RS-01','mpc_stac','https://planetarycomputer.microsoft.com/api/stac/v1/search','Catalog endpoint','1.0'),
('RS-02','mpc_collection','sentinel-1-rtc','Radiometric terrain corrected collection','1.0'),
('RS-03','opera_collection','OPERA_L2_RTC-S1_V1','NASA CMR collection short name','1.0'),
('RS-04','polarizations','vv,vh','Require both aligned polarizations; retain original measurements','1.0'),
('RS-05','pilot_max_age_days','30','Internal exploratory temporal window for radar pairing; not a Verra requirement','1.0'),
('RS-06','pilot_scene_limit','3','Internal pilot scene attempt limit; not an availability proof','1.0'),
('RS-07','production_quality','pending','Require layover/shadow, acquisition geometry, noise and local calibration validation before model use','1.0'),
('RS-08','measurement_role','structural_predictor','Never treat backscatter or radar index as direct biomass','1.0');
CREATE TABLE IF NOT EXISTS infrastructure_source_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, criterion TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO infrastructure_source_parameters VALUES
('IS-01','overpass_primary','https://overpass-api.de/api/interpreter','Read-only public OSM query','1.0'),
('IS-02','overpass_secondary','https://overpass.kumi.systems/api/interpreter','Read-only alternate public OSM query','1.0'),
('IS-03','osm_map','https://api.openstreetmap.org/api/0.6/map','Read-only XML map fallback','1.0'),
('IS-04','road_width_policy','no_inference','Road centerline not a measured width; no automatic zero','1.0'),
('IS-05','source_absence_policy','unknown','API failure or missing OSM geometry does not prove infrastructure absence','1.0'),
('IS-06','pilot_halo_m','1800','Internal exploratory reference region, not a production threshold','1.0');
COMMIT;
