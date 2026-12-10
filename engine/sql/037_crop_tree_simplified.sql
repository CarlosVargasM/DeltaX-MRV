BEGIN;
UPDATE crop_tree_reference_classes SET output_class='bosques',criterion='Bosques: una sola categoría de salida, sin separar tipos forestales ni especies.' WHERE code IN ('CT3-08','CT3-09','CT3-10');
UPDATE crop_tree_reference_classes SET output_class='otros_cultivos',criterion='Referencia agrícola agrupada; no inferir cultivo o especie individual sin evidencia específica.' WHERE code IN ('CT3-05','CT3-06','CT3-07');
CREATE TABLE IF NOT EXISTS crop_tree_output_classes(code TEXT PRIMARY KEY, output_class TEXT UNIQUE NOT NULL, parent_class TEXT NOT NULL, criterion TEXT NOT NULL);
INSERT OR IGNORE INTO crop_tree_output_classes VALUES
('CTO-01','cafe','cultivated','Sin distinción de sombra hasta paso 4.'),
('CTO-02','cana_azucar','cultivated','Cultivo identificado experimentalmente.'),
('CTO-03','arroz','cultivated','Cultivo identificado experimentalmente.'),
('CTO-04','otros_cultivos','cultivated','Agrupar otras referencias agrícolas; sin inferir especies adicionales.'),
('CTO-05','bosques','noncultivated','Bosques: superficie, no conteo individual.'),
('CTO-06','otras_superficies','noncultivated','Una categoría única, sin subdivisiones.');
CREATE TABLE IF NOT EXISTS crop_tree_simplified_rules(code TEXT PRIMARY KEY, parameter TEXT UNIQUE NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL);
INSERT OR IGNORE INTO crop_tree_simplified_rules VALUES
('CTS-01','method','grouped_reference_signatures','Conservar firmas espectrales de referencia del paso 2 y agrupar únicamente las categorías de salida; no promediar firmas heterogéneas.'),
('CTS-02','parent','preserve_step2','Conservar clasificación binaria, superficie observada y sin datos del paso 2.'),
('CTS-03','validation','same_spatial_split','Evaluar de nuevo los mismos conjuntos históricos; no equivalen a validación independiente nueva.'),
('CTS-04','missing','SQL035','Sin datos no imputados ni reprocesados.'),
('CTS-05','unsupported','not_demonstrated','Categoría sin muestras: informar no evaluada; cero asignado no acredita ausencia general.'),
('CTS-06','scope','step3_only','No contar árboles, distinguir sombra ni identificar infraestructura en esta prueba.');
COMMIT;
