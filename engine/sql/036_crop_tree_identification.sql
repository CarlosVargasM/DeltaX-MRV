BEGIN;
CREATE TABLE IF NOT EXISTS crop_tree_reference_classes(code TEXT PRIMARY KEY,original_label TEXT UNIQUE NOT NULL,output_class TEXT NOT NULL,criterion TEXT NOT NULL);
INSERT OR IGNORE INTO crop_tree_reference_classes VALUES
('CT3-01','Arroz, agricultura bajo riego','arroz','MARN reference, not all cereals.'),
('CT3-02','Cafe bajo sombra','cafe','Merge coffee labels; shade reserved for step 4.'),
('CT3-03','Cafe sin sombra','cafe','Merge coffee labels; shade reserved for step 4.'),
('CT3-04','Caña de azúcar','cana_azucar','MARN reference.'),
('CT3-05','Cultivo de coco','coco','MARN reference.'),
('CT3-06','Cultivos frutales','frutales_no_especificados','No unsupported species assignment.'),
('CT3-07','Hortalizas','hortalizas_no_especificadas','No unsupported species assignment.'),
('CT3-08','Bosque de coniferas','bosque_coniferas','Tree cover group; not individual tree count.'),
('CT3-09','Bosque latifoliado','bosque_latifoliado','Tree cover group; not individual species.'),
('CT3-10','Bosque salado (mangle)','manglar','MARN reference; no specific mangrove species.');
COMMIT;
