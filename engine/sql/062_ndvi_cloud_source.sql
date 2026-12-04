-- Official same-scene CLDPRB as an alternative source, not s2cloudless.
-- Existing cloud distances and probability cut-off reused for this diagnostic run;
-- performance of that cut-off on Sen2Cor is not independently validated.
CREATE TABLE IF NOT EXISTS ndvi_cloud_source_rules(parameter TEXT PRIMARY KEY,value TEXT NOT NULL);
INSERT OR REPLACE INTO ndvi_cloud_source_rules VALUES
('asset','cloud'),('native_resolution_m','20'),('target_resolution_m','10'),
('source','Copernicus Sentinel-2 L2A Sen2Cor cloud probability, same STAC scene'),
('source_url','https://sentiwiki.copernicus.eu/web/s2-products'),
('probability_unit','percent'),('resampling','nearest'),
('missing_source','processing_error_no_unfiltered_fallback'),
('threshold_source','SQL002 existing filter values; alternative product not locally calibrated'),
('selection','latest_scene_passing_NDVI_and_complementary_cloud_mask');
