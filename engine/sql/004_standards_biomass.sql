-- DeltaX: estándares y fuentes de biomasa, 2026-11-30.
BEGIN;
UPDATE spatial_resolution_requirements SET max_native_resolution_m=30, require_native=1,
 description='Criterio interno: hasta 30 m; VM0047 fija el máximo de 30 m para el SI final. Conservar resolución nativa y no presentar remuestreo como mayor detalle.',version='2.0'
 WHERE code='RES-01' AND version='1.0';
CREATE TABLE IF NOT EXISTS external_standard_parameters (
 code TEXT PRIMARY KEY, standard TEXT NOT NULL, scope TEXT NOT NULL, criterion TEXT NOT NULL, source_url TEXT NOT NULL
);
INSERT OR IGNORE INTO external_standard_parameters VALUES
('GS-AR-01','Gold Standard','LUF v1.2.1 Anexo C','Sin límite numérico general en este anexo; documentar resolución y clasificar a resolución original.','https://globalgoals.goldstandard.org/203-ar-luf-activity-requirements/'),
('GS-AR-02','Gold Standard','LUF v1.2.1 Anexo C','Evaluar bosque/no bosque al inicio y al menos 10 años antes; identificar y documentar nubes y sombras.','https://globalgoals.goldstandard.org/203-ar-luf-activity-requirements/'),
('GS-AR-03','Gold Standard','LUF v1.2.1 Anexo C','Validar con terreno o imágenes de mayor resolución; reportar exactitud global y por clase; 90% recomendado por clase.','https://globalgoals.goldstandard.org/203-ar-luf-activity-requirements/'),
('GS-MG-01','Gold Standard','Gestión sostenible de manglares v1.0','Datos geoespaciales hasta 30 m; 10-20 m recomendados en el ámbito correspondiente.','https://globalgoals.goldstandard.org/443-bcfw-methodology-sustainable-management-of-mangroves/');
CREATE TABLE IF NOT EXISTS biomass_source_parameters (
 code TEXT PRIMARY KEY, source TEXT NOT NULL, spatial_support TEXT NOT NULL,
 role TEXT NOT NULL, mandatory INTEGER NOT NULL CHECK(mandatory IN (0,1)),
 control_rule TEXT NOT NULL, source_url TEXT NOT NULL
);
INSERT OR IGNORE INTO biomass_source_parameters VALUES
('BIO-01','GEDI L4A V3','Huella de aproximadamente 25 m; muestreo discontinuo','Referencia preferente de calibración y validación',0,'Conservar agbd, agbd_se, fecha, coordenadas, versión, estrato y flags de calidad; no extrapolar sin modelo validado.','https://doi.org/10.3334/ORNLDAAC/2508'),
('BIO-02','GEDI L4A V2.1','Huella de aproximadamente 25 m; muestreo discontinuo','Alternativa histórica',0,'No afectada por el error EBT_SA de V3; comprobar fecha y calidad.','https://doi.org/10.3334/ORNLDAAC/2056'),
('BIO-03','ICESat-2 ATL08 V7','Segmentos de 20 y 100 m a lo largo de la trayectoria','Altura y estructura; no biomasa directa',0,'Priorizar geosegmentos de 20 m; validar altura y modelo alométrico o de biomasa.','https://nsidc.org/data/atl08/versions/7'),
('BIO-04','Sentinel-1 IW GRD HR','Resolución efectiva 20 x 22 m; espaciamiento 10 m','Predictor radar',0,'Calibrar biomasa y corregir terreno, ruido y geometría; espaciamiento no equivale a resolución.','https://sentiwiki.copernicus.eu/web/s1-products'),
('BIO-05','ALOS-2 PALSAR-2','Mosaico de 25 m','Predictor radar banda L',0,'Comprobar cobertura, fecha, calibración y saturación; no es biomasa directa.','https://www.eorc.jaxa.jp/ALOS/en/dataset/dataset_e.htm'),
('BIO-06','LiDAR aéreo','Variable según adquisición','Altura y estructura de referencia',0,'Verificar cobertura, resolución, fecha y modelo de biomasa.','https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/'),
('BIO-07','Inventarios de terreno','Parcelas muestreadas','Referencia de biomasa alométrica',0,'Diseño representativo, ecuaciones aplicables, fecha e incertidumbre documentadas; cumplir muestreo exigido por metodología aplicable.','https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/'),
('BIO-08','ESA CCI Biomass','100 m','Contraste regional e histórico',0,'No utilizar como medición independiente de 30 m ni atribuirle detalle artificial.','https://climate.esa.int/en/projects/biomass/');
CREATE TABLE IF NOT EXISTS biomass_quality_rules (
 code TEXT PRIMARY KEY, criterion TEXT NOT NULL, source_url TEXT NOT NULL
);
INSERT OR IGNORE INTO biomass_quality_rules VALUES
('BQ-01','GEDI V3: bloquear predicciones de estratos EBT_SA y DBT_SA afectados hasta aplicar corrección oficial verificable o usar fuente alternativa válida. Otros estratos no afectados por este error específico.','https://forum.earthdata.nasa.gov/viewtopic.php?t=8261'),
('BQ-02','GEDI no obligatorio por parcela o fecha. Sin GEDI, utilizar modelo validado aplicable y fuentes alternativas con incertidumbre. Sin modelo validado, biomasa y CO2 no disponibles para uso verificado.','https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/'),
('BQ-03','Comprobar disponibilidad temporal y espacial real por parcela; distinguir datos ausentes de cero, estimaciones de observaciones y biomasa almacenada de remoción neta.','https://doi.org/10.3334/ORNLDAAC/2508');
COMMIT;
