-- Step 13 approved storage v2, applied only to a verified database copy.
-- Transaction and backup are managed by migrate_satellite_storage_v2.py.
CREATE TABLE platforms (
 id TEXT PRIMARY KEY, official_name TEXT NOT NULL, mission TEXT NOT NULL,
 platform_type TEXT NOT NULL CHECK(platform_type IN ('satellite','space_station')),
 operator TEXT, launch_date TEXT, operational_start TEXT, operational_end TEXT,
 official_url TEXT, metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE sensors (
 id TEXT PRIMARY KEY, platform_id TEXT NOT NULL REFERENCES platforms(id),
 official_code TEXT NOT NULL, official_name TEXT NOT NULL, technology TEXT NOT NULL,
 operational_start TEXT, operational_end TEXT, official_url TEXT,
 metadata_json TEXT NOT NULL DEFAULT '{}', UNIQUE(platform_id,official_code)
);
CREATE TABLE product_versions (
 id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES sources(id),
 official_code TEXT NOT NULL, version TEXT NOT NULL, processing_level TEXT,
 format TEXT, description TEXT, coverage_start TEXT, coverage_end TEXT,
 temporal_resolution TEXT, documentation_url TEXT, catalog_url TEXT, license TEXT,
 metadata_json TEXT NOT NULL DEFAULT '{}', UNIQUE(source_id,official_code,version)
);
CREATE TABLE product_sensors (
 product_version_id TEXT NOT NULL REFERENCES product_versions(id),
 sensor_id TEXT NOT NULL REFERENCES sensors(id), sensor_role TEXT NOT NULL,
 PRIMARY KEY(product_version_id,sensor_id)
);
CREATE TABLE product_variables (
 id TEXT PRIMARY KEY, product_version_id TEXT NOT NULL REFERENCES product_versions(id),
 native_code TEXT NOT NULL, native_path TEXT NOT NULL, official_name TEXT NOT NULL,
 description TEXT, variable_role TEXT NOT NULL, native_dtype TEXT NOT NULL,
 dimensions_json TEXT NOT NULL, unit TEXT, wavelength_min REAL, wavelength_max REAL,
 wavelength_center REAL, nominal_resolution REAL, scale_factor REAL, add_offset REAL,
 fill_value_json TEXT, valid_range_json TEXT, flag_definitions_json TEXT,
 attributes_json TEXT NOT NULL DEFAULT '{}', documentation_url TEXT,
 UNIQUE(product_version_id,native_path,native_code)
);
CREATE TABLE acquisitions (
 id TEXT PRIMARY KEY, product_version_id TEXT NOT NULL REFERENCES product_versions(id),
 provider_product_id TEXT NOT NULL, observed_start TEXT NOT NULL, observed_end TEXT,
 published_at TEXT, retrieved_at TEXT, orbit_number TEXT, processing_baseline TEXT,
 footprint_geojson TEXT, original_uri TEXT NOT NULL, metadata_json TEXT NOT NULL DEFAULT '{}',
 UNIQUE(product_version_id,provider_product_id)
);
CREATE TABLE acquisition_sensors (
 acquisition_id TEXT NOT NULL REFERENCES acquisitions(id), sensor_id TEXT NOT NULL REFERENCES sensors(id),
 role TEXT NOT NULL, PRIMARY KEY(acquisition_id,sensor_id)
);
CREATE TABLE acquisition_assets (
 id TEXT PRIMARY KEY, acquisition_id TEXT NOT NULL REFERENCES acquisitions(id),
 original_filename TEXT NOT NULL, original_uri TEXT NOT NULL, format TEXT,
 asset_role TEXT NOT NULL, byte_count INTEGER CHECK(byte_count IS NULL OR byte_count>=0),
 source_checksum TEXT, metadata_uri TEXT, attributes_json TEXT NOT NULL DEFAULT '{}',
 manifest_json TEXT NOT NULL DEFAULT '{}', UNIQUE(acquisition_id,original_uri)
);
CREATE TABLE spatial_supports (
 id TEXT PRIMARY KEY, acquisition_id TEXT NOT NULL REFERENCES acquisitions(id),
 support_type TEXT NOT NULL, native_grid_id TEXT, crs TEXT, transform_json TEXT,
 dimensions_json TEXT NOT NULL DEFAULT '[]', resolution_x REAL, resolution_y REAL,
 geometry_geojson TEXT, coordinate_reference_json TEXT, native_index_json TEXT
);
CREATE TABLE ingestion_runs (
 id TEXT PRIMARY KEY, started_at TEXT NOT NULL, finished_at TEXT, software_version TEXT NOT NULL,
 configuration_hash TEXT NOT NULL, status TEXT NOT NULL, expected_manifest_uri TEXT,
 actual_manifest_uri TEXT, metrics_json TEXT NOT NULL DEFAULT '{}', error_log_uri TEXT
);
CREATE TABLE satellite_observations_v2 (
 id TEXT PRIMARY KEY, territory_id TEXT REFERENCES territories(id),
 source_id TEXT NOT NULL REFERENCES sources(id), indicator TEXT NOT NULL,
 observed_at TEXT NOT NULL, retrieved_at TEXT NOT NULL, value REAL, unit TEXT NOT NULL,
 missing_reason TEXT, spatial_support TEXT NOT NULL, geometry_geojson TEXT,
 resolution_m REAL CHECK(resolution_m IS NULL OR resolution_m>0),
 uncertainty REAL CHECK(uncertainty IS NULL OR uncertainty>=0), quality TEXT NOT NULL,
 provenance_json TEXT NOT NULL,
 variable_id TEXT REFERENCES product_variables(id), acquisition_id TEXT REFERENCES acquisitions(id),
 asset_id TEXT REFERENCES acquisition_assets(id), support_id TEXT REFERENCES spatial_supports(id),
 storage_kind TEXT NOT NULL DEFAULT 'legacy' CHECK(storage_kind IN ('legacy','scalar','vector','matrix','block','missing')),
 native_dtype TEXT, shape_json TEXT, source_selection_json TEXT, data_uri TEXT, data_path TEXT,
 payload_blob BLOB, payload_sha256 TEXT, element_count INTEGER CHECK(element_count IS NULL OR element_count>=0),
 byte_count INTEGER CHECK(byte_count IS NULL OR byte_count>=0), encoding_json TEXT,
 ingestion_run_id TEXT REFERENCES ingestion_runs(id),
 CHECK(
  (storage_kind='legacy' AND territory_id IS NOT NULL AND (value IS NOT NULL OR missing_reason IS NOT NULL))
  OR
  (storage_kind='missing' AND variable_id IS NOT NULL AND acquisition_id IS NOT NULL AND asset_id IS NOT NULL
   AND support_id IS NOT NULL AND source_selection_json IS NOT NULL AND ingestion_run_id IS NOT NULL
   AND missing_reason IS NOT NULL AND value IS NULL AND payload_blob IS NULL AND data_uri IS NULL)
  OR
  (storage_kind IN ('scalar','vector','matrix','block') AND variable_id IS NOT NULL AND acquisition_id IS NOT NULL
   AND asset_id IS NOT NULL AND support_id IS NOT NULL AND ingestion_run_id IS NOT NULL
   AND native_dtype IS NOT NULL AND shape_json IS NOT NULL AND source_selection_json IS NOT NULL
   AND encoding_json IS NOT NULL AND element_count IS NOT NULL AND byte_count IS NOT NULL
   AND element_count>0 AND byte_count>0
   AND payload_sha256 IS NOT NULL AND length(payload_sha256)=64 AND payload_sha256 NOT GLOB '*[^0-9a-f]*'
   AND ((payload_blob IS NOT NULL AND data_uri IS NULL AND data_path IS NULL AND length(payload_blob)=byte_count)
     OR (payload_blob IS NULL AND data_uri IS NOT NULL AND data_path IS NOT NULL)))
 )
);
INSERT INTO satellite_observations_v2 (
 id,territory_id,source_id,indicator,observed_at,retrieved_at,value,unit,missing_reason,
 spatial_support,geometry_geojson,resolution_m,uncertainty,quality,provenance_json
) SELECT id,territory_id,source_id,indicator,observed_at,retrieved_at,value,unit,missing_reason,
 spatial_support,geometry_geojson,resolution_m,uncertainty,quality,provenance_json FROM satellite_observations;
DROP TABLE satellite_observations;
ALTER TABLE satellite_observations_v2 RENAME TO satellite_observations;
CREATE INDEX idx_satellite_observations_lookup ON satellite_observations(territory_id,indicator,observed_at);
CREATE INDEX idx_satellite_v2_variable_time ON satellite_observations(variable_id,observed_at);
CREATE UNIQUE INDEX idx_satellite_v2_native_identity ON satellite_observations(
 acquisition_id,asset_id,variable_id,support_id,source_selection_json
) WHERE storage_kind <> 'legacy';
CREATE TABLE satellite_observation_territories (
 observation_id TEXT NOT NULL REFERENCES satellite_observations(id),
 territory_id TEXT NOT NULL REFERENCES territories(id), geometry_hash TEXT NOT NULL,
 selection_json TEXT NOT NULL, intersection_method TEXT NOT NULL,
 PRIMARY KEY(observation_id,territory_id,geometry_hash)
);
CREATE INDEX idx_satellite_v2_territory ON satellite_observation_territories(territory_id,observation_id);
CREATE TRIGGER satellite_v2_validate_insert BEFORE INSERT ON satellite_observations
WHEN NEW.storage_kind <> 'legacy'
BEGIN
 SELECT CASE WHEN NOT EXISTS(
  SELECT 1 FROM acquisitions a JOIN product_versions p ON p.id=a.product_version_id
  JOIN product_variables v ON v.product_version_id=p.id
  JOIN acquisition_assets f ON f.acquisition_id=a.id
  JOIN spatial_supports s ON s.acquisition_id=a.id
  WHERE a.id=NEW.acquisition_id AND v.id=NEW.variable_id AND f.id=NEW.asset_id
    AND s.id=NEW.support_id AND p.source_id=NEW.source_id
 ) THEN RAISE(ABORT,'inconsistent satellite provenance') END;
END;
CREATE TRIGGER satellite_v2_immutable BEFORE UPDATE ON satellite_observations
WHEN OLD.storage_kind <> 'legacy' OR NEW.storage_kind <> 'legacy'
BEGIN SELECT RAISE(ABORT,'version native observations, do not overwrite'); END;
-- Platform seeds are the authorized scope, not claims of data availability.
INSERT INTO platforms(id,official_name,mission,platform_type) VALUES
 ('S2A','Sentinel-2A','Sentinel-2','satellite'),('S2B','Sentinel-2B','Sentinel-2','satellite'),('S2C','Sentinel-2C','Sentinel-2','satellite'),
 ('S1A','Sentinel-1A','Sentinel-1','satellite'),('S1B','Sentinel-1B','Sentinel-1','satellite'),('S1C','Sentinel-1C','Sentinel-1','satellite'),
 ('L7','Landsat 7','Landsat','satellite'),('L8','Landsat 8','Landsat','satellite'),('L9','Landsat 9','Landsat','satellite'),
 ('TERRA','Terra','EOS','satellite'),('AQUA','Aqua','EOS','satellite'),('SNPP','Suomi NPP','JPSS','satellite'),
 ('NOAA20','NOAA-20','JPSS','satellite'),('NOAA21','NOAA-21','JPSS','satellite'),
 ('ICESAT2','ICESat-2','ICESat-2','satellite'),('S5P','Sentinel-5P','Sentinel-5P','satellite'),
 ('SMAP','SMAP','SMAP','satellite'),('GPM','GPM Core Observatory','GPM','satellite'),
 ('GRACEFO1','GRACE-FO 1','GRACE-FO','satellite'),('GRACEFO2','GRACE-FO 2','GRACE-FO','satellite'),
 ('OCO2','OCO-2','OCO-2','satellite'),('ISS','International Space Station','ISS','space_station');
INSERT INTO sensors(id,platform_id,official_code,official_name,technology) VALUES
 ('ISS-GEDI','ISS','GEDI','Global Ecosystem Dynamics Investigation','lidar'),
 ('ISS-ECOSTRESS','ISS','ECOSTRESS','ECOSTRESS','thermal'),
 ('ISS-OCO3','ISS','OCO-3','Orbiting Carbon Observatory 3','atmospheric');

-- Approved Sentinel-2 acquisition allowlist, 2026-12-13. Not an assertion of historical availability.
-- 503 is the maximum logical count across approved groups, not the number of independent measurements or columns.
-- Excluded: MSK_DETFOO, independent radiometric calibration acquisition, external auxiliary sources.
CREATE VIEW sentinel2_authorized_variables AS
WITH approved(code,variable_group,l1c,l2a,nominal_resolution_m,max_components,source_file) AS (VALUES
 ('B01','spectral',1,1,60,1,'IMG_DATA'),
 ('B02','spectral',1,1,10,1,'IMG_DATA'),
 ('B03','spectral',1,1,10,1,'IMG_DATA'),
 ('B04','spectral',1,1,10,1,'IMG_DATA'),
 ('B05','spectral',1,1,20,1,'IMG_DATA'),
 ('B06','spectral',1,1,20,1,'IMG_DATA'),
 ('B07','spectral',1,1,20,1,'IMG_DATA'),
 ('B08','spectral',1,1,10,1,'IMG_DATA'),
 ('B8A','spectral',1,1,20,1,'IMG_DATA'),
 ('B09','spectral',1,1,60,1,'IMG_DATA'),
 ('B10','spectral',1,0,60,1,'IMG_DATA'),
 ('B11','spectral',1,1,20,1,'IMG_DATA'),
 ('B12','spectral',1,1,20,1,'IMG_DATA'),
 ('AOT','derived',0,1,20,1,'IMG_DATA'),
 ('WVP','derived',0,1,20,1,'IMG_DATA'),
 ('SCL','derived',0,1,20,1,'IMG_DATA'),
 ('CLDPRB','derived',0,1,20,1,'QI_DATA'),
 ('SNWPRB','derived',0,1,20,1,'QI_DATA'),
 ('ANC_LOST','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('ANC_DEG','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('MSI_LOST','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('MSI_DEG','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('QT_DEFECTIVE','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('QT_NODATA','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('QT_PARTIALLY_CORRECTED','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('QT_SATURATED','instrument_quality',1,1,NULL,13,'MSK_QUALIT'),
 ('OPAQUE','classification',1,1,NULL,1,'MSK_CLASSI'),
 ('CIRRUS','classification',1,1,NULL,1,'MSK_CLASSI'),
 ('SNOW_ICE','classification',1,1,NULL,1,'MSK_CLASSI'),
 ('SUN_ZENITH','angle_grid',1,1,5000,1,'MTD_TL.xml'),
 ('SUN_AZIMUTH','angle_grid',1,1,5000,1,'MTD_TL.xml'),
 ('VIEW_ZENITH','angle_grid',1,1,5000,156,'MTD_TL.xml'),
 ('VIEW_AZIMUTH','angle_grid',1,1,5000,156,'MTD_TL.xml'),
 ('MEAN_SUN_ZENITH','angle_mean',1,1,NULL,1,'MTD_TL.xml'),
 ('MEAN_SUN_AZIMUTH','angle_mean',1,1,NULL,1,'MTD_TL.xml'),
 ('MEAN_VIEW_ZENITH','angle_mean',1,1,NULL,13,'MTD_TL.xml'),
 ('MEAN_VIEW_AZIMUTH','angle_mean',1,1,NULL,13,'MTD_TL.xml'),
 ('CLOUDY_PIXEL_PERCENTAGE','tile_metadata',1,1,NULL,1,'MTD_TL.xml'),
 ('CLOUDY_PIXEL_OVER_LAND_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('NODATA_PIXEL_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('SATURATED_DEFECTIVE_PIXEL_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('DARK_FEATURES_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('CLOUD_SHADOW_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('VEGETATION_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('NOT_VEGETATED_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('WATER_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('UNCLASSIFIED_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('MEDIUM_PROBA_CLOUDS_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('HIGH_PROBA_CLOUDS_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('THIN_CIRRUS_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('SNOW_ICE_PERCENTAGE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('AOT_RETRIEVAL_METHOD','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('GRANULE_MEAN_AOT','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('GRANULE_MEAN_WV','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('OZONE_SOURCE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('OZONE_VALUE','tile_metadata',0,1,NULL,1,'MTD_TL.xml'),
 ('TCO3','ecmwf',1,1,NULL,1,'AUX_ECMWFT'),
 ('TCWV','ecmwf',1,1,NULL,1,'AUX_ECMWFT'),
 ('MSL','ecmwf',1,1,NULL,1,'AUX_ECMWFT'),
 ('10U','ecmwf',1,1,NULL,1,'AUX_ECMWFT'),
 ('10V','ecmwf',1,1,NULL,1,'AUX_ECMWFT'),
 ('RH','ecmwf',1,1,NULL,1,'AUX_ECMWFT'),
 ('aod550','cams',1,1,NULL,1,'AUX_CAMS'),
 ('z','cams',1,1,NULL,1,'AUX_CAMS'),
 ('bcaod550','cams',1,1,NULL,1,'AUX_CAMS'),
 ('duaod550','cams',1,1,NULL,1,'AUX_CAMS'),
 ('omaod550','cams',1,1,NULL,1,'AUX_CAMS'),
 ('ssaod550','cams',1,1,NULL,1,'AUX_CAMS'),
 ('suaod550','cams',1,1,NULL,1,'AUX_CAMS'),
 ('aod469','cams',1,1,NULL,1,'AUX_CAMS'),
 ('aod670','cams',1,1,NULL,1,'AUX_CAMS'),
 ('aod865','cams',1,1,NULL,1,'AUX_CAMS'),
 ('aod1240','cams',1,1,NULL,1,'AUX_CAMS')
) SELECT * FROM approved;
