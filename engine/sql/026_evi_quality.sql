-- DeltaX MRV: control de calidad del EVI de Sentinel-2 L2A.
-- Señala píxeles; no cambia, limita ni elimina el valor original.
-- effect 'invalid': el píxel no entra en los indicadores derivados. 'review': sigue entrando y queda señalado.
BEGIN;
CREATE TABLE IF NOT EXISTS evi_quality_parameters (
 code TEXT PRIMARY KEY, flag TEXT NOT NULL, parameter TEXT NOT NULL, operator TEXT NOT NULL,
 value REAL NOT NULL, unit TEXT NOT NULL, effect TEXT NOT NULL CHECK(effect IN ('invalid','review')),
 basis TEXT NOT NULL, source_url TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO evi_quality_parameters VALUES
('EVQ-01','haze_or_bright','red_weight','=',0.5,'ratio','invalid','Prueba de bruma HOT de Fmask: azul - 0,5*rojo - 0,08 > 0. Separa bruma y nube tenue del suelo despejado; también responde a superficies muy brillantes. Publicada para reflectancia en el techo de la atmósfera; en L2A el azul ya viene corregido, así que señala menos píxeles.','https://doi.org/10.1016/j.rse.2011.10.028','1.0'),
('EVQ-02','haze_or_bright','offset','>',0.08,'reflectance','invalid','Umbral de la misma prueba HOT. Un azul alto invalida la corrección atmosférica del EVI, que resta 7,5 veces el azul en el divisor.','https://doi.org/10.1016/j.rse.2011.10.028','1.0'),
('EVQ-03','unstable_divisor','divisor_min','<',0.5,'reflectance','invalid','Criterio DeltaX. Por propagación de error, el EVI relativo cambia 7,5*d(azul)/divisor: con divisor 0,5 un error de 0,01 en el azul mueve el EVI 15 %.','https://github.com/CarlosVargasM/DeltaX-MRV/blob/main/docs/evi-quality.md','1.0'),
('EVQ-04','outside_reference','reference_min','<',-0.2,'index','review','Intervalo válido del EVI en los productos MOD13 de la NASA. Solo señala: un valor fuera del intervalo sin bruma ni divisor inestable puede ser vegetación densa.','https://doi.org/10.5067/MODIS/MOD13Q1.061','1.0'),
('EVQ-05','outside_reference','reference_max','>',1.0,'index','review','Intervalo válido del EVI en los productos MOD13 de la NASA. Solo señala.','https://doi.org/10.5067/MODIS/MOD13Q1.061','1.0');
COMMIT;
