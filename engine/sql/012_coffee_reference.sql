BEGIN;
INSERT OR IGNORE INTO vegetation_type_parameters VALUES
('VP-16','io_stac_collection','io-lulc-annual-v02','Use official catalog discovery if direct tile path unavailable; preserve acquisition year.','1.1'),
('VP-17','io_stac_url','https://planetarycomputer.microsoft.com/api/stac/v1/search','Public catalog; signed data href may be needed, never persist token.','1.1'),
('VP-18','coffee_gee_asset','projects/forestdatapartnership/assets/coffee/model_2026a','10m annual coffee probability 2018/2020/2022/2024, not species confirmation or shade regime.','1.1'),
('VP-19','coffee_gcs_bucket','gs://earth-engine-public-requester-pays/forestdatapartnership/2026a/coffee/','Requester pays; do not incur costs without explicit authorization.','1.1'),
('VP-20','coffee_probability_policy','no_approved_threshold','Keep raw probability and year; no automatic coffee classification or absence; local validation required.','1.1'),
('VP-21','marn_query_policy','polygon_intersection_reference_only','Preserve original labels, source date and geometry; undated polygons are reference hints, not current ground truth.','1.1');
INSERT OR IGNORE INTO coverage_reference_sources VALUES
('CR-09','Forest Data Partnership Coffee Probability 2026a','10 m','Coffee probability for 2018, 2020, 2022, 2024; CC BY 4.0; Produced by Google for the Forest Data Partnership; access not confirmed','https://developers.google.com/earth-engine/datasets/catalog/projects_forestdatapartnership_assets_coffee_model_2026a'),
('CR-10','MARN Clasificacion por ecosistemas y tipos de cobertura','Vector polygons; scale/date to verify','Official ecosystem classes; reference only until lineage and accuracy established','https://geoserver.ambiente.gob.sv/server/rest/services/Clasificacion_por_ecosistemas_y_tipos_de_cobertura/FeatureServer/156');
COMMIT;
