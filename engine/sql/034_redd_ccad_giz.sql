BEGIN;
INSERT OR IGNORE INTO regional_source_register VALUES
('CA-12','SV','REDD+ Landscape / CCAD-GIZ','Nota Técnica 06: Mapa de cobertura forestal y uso de la tierra año 2015, El Imposible-Barra de Santiago, Ahuachapán Sur','2015','https://www.researchgate.net/publication/312058052_MAPA_DE_COBERTURA_FORESTAL_Y_USO_DE_LA_TIERRA_ANO_2015_METODOLOGIA_Y_RESULTADOS_PRELIMINARES_SITIO_PILOTO_AREA_DE_CONSERVACION_EL_IMPOSIBLE_-_BARRA_DE_SANTIAGO_MICROREGION_AHUACHAPAN_SUR_El_Salvador','methodology_read','User approved methodology 2026-12-02. Institutional publication accessed via author-hosted copy; no original geodata or commercial data license verified.');
INSERT OR IGNORE INTO source_eligibility_policy VALUES
('SE-04','REDD+ Landscape / CCAD-GIZ','authorized_methodology','Explicit user approval. Use as institutional methodological reference, not proof of MARN formal adoption or authorization to redistribute original data.','2026-12-02');
INSERT OR IGNORE INTO source_access_register VALUES
('SA-08','REDD+ Landscape / CCAD-GIZ','https://www.researchgate.net/publication/312058052_MAPA_DE_COBERTURA_FORESTAL_Y_USO_DE_LA_TIERRA_ANO_2015_METODOLOGIA_Y_RESULTADOS_PRELIMINARES_SITIO_PILOTO_AREA_DE_CONSERVACION_EL_IMPOSIBLE_-_BARRA_DE_SANTIAGO_MICROREGION_AHUACHAPAN_SUR_El_Salvador','methodology_read','Apply coverage-specific signatures using existing MARN evidence; no original map download or paid access.','1','2026-12-02','Sections 2.5-2.9, pages 14-19; publication credits page 4');
CREATE TABLE IF NOT EXISTS spectral_signature_rules(code TEXT PRIMARY KEY,parameter TEXT UNIQUE NOT NULL,value TEXT NOT NULL,criterion TEXT NOT NULL);
INSERT OR IGNORE INTO spectral_signature_rules VALUES
('SIG-01','source','CA-12','Institutional source: categories and definitions pp.14-16, signature workflow p.17, thematic adjustment pp.17-19.'),
('SIG-02','reference_consistency','historical_map_overlap','Original guide selects coincident reference polygons across years; existing MARN samples do not yet demonstrate this condition. Record difference, do not claim verified ground truth.'),
('SIG-03','coverage_specific','original_reference_labels','Use distinct signatures per documented coverage label internally; final output only cultivated/noncultivated/no_data. Mixed pastures/cultivation not automatically assigned.'),
('SIG-04','features','NDVI,EVI,SAVI,NDRE,NDMI,NBR','DeltaX adaptation using previously computed valid indices; original guide uses RapidEye bands 5,3, NDVI, image segmentation and spectral signatures.'),
('SIG-05','signature_estimator','equal_polygon_mean','DeltaX experimental adaptation: one mean six-index vector per reference polygon, then mean by original coverage. Preserve range and count.'),
('SIG-06','classifier','standardized_nearest_signature','DeltaX experiment: nearest class centroid using training-only standard deviation, no probability threshold, no mandatory neighbourhood or smoothing. Not an algorithm prescribed by GIZ.'),
('SIG-07','validation','reuse_spatial_split','Preserve previous split IDs, compare on same MARN-only validation/test subsets; prior results already observed, retrospective comparison only.'),
('SIG-08','scope','PILOT-10HA_step2_only','No step 1 calculation or satellite downloads; no crop species output, no shade or infrastructure classification.'),
('SIG-09','data_status','experimental_only','Retain existing negative exclusions and missing observed support; geometric errors and source permissions unresolved. No production activation or step closure.');
COMMIT;
