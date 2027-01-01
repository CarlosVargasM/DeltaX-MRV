BEGIN;
CREATE TABLE IF NOT EXISTS territorial_context_parameters(
 code TEXT PRIMARY KEY, feature TEXT UNIQUE NOT NULL, unit TEXT NOT NULL, source TEXT NOT NULL, url TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO territorial_context_parameters VALUES
('TC-01','elevation','m','Copernicus DEM GLO-30','https://doi.org/10.5270/esa-c5d3d65','DSM, not bare-earth elevation; native support 30 m. Polygon mean from valid native cells, not a 20 m independent measurement.'),
('TC-02','slope','degrees','Copernicus DEM GLO-30','https://registry.opendata.aws/copernicus-dem/','Slope derived from metric horizontal gradients of DSM, native support; not a class threshold.'),
('TC-03','coast_distance','m','NOAA NCEI GSHHG','https://www.ngdc.noaa.gov/mgg/shorelines/shorelines.html','Distance from polygon representative point to marine shoreline level 1 in metric CRS; record version, not a class exclusion.'),
('TC-04','water_occurrence','percent','EC JRC Global Surface Water v1.5','https://global-surface-water.appspot.com/download','1984–2024 historical frequency; original numeric raster, not RGB service. Respect source nodata and version.'),
('TC-05','water_seasonality','months','EC JRC Global Surface Water v1.5','https://global-surface-water.appspot.com/download','Historical water presence 0–12 months; record exact year; same year/layer for all reference and pilot samples.');
INSERT OR IGNORE INTO regional_source_register VALUES
('CA-13','SV','Copernicus / ESA','DEM GLO-30 DSM','2010-2015','https://doi.org/10.5270/esa-c5d3d65','catalog_verified','Verify license, obtain native numeric tiles and hash; not yet retrieved.'),
('CA-14','SV','European Commission JRC','Global Surface Water v1.5','1984-2024','https://global-surface-water.appspot.com/download','catalog_verified','Obtain numeric occurrence and annual seasonality rasters, confirm version and valid-data mask; not yet retrieved.'),
('CA-15','SV','Autoridad Salvadoreña del Agua','Zonas hidrográficas PNGIRH',NULL,'https://sihi.asa.gob.sv/server/rest/services/Zonas_hidrogr%C3%A1ficas/MapServer','catalog_verified','Three hydrographic zones; contextual contrast only, not local water presence. Verify vector access and permissions.'),
('CA-16','SV','NOAA NCEI','GSHHG shoreline','2017','https://www.ngdc.noaa.gov/mgg/shorelines/shorelines.html','catalog_verified','Official catalog; verify actual shoreline download and version, use marine shoreline only.');
INSERT OR IGNORE INTO source_access_register VALUES
('SA-09','Copernicus DEM','https://registry.opendata.aws/copernicus-dem/','catalog_verified','Acquire authorized native DSM rasters and hash; local DNS unavailable.',1,'2026-12-02','Official catalog'),
('SA-10','EC JRC GSW v1.5','https://global-surface-water.appspot.com/download','catalog_verified','Acquire numeric rasters; no noncommercial GEE; local DNS unavailable.',1,'2026-12-02','Official download documentation'),
('SA-11','ASA hydrographic zones','https://sihi.asa.gob.sv/server/rest/services/Zonas_hidrogr%C3%A1ficas/MapServer','catalog_verified','Verify service geometry and permitted use; contextual contrast.',2,'2026-12-02','Official service catalog'),
('SA-12','NOAA NCEI GSHHG','https://www.ngdc.noaa.gov/mgg/shorelines/shorelines.html','catalog_verified','Verify native marine shoreline dataset and license before use.',2,'2026-12-02','Official catalog');
INSERT OR IGNORE INTO crop_tree_simplified_rules VALUES
('CTS-08','territorial_context','optional_shared_features','All relevant classes use the same available context variables. Learn class signatures and normalization only from training polygons. No species-specific veto, no imputation, no new class thresholds. A variable missing for any required training signature is excluded globally; an unavailable pilot variable is omitted for all candidate classes. Retain spectral baseline and compare same holdouts. Polygon context is not a pixel measurement.'),
('CTS-09','context_activation','experimental_only','Do not activate a context model as operational until actual official numeric data, provenance and comparative results have been verified. No reopening of steps 1 or 2.');
COMMIT;
