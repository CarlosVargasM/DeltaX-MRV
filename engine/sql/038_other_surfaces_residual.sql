BEGIN;
UPDATE crop_tree_output_classes SET parent_class='residual',criterion='Superficie válida no seleccionada en ninguna categoría relevante. Sin firmas, entrenamiento ni subdivisiones propios.' WHERE code='CTO-06';
UPDATE crop_tree_simplified_rules SET value='relevant_only',criterion='Evaluar las categorías relevantes. Otras superficies es residual y no requiere muestras ni firmas propias.' WHERE code='CTS-05';
INSERT OR IGNORE INTO crop_tree_simplified_rules VALUES
('CTS-07','residual','otras_superficies','Área total menos áreas identificadas menos área sin datos. Conservar el área válida no seleccionada por categoría y su clase padre del paso 2. No imputar ausencia de datos ni ocultar errores. Cero residual es válido.');
COMMIT;
