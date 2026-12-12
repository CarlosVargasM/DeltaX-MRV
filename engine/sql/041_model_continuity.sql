-- Decisión expresa del usuario 2026-12-02; estimaciones no certificadas.
BEGIN;
CREATE TABLE IF NOT EXISTS model_continuity_rules (code TEXT PRIMARY KEY, requirement TEXT NOT NULL, version TEXT NOT NULL, effective_date TEXT NOT NULL);
INSERT OR REPLACE INTO model_continuity_rules VALUES
('MOD-01','Reconocer modelos DeltaX ya desarrollados y sus pruebas, calibraciones y correcciones; registrar resultados por modelo sin confundir cobertura con biomasa.','1.0','2026-12-02'),
('MOD-02','Utilizar las versiones vigentes corregidas y sus parámetros trazables; conservar resultados históricos.','1.0','2026-12-02'),
('MOD-03','No repetir etapas terminadas sin causa técnica concreta.','1.0','2026-12-02'),
('MOD-04','No exigir modelo validado por terceros como condición para estimar biomasa, carbono o CO2.','1.0','2026-12-02'),
('MOD-05','No condicionar estimaciones a certificación externa; no presentarlas como créditos certificados.','1.0','2026-12-02'),
('MOD-06','Fuentes complementarias ausentes no bloquean otras estimaciones; no imputar mediciones inexistentes.','1.0','2026-12-02'),
('MOD-07','Mostrar estimaciones calculadas, identificando modelo, versión, fecha, unidades, parámetros, cobertura y limitaciones conocidas.','1.0','2026-12-02'),
('MOD-08','No imponer nuevas restricciones de alcance o metodológicas sin autorización expresa; conservar controles de integridad y calidad aprobados.','1.0','2026-12-02'),
('MOD-09','Distinguir existencias estimadas, cambios de existencias y créditos certificados.','1.0','2026-12-02');
UPDATE coverage_gate_parameters SET value='true', criterion='Permitir estimaciones no certificadas por defecto, con modelo y evidencia trazables; sin autorización externa adicional.',version='1.1' WHERE code='CG-07';
UPDATE coverage_gate_parameters SET criterion='Solo aplica a afirmaciones verificadas; no bloquear estimaciones no certificadas técnicamente sustentadas.',version='1.1' WHERE code='CG-06';
UPDATE coverage_gate_parameters SET criterion='Dato o insumo inexistente: null, no cero. La ausencia de certificación no impide estimar con modelo aplicable.',version='1.1' WHERE code='CG-09';
UPDATE development_governance_requirements SET requirement='Resolver necesidades técnicas dentro del alcance autorizado; no imponer nuevos requisitos metodológicos ni bloqueos sin aprobación expresa.',version='1.2',effective_date='2026-12-02',source_ref='SQL 041; decisión del usuario' WHERE code='DG-01';
UPDATE development_governance_requirements SET requirement='Mantener integridad matemática y calidad de datos; ausencia comprobada de datos no bloqueante. No exigir certificación o validación de terceros para estimaciones.',version='1.2',effective_date='2026-12-02',source_ref='SQL 041; decisión del usuario' WHERE code='DG-04';
COMMIT;
