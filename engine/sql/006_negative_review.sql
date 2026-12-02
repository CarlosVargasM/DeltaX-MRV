-- DeltaX MRV: procedimiento de revisión de indicadores negativos.
BEGIN;
CREATE TABLE IF NOT EXISTS negative_review_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL, operator TEXT NOT NULL,
 value REAL NOT NULL, unit TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO negative_review_parameters VALUES
('NEG-01','negative_trigger','<',0,'index','1.0'),
('NEG-02','normalized_range_min','>=',-1,'index','1.0'),
('NEG-03','normalized_range_max','<=',1,'index','1.0'),
('NEG-04','denominator_min','>',0.000001,'reflectance','1.0'),
('NEG-05','recalculation_tolerance','<=',0.000001,'index','1.0'),
('NEG-06','negative_alert_percent','>',1.0,'percent','1.1'),
('NEG-07','calculation_minimum','>=',0,'index','1.2');
CREATE TABLE IF NOT EXISTS negative_review_procedures (
 code TEXT PRIMARY KEY, step INTEGER NOT NULL UNIQUE, title TEXT NOT NULL,
 procedure TEXT NOT NULL, evidence TEXT NOT NULL, implementation TEXT NOT NULL
);
INSERT OR IGNORE INTO negative_review_procedures VALUES
('NR-01',1,'Verificar bandas originales','Comprobar escena y fecha, identidad de bandas, DN, NoData, escala, offset, saturación, georreferenciación, alineación y resolución nativa.','Metadatos STAC y raster, coordenadas, DN y reflectancias por píxel','partial'),
('NR-02',2,'Recalcular fórmula','Recalcular con reflectancia física y verificar denominador, rango matemático o de referencia y diferencia con cálculo original. No recortar ni sustituir por cero.','Fórmula, entradas, resultado independiente y diferencia','partial'),
('NR-03',3,'Identificar cobertura','Contrastar SCL, cobertura de suelo y evidencia independiente; SCL 4/5 no prueba por sí solo el tipo de superficie.','Clase, fecha, fuente, evidencia espacial','pending_external_evidence'),
('NR-04',4,'Aplicar filtros pertinentes','Evaluar agua, suelo desnudo, construcciones, incendios, nieve, sombras, vegetación seca y píxeles mixtos. Revisar nube residual. No excluir únicamente por el signo.','Valores diagnósticos, máscaras, reglas versionadas y validación','pending_external_evidence'),
('NR-05',5,'Comparar fechas anteriores','Comparar píxeles y resolución equivalentes con fechas previas de calidad suficiente y estacionalidad comparable; para incendio, antes/después del evento.','Escenas, fechas, valores y cambios; ausencia explícita de datos','pending_external_evidence'),
('NR-06',6,'Documentar conclusión','Registrar causa sustentada, pruebas y uso permitido; si falta evidencia, mantener pendiente de revisión. Separar exclusión de vegetación de pérdida real de biomasa.','Estado, motivo, referencia, fecha y responsable o versión del algoritmo','partial');
CREATE TABLE IF NOT EXISTS negative_diagnostic_filters (
 code TEXT PRIMARY KEY, condition TEXT NOT NULL, method TEXT NOT NULL,
 formula TEXT, native_resolution_m INTEGER, decision_rule TEXT NOT NULL,
 source_url TEXT NOT NULL, implementation TEXT NOT NULL
);
INSERT OR IGNORE INTO negative_diagnostic_filters VALUES
('NF-01','Agua','NDWI McFeeters','(B03-B08)/(B03+B08)',10,'Corroborar agua con MNDWI, SCL y cobertura independiente; umbral local pendiente.','https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/ndwi/','registered'),
('NF-02','Agua','MNDWI','(B03-B11)/(B03+B11)',20,'Corroborar agua; no confundir nieve o construcciones; umbral local pendiente.','https://knowledge.dea.ga.gov.au/notebooks/How_to_guides/Calculating_band_indices/','registered'),
('NF-03','Suelo desnudo','BSI','((B11+B04)-(B08+B02))/((B11+B04)+(B08+B02))',20,'Contrastar SCL 5, cobertura y fecha; preservar suelo desnudo real en seguimiento de cambios.','https://knowledge.dea.ga.gov.au/notebooks/How_to_guides/Calculating_band_indices/','registered'),
('NF-04','Construcciones','NDBI','(B11-B08)/(B11+B08)',20,'NDBI equivale a -NDMI usando mismas bandas y grilla; no constituye evidencia independiente; corroborar con cobertura externa.','https://knowledge.dea.ga.gov.au/notebooks/How_to_guides/Calculating_band_indices/','registered'),
('NF-05','Incendios','dNBR','NBR_pre-NBR_post',20,'Comparar escenas válidas pre/post, misma grilla; confirmar evento, no deducir incendio de NBR negativo.','https://burnseverity.cr.usgs.gov/glossary','registered'),
('NF-06','Nieve y hielo','NDSI','(B03-B11)/(B03+B11)',20,'Misma expresión que MNDWI; distinguir mediante SCL y contexto; umbral local pendiente.','https://sentiwiki.copernicus.eu/web/s2-processing','registered'),
('NF-07','Sombras topográficas','DEM y geometría solar',NULL,NULL,'Comprobar relieve, azimut y elevación solar, sombras proyectadas; excluir contaminación confirmada.','https://sentiwiki.copernicus.eu/web/s2-processing','registered'),
('NF-08','Vegetación seca o muerta','Serie espectral y temporal',NULL,NULL,'Contrastar fenología, cobertura y eventos; conservar cambio real; no inferir causa únicamente por signo.','https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index','registered'),
('NF-09','Píxel mixto','Cobertura de mayor resolución',NULL,NULL,'Contrastar fracciones de cobertura y representatividad sin atribuir detalle artificial.','https://sentiwiki.copernicus.eu/web/s2-processing','registered');
COMMIT;
