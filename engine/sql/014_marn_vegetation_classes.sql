BEGIN;
INSERT OR IGNORE INTO vegetation_type_rules VALUES
('VT-21','sugarcane','crop','Specific sugarcane crop model; harvest/regrowth and biomass pools must be verified.','1.3'),
('VT-22','cultivated_grassland','herbaceous','Managed pasture; distinguish living vegetation from dry/dead material.','1.3'),
('VT-23','shrub_or_herbaceous','mixed','Combined shrub/herbaceous class cannot establish a species or component fraction.','1.3'),
('VT-24','savanna','mixed','Savanna may include herbaceous and woody strata; validate component stocks.','1.3');
CREATE TABLE IF NOT EXISTS vegetation_vector_classes (
 code TEXT PRIMARY KEY, source TEXT NOT NULL, original_label TEXT NOT NULL, vegetation_type TEXT NOT NULL REFERENCES vegetation_type_rules(vegetation_type), UNIQUE(source,original_label)
);
INSERT OR IGNORE INTO vegetation_vector_classes VALUES
('MV-01','MARN','Bosque latifoliado secundario','natural_forest'),
('MV-02','MARN','Bosque de galeria','natural_forest'),
('MV-03','MARN','Bosque latifoliado perennifolio maduro','natural_forest'),
('MV-04','MARN','Bosque latifoliado caducifolio/semicaducifolio maduro','natural_forest'),
('MV-05','MARN','Cultivos anuales','annual_crop'),
('MV-06','MARN','Cultivos permanentes','permanent_crop'),
('MV-07','MARN','Caña de azucar','sugarcane'),
('MV-08','MARN','Pastos cultivados','cultivated_grassland'),
('MV-09','MARN','Pastos naturales','grassland'),
('MV-10','MARN','Vegetacion arbustiva y/o herbacea','shrub_or_herbaceous'),
('MV-11','MARN','Morrales','savanna'),
('MV-12','MARN','Cafetal (media altura)','coffee_unspecified'),
('MV-13','MARN','Cafetal (bajio)','coffee_unspecified'),
('MV-14','MARN','Tejido edificado discontinuo','vegetation_unresolved'),
('MV-15','MARN','Tejido edificado continuo','nonvegetation_candidate'),
('MV-16','MARN','Río (espejo de agua)','nonvegetation_candidate');
INSERT OR IGNORE INTO vegetation_type_parameters VALUES
('VP-26','marn_window_degrees','0.025','Bounded pilot query and cache windows; technical parameter, not regulatory standard.','1.3'),
('VP-27','marn_max_polygons','4000','Fail closed on large query; do not silently truncate.','1.3'),
('VP-28','marn_batch_size','50','Read all object IDs in bounded batches; preserve errors.','1.3'),
('VP-29','marn_reference_date','unknown','Undated reference context only; never use to certify a historical or current type.','1.3');
COMMIT;
