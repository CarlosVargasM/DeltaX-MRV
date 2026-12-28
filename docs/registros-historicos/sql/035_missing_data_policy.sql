BEGIN;
CREATE TABLE IF NOT EXISTS missing_data_policy (
 code TEXT PRIMARY KEY, parameter TEXT UNIQUE NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO missing_data_policy VALUES
('MD-01','missing_label','no_data','Ausencia comprobada de mediciones válidas: informar Sin datos.'),
('MD-02','imputation','forbidden','No inventar, estimar, sustituir ni rellenar mediciones inexistentes; valor numérico nulo, no cero.'),
('MD-03','reclassification','forbidden','No atribuir una clase sustantiva a superficie sin datos válidos.'),
('MD-04','reprocessing','no_repeat_confirmed_missing','No repetir cálculos ni investigar nuevamente una ausencia de datos comprobada. Conservar evidencia original.'),
('MD-05','continuity','nonblocking','La ausencia comprobada de datos no detiene el procesamiento ni impide el cierre de una etapa. No exime de controles independientes ni autoriza afirmar una medición verificada inexistente.'),
('MD-06','territorial_closure','100_percent','Las clases válidas y la superficie sin datos deben cuadrar al área total, sin superposición.'),
('MD-07','presentation','ha_and_percent','Informar superficies por clase y sin datos en hectáreas y porcentajes del polígono total.'),
('MD-08','processing_errors','separate','Errores de adquisición, integridad o procesamiento no son ausencia comprobada de datos; registrar y corregir según controles vigentes.');
UPDATE development_governance_requirements SET requirement='Establecer controles bloqueantes ante errores o falta de validación que pueda generar afirmaciones incorrectas. La ausencia de datos válidos ya comprobada se registra como Sin datos y no bloquea por sí sola el procesamiento o cierre de una etapa.',version='1.1',effective_date='2026-12-02',source_ref='SQL 035; aprobación expresa del usuario' WHERE code='DG-04';
UPDATE cultivation_satellite_rules SET value='no_data_only',criterion='SQL 035: ausencia comprobada de datos válidos, no bloqueante; errores y falta de modelo se informan por separado.' WHERE code='CUL-05';
COMMIT;
