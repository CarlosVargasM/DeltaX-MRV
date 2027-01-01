-- DeltaX vegetation stratification; reference candidates, never verified classification.
BEGIN;
CREATE TABLE IF NOT EXISTS vegetation_type_rules (code TEXT PRIMARY KEY, vegetation_type TEXT NOT NULL UNIQUE, model_family TEXT NOT NULL, criterion TEXT NOT NULL, version TEXT NOT NULL);
INSERT OR IGNORE INTO vegetation_type_rules VALUES
('VT-01','tree_cover_unspecified','woody','Canopy detected; no inference of natural forest, plantation, coffee or tree count.','1.0'),
('VT-02','natural_forest','woody','Forest origin and type require independent reference.','1.0'),
('VT-03','forest_plantation','woody','Species, age and management required.','1.0'),
('VT-04','isolated_trees','woody','Tree crowns, not individuals inferred from 10m raster.','1.0'),
('VT-05','coffee_shade','multistratum','Separate coffee and shade-tree biomass without double counting; require evidence of both strata.','1.0'),
('VT-06','coffee_sun','woody_crop','Require dated crop identity and absence of shade-tree layer.','1.0'),
('VT-07','coffee_unspecified','woody_crop','Coffee identity candidate; shade regime unresolved.','1.0'),
('VT-08','agroforestry','multistratum','Explicit component inventory and spatial support.','1.0'),
('VT-09','fruit_trees','woody_crop','Crop species and structure required.','1.0'),
('VT-10','permanent_crop','crop','Crop identity and perennial management required.','1.0'),
('VT-11','annual_crop','crop','Crop identity, sowing/harvest phase and biomass pool required.','1.0'),
('VT-12','crop_unspecified','crop','Agricultural cover does not establish crop identity or annual/perennial cycle.','1.0'),
('VT-13','shrubland','shrub','Separate shrub model.','1.0'),
('VT-14','grassland','herbaceous','Separate grass model; dry pasture is not bare soil.','1.0'),
('VT-15','rangeland_unspecified','herbaceous_or_shrub','Grass and shrubs may be combined by source.','1.0'),
('VT-16','wetland_vegetation','mixed','Distinguish mangrove, herbaceous and flooded crops.','1.0'),
('VT-17','mixed_vegetation','mixed','Retain component classes and fractional support; no dominant class shortcut.','1.0'),
('VT-18','vegetation_unresolved','unknown','No specific model permitted.','1.0'),
('VT-19','nonvegetation_candidate','unknown','No automatic biomass zero.','1.0'),
('VT-20','unavailable','unknown','Clouds, invalid observation or no reference.','1.0');
CREATE TABLE IF NOT EXISTS vegetation_reference_classes (code TEXT PRIMARY KEY, source TEXT NOT NULL, source_class INTEGER NOT NULL, vegetation_type TEXT NOT NULL REFERENCES vegetation_type_rules(vegetation_type), UNIQUE(source,source_class));
INSERT OR IGNORE INTO vegetation_reference_classes VALUES
('WC-10','WC',10,'tree_cover_unspecified'),
('WC-20','WC',20,'shrubland'),
('WC-30','WC',30,'grassland'),
('WC-40','WC',40,'crop_unspecified'),
('WC-50','WC',50,'nonvegetation_candidate'),
('WC-60','WC',60,'nonvegetation_candidate'),
('WC-70','WC',70,'nonvegetation_candidate'),
('WC-80','WC',80,'nonvegetation_candidate'),
('WC-90','WC',90,'wetland_vegetation'),
('WC-95','WC',95,'wetland_vegetation'),
('WC-100','WC',100,'vegetation_unresolved'),
('IO-1','IO',1,'nonvegetation_candidate'),
('IO-2','IO',2,'tree_cover_unspecified'),
('IO-4','IO',4,'wetland_vegetation'),
('IO-5','IO',5,'crop_unspecified'),
('IO-7','IO',7,'nonvegetation_candidate'),
('IO-8','IO',8,'nonvegetation_candidate'),
('IO-9','IO',9,'nonvegetation_candidate'),
('IO-10','IO',10,'unavailable'),
('IO-11','IO',11,'rangeland_unspecified');
CREATE TABLE IF NOT EXISTS vegetation_type_parameters (code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, criterion TEXT NOT NULL, version TEXT NOT NULL);
INSERT OR IGNORE INTO vegetation_type_parameters VALUES
('VP-01','type_required','true','Every pixel receives a type candidate or explicit unresolved state, regardless of index sign.','1.0'),
('VP-02','require_verified_type','true','Verified living biomass requires contemporaneous evidence of vegetation type, components and an applicable approved model.','1.0'),
('VP-03','worldcover_year','2021','Historic reference; not evidence of current species.','1.0'),
('VP-04','worldcover_url','https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N12W090_Map.tif','WorldCover tile for San Carlos pilot only.','1.0'),
('VP-05','io_year','2025','Annual reference; do not use as current 2026 confirmation or backdate it.','1.0'),
('VP-06','io_tile_url','https://lulctimeseries.blob.core.windows.net/lulctimeseriesv003/lc2025/16P_20250101-20260101.tif','Candidate public tile URL; verify access and metadata.','1.0'),
('VP-07','io_fallback_year','2024','Explicitly label fallback year when 2025 unavailable.','1.0'),
('VP-08','io_fallback_url','https://lulctimeseries.blob.core.windows.net/lulctimeseriesv003/lc2024/16P_20240101-20250101.tif','Candidate public fallback; verify access.','1.0'),
('VP-09','marn_ecosystem_url','https://geoserver.ambiente.gob.sv/server/rest/services/Clasificacion_por_ecosistemas_y_tipos_de_cobertura/FeatureServer/156','Public service candidate; record metadata/access; do not assume coffee identity.','1.0'),
('VP-10','marn_coffee_url','https://services9.arcgis.com/fddoXteKcs9epFNO/ArcGIS/rest/services/Cobertura_de_caf%C3%A9_en_El_Salvador/FeatureServer','Access restricted; no bypass.','1.0'),
('VP-11','grid_m','10','Sample native reference pixels; 20m types aggregate constituent 10m classes without inventing finer support.','1.0'),
('VP-12','model_status','none','No approved type-specific biomass model.','1.0'),
('VP-13','coffee_inference','explicit_evidence_only','Do not infer coffee from tree cover, altitude or evergreen signature alone.','1.0'),
('VP-14','mixed_policy','preserve_components','Preserve differing reference classes; no automatic zero or unvalidated component mass.','1.0'),
('VP-15','temporal_policy','dated_reference_only','Historical annual maps may be candidates only; no future data in historical classification.','1.0');
INSERT OR IGNORE INTO coverage_reference_sources VALUES
('CR-07','Esri Impact Observatory annual LULC','10 m','Annual tree, crop, rangeland and other cover proxy; not crop species','https://livingatlas.arcgis.com/landcover/'),
('CR-08','El Salvador MARN INB','Ground sample / mapped strata, support varies','Coffee shade and forest reference; verify access, date, spatial support','https://www.ambiente.gob.sv/servicios/inventarionacionalbosques/');
COMMIT;
