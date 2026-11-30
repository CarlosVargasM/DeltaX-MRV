-- DeltaX MRV: parámetros de referencia de filtros complementarios v1.3.
-- Pendientes de implementación y validación local; no son umbrales de Verra.
PRAGMA foreign_keys=ON;
BEGIN;
CREATE TABLE IF NOT EXISTS cloud_filter_parameters (
 code TEXT PRIMARY KEY,
 exclusion_code TEXT NOT NULL REFERENCES exclusion_parameters(code),
 parameter TEXT NOT NULL UNIQUE,
 value REAL NOT NULL CHECK(value>=0),
 unit TEXT NOT NULL,
 operator TEXT NOT NULL,
 source_url TEXT NOT NULL,
 source_kind TEXT NOT NULL,
 validation_status TEXT NOT NULL DEFAULT 'pending',
 version TEXT NOT NULL,
 CHECK(unit!='percent' OR value<=100),
 CHECK(unit!='reflectance' OR value<=1)
);
INSERT OR IGNORE INTO cloud_filter_parameters
(code,exclusion_code,parameter,value,unit,operator,source_url,source_kind,validation_status,version) VALUES
('EXC-11.01','EXC-11','cloud_probability',50,'percent','>','https://developers.google.com/earth-engine/tutorials/community/sentinel-2-s2cloudless','community_example','pending','1.3'),
('EXC-12.01','EXC-12','cloud_buffer',80,'m','buffer','https://sentiwiki.copernicus.eu/web/s2-processing','sen2cor_processing','pending','1.3'),
('EXC-12.02','EXC-12','cirrus_buffer',20,'m','buffer','docs/escalas-indicadores-satelitales.md','deltax_internal','pending','1.4'),
('EXC-13.01','EXC-13','nir_dark_reflectance',0.15,'reflectance','<','https://developers.google.com/earth-engine/tutorials/community/sentinel-2-s2cloudless','community_example','pending','1.3'),
('EXC-13.02','EXC-13','shadow_projection_distance',1000,'m','maximum','https://developers.google.com/earth-engine/tutorials/community/sentinel-2-s2cloudless','community_example','pending','1.3'),
('EXC-13.03','EXC-13','shadow_buffer',40,'m','buffer','https://sentiwiki.copernicus.eu/web/s2-processing','sen2cor_processing','pending','1.3');
-- Correct the earlier source attribution without changing the approved numeric value.
UPDATE cloud_filter_parameters SET source_url='docs/escalas-indicadores-satelitales.md', source_kind='deltax_internal', version='1.4' WHERE code='EXC-12.02' AND version='1.3';
COMMIT;
