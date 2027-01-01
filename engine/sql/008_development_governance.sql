-- Instrucción permanente aprobada por el usuario, versión 1.0, 2026-11-30.
BEGIN;
CREATE TABLE IF NOT EXISTS development_governance_requirements (
 code TEXT PRIMARY KEY, ordinal INTEGER NOT NULL UNIQUE,
 title TEXT NOT NULL, requirement TEXT NOT NULL,
 mandatory INTEGER NOT NULL CHECK(mandatory=1),
 version TEXT NOT NULL, effective_date TEXT NOT NULL, source_ref TEXT NOT NULL
);
INSERT OR IGNORE INTO development_governance_requirements VALUES
('DG-01',1,'Autonomía técnica','resolver dependencias técnicas necesarias sin introducir restricciones, requisitos o condiciones de alcance no autorizados; conservar requisitos técnicos y legales reales, acreditados.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-02',2,'Registro SQL','incorporar todos los parámetros, estándares, fórmulas, rangos, umbrales, filtros, criterios de aceptación y exclusión, fuentes de información y procedimientos técnicos en la base de datos SQL, evitando parámetros dispersos o incorporados directamente en el código.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-03',3,'Implementación efectiva','no limitarse a documentar los procedimientos. Incorporarlos al motor de procesamiento y comprobar su funcionamiento.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-04',4,'Controles obligatorios','distinguir resultados verificados de estimaciones de investigación no comercial; bloquear únicamente resultados que no puedan calcularse válidamente o incumplan requisitos técnicos o legales acreditados, sin impedir análisis exploratorios válidos.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-05',5,'Validación','ejecutar pruebas con datos reales, comprobar los resultados individualmente y documentar las diferencias, errores y limitaciones.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-06',6,'Respaldo obligatorio','guardar todos los desarrollos, códigos, documentos, parámetros SQL, mediciones individuales, resultados de pruebas y evidencias en los tres repositorios:

   - GitHub.
   - Google Drive.
   - Biblioteca de ChatGPT.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-07',7,'Trazabilidad','mantener identificación de versiones, fechas, fuentes originales, modificaciones y resultados históricos, sin eliminar las evidencias anteriores.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-08',8,'Verificación de respaldos','comprobar que los archivos fueron efectivamente guardados y que pueden recuperarse.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-09',9,'Continuidad del desarrollo','identificar y resolver las dependencias técnicas sin esperar instrucciones adicionales del usuario, salvo cuando se requieran decisiones estratégicas, metodológicas o autorizaciones específicas.',1,'1.0','2026-11-30','AGENTS.md'),
('DG-10',10,'Criterio de finalización','ninguna actividad podrá declararse terminada mientras no esté implementada, probada, documentada, registrada en SQL cuando corresponda y respaldada en los tres repositorios.',1,'1.0','2026-11-30','AGENTS.md');
UPDATE development_governance_requirements SET requirement='resolver dependencias técnicas necesarias sin introducir restricciones, requisitos o condiciones de alcance no autorizados; conservar requisitos técnicos y legales reales, acreditados.',version='1.1',effective_date='2026-12-25' WHERE code='DG-01';
UPDATE development_governance_requirements SET requirement='distinguir resultados verificados de estimaciones de investigación no comercial; bloquear únicamente resultados que no puedan calcularse válidamente o incumplan requisitos técnicos o legales acreditados, sin impedir análisis exploratorios válidos.',version='1.1',effective_date='2026-12-25' WHERE code='DG-04';
COMMIT;
