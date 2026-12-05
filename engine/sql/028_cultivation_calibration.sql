BEGIN;
CREATE TABLE IF NOT EXISTS cultivation_calibration_parameters (
 code TEXT PRIMARY KEY, parameter TEXT UNIQUE NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO cultivation_calibration_parameters VALUES
('CAL-01','external_authorized','true','User authorized external calibration samples on 2026-12-02; production AOI remains PILOT-10HA.'),
('CAL-02','marn_root','https://geoserver.ambiente.gob.sv/server/rest/services','Official MARN read-only REST service.'),
('CAL-03','marn_candidate_services','ClasifUsosSueloOTIlopango_Dic2025,Mapa_de_coberturas_y_uso_de_suelo_2016,Parcelas_Lempa___Cafe','Official layers; observation date, source lineage and rights must be checked before use.'),
('CAL-04','rdm_catalog','https://ewoc-rdm-api.iiasa.ac.at/collections','ESA WorldCereal catalog discovery only; verify original provider and commercial reuse conditions.'),
('CAL-05','samples_per_label','6','Initial sample target per explicit label, distinct polygons, not a validation sufficiency threshold.'),
('CAL-06','sample_half_side_m','60','Small square entirely inside the mapped reference polygon; avoid mixed edges.'),
('CAL-07','validation_policy','spatial_and_source_holdout','Independent validation must not share training polygons or use the same mapped reference as ground truth.'),
('CAL-08','date_policy','contemporaneous','Match satellite features to observation dates; publication dates are not observation dates.'),
('CAL-09','model_activation','draft_until_validated','No model approval on a catalog hit, historical proxy or in-sample accuracy.'),
('CAL-10','permitted_use','documented','Official origin and permission must be demonstrated before operational training.'),
('CAL-11','selection_seed','20261202','Deterministic reference feature selection; external areas not included in pilot totals.'),
('CAL-12','candidate_labels','{"cultivated":["cafetal (estricta altura)","cafetal (media altura)","cafetal (bajio)","cafetal","cafe","cultivos anuales","cultivos permanentes","caña de azucar","pastos cultivados","cultivos perennes (café)","cafe bajo sombra","cafe sin sombra","granos básicos","hortalizas","cultivos frutales","arroz, agricultura bajo riego","cultivo de coco"],"noncultivated":["bosque de coniferas","bosque latifoliado secundario","bosque latifoliado perennifolio maduro","bosque latifoliado caducifolio/semicaducifolio maduro","bosque de galeria","bosque natural","pastos naturales","bosque latifoliado","bosque salado (mangle)"]}','Exact official labels only, normalized accents/case; no assumptions from ambiguous classes.');
COMMIT;
