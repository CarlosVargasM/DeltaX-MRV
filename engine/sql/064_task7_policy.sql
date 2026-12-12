-- SQL064: autorización expresa 2026-12-08, Tarea 7. No modifica fórmulas SQL001/056.
BEGIN;
CREATE TABLE IF NOT EXISTS task7_policy(parameter TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR IGNORE INTO task7_policy VALUES
('version','2026-12-08-v1'),('source','CDSE'),('collection','sentinel-2-l2a'),
('token_url','https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token'),
('catalog_url','https://sh.dataspace.copernicus.eu/catalog/v1/search'),
('process_url','https://sh.dataspace.copernicus.eu/process/v1'),
('client_id_env','COPERNICUS_CLIENT_ID'),('client_secret_env','COPERNICUS_CLIENT_SECRET'),
('registry','https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json'),('count','25'),
('geometry','circle_center_registered_gps_area_reported_ha'),('m2_per_ha','10000'),
('circle_vertices','720'),('area_tolerance_percent','0.01'),
('start_month','2025-12'),('end_month','2026-12'),('eligible_scl','4'),
('cloud_alert_percent','1'),('water_alert_percent','1'),('desert_alert_percent','1'),
('desert_policy','SCL5 is not desert; no unsupported classification'),
('negative_policy','SQL006 NEG-06 and NEG-07'),('formulas','SQL001 existing six spectral indices'),
('missing_policy','SQL035; distinguish no_data from processing_error'),
('historical_policy','no_previous_satellite_inputs_or_results'),
('fallback','forbidden'),('paid_services','forbidden'),('scene_storage','numeric_pixels_only'),
('co2_additional_calculations','forbidden'),('pilot','no_new_or_restarted_pilot'),
('scope_type','approximate_analysis_circle_not_property_boundary'),
('change_policy','explicit_user_authorization_required_new_version');
CREATE TABLE IF NOT EXISTS task7_steps(step INTEGER PRIMARY KEY,procedure TEXT NOT NULL);
INSERT OR IGNORE INTO task7_steps VALUES
(1,'Use reconciled registry coordinates and reported hectares; circles only; no polygon search or repeated investigation. Missing area remains NULL.'),
(2,'Only Copernicus CDSE; forbid Earth Search, Planetary Computer, other satellite sources, fallback and reuse of old measurements.'),
(3,'Authenticate existing secrets; Catalog API and Process API; no paid services.'),
(4,'Extract numeric reflectance, SCL, dataMask, pixel coordinates, date and product; preserve native resolution and document alignment; no full scene storage.'),
(5,'Record all 12 SCL classes; only SCL4 eligible for vegetation calculations.'),
(6,'Record valid/excluded pixels and area percentages; alerts above 1 percent for cloud, water, desert if independently identified; SQL006 negatives; no unsupported desert classification.'),
(7,'Use six existing SQL001 formulas NDVI EVI SAVI NDRE NDMI NBR unchanged; no new models or additional CO2 calculations.'),
(8,'25 cooperatives, December 2025 to December 2026 inclusive; December 2026 partial until month close.'),
(9,'Store numerical data by cooperative, month and pixel with geometry, source, date, product, resolution, quality and alerts.'),
(10,'Verify actual extraction, storage and MRV loading. No data is NULL; do not confuse failure with no data; no completion claim without real evidence.');
CREATE TABLE IF NOT EXISTS task7_bands(band TEXT PRIMARY KEY,native_m INTEGER,kind TEXT NOT NULL);
INSERT OR IGNORE INTO task7_bands VALUES
('B02',10,'reflectance'),('B04',10,'reflectance'),('B05',20,'reflectance'),('B08',10,'reflectance'),('B11',20,'reflectance'),('B12',20,'reflectance'),('SCL',20,'categorical'),('dataMask',NULL,'availability');
CREATE TABLE IF NOT EXISTS task7_scl(code INTEGER PRIMARY KEY CHECK(code BETWEEN 0 AND 11),label TEXT NOT NULL,eligible INTEGER NOT NULL CHECK(eligible=CASE WHEN code=4 THEN 1 ELSE 0 END));
INSERT OR IGNORE INTO task7_scl VALUES
(0,'Sin datos',0),(1,'Defectuoso o saturado',0),(2,'Sombra topográfica',0),(3,'Sombra de nube',0),(4,'Vegetación',1),(5,'Sin vegetación',0),(6,'Agua',0),(7,'Sin clasificar',0),(8,'Nubes medias',0),(9,'Nubes altas',0),(10,'Cirrus',0),(11,'Nieve o hielo',0);
CREATE TABLE IF NOT EXISTS task7_areas(cooperative_id TEXT PRIMARY KEY REFERENCES cooperative_registry(id),lat REAL,lon REAL,area_ha REAL,radius_m REAL,geometry_json TEXT,reference_scope TEXT,registry_sha256 TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('ready','missing_area','missing_coordinates')),CHECK(status!='ready' OR (lat IS NOT NULL AND lon IS NOT NULL AND area_ha>0 AND radius_m>0 AND geometry_json IS NOT NULL)));
CREATE TABLE IF NOT EXISTS task7_monthly(cooperative_id TEXT NOT NULL REFERENCES task7_areas(cooperative_id),month TEXT NOT NULL CHECK(month BETWEEN '2025-12' AND '2026-12'),status TEXT NOT NULL CHECK(status IN ('pending_processing','missing_area','missing_coordinates','no_data','processing_error','partial','calculated')),source TEXT NOT NULL DEFAULT 'CDSE' CHECK(source='CDSE'),product_ids_json TEXT,observation_dates_json TEXT,evidence_sha256 TEXT,summary_json TEXT,PRIMARY KEY(cooperative_id,month),CHECK(status NOT IN ('calculated','partial') OR (product_ids_json IS NOT NULL AND observation_dates_json IS NOT NULL AND evidence_sha256 IS NOT NULL AND summary_json IS NOT NULL)));
CREATE TABLE IF NOT EXISTS task7_pixels(cooperative_id TEXT NOT NULL,month TEXT NOT NULL,product_id TEXT NOT NULL,observed_at TEXT NOT NULL,source TEXT NOT NULL CHECK(source='CDSE'),resolution_m INTEGER NOT NULL CHECK(resolution_m IN(10,20)),lat REAL NOT NULL,lon REAL NOT NULL,scl INTEGER NOT NULL REFERENCES task7_scl(code),data_mask INTEGER NOT NULL CHECK(data_mask IN(0,1)),area_ha REAL NOT NULL CHECK(area_ha>0),bands_json TEXT NOT NULL,raw_indices_json TEXT,valid_indices_json TEXT,PRIMARY KEY(cooperative_id,month,product_id,resolution_m,lat,lon),FOREIGN KEY(cooperative_id,month) REFERENCES task7_monthly(cooperative_id,month));
-- Changes require a new explicitly authorized migration, not a runtime override.
CREATE TRIGGER IF NOT EXISTS task7_policy_no_update BEFORE UPDATE ON task7_policy BEGIN SELECT RAISE(ABORT,'Task 7 policy: explicit authorization and versioned migration required'); END;
CREATE TRIGGER IF NOT EXISTS task7_policy_no_delete BEFORE DELETE ON task7_policy BEGIN SELECT RAISE(ABORT,'Task 7 policy: explicit authorization and versioned migration required'); END;
COMMIT;
