BEGIN;
CREATE TABLE IF NOT EXISTS regional_source_register (
 code TEXT PRIMARY KEY, country TEXT NOT NULL, institution TEXT NOT NULL, resource TEXT NOT NULL, reference_year TEXT, url TEXT NOT NULL, access_status TEXT NOT NULL, next_action TEXT NOT NULL
);
INSERT OR IGNORE INTO regional_source_register VALUES
('CA-01','GT','INAB','Inventario Forestal Nacional','2021-2024','https://sig.inab.gob.gt/server/rest/services/Hosted/service_5e159101c31b4702b664de122eb3b7c4/FeatureServer/0','catalog_verified','Count only; request environmental plot measurements and permitted use; no personal records.'),
('CA-02','GT','MAGA','Cobertura vegetal y uso de la tierra','2025','https://apps.maga.gob.gt/sieagro/Normativas?categoriaId=204&clasificacionId=21&tipoId=1','catalog_verified','Locate 2025 downloadable dataset and license; 1:50000 is map scale, not pixel size.'),
('CA-03','HN','ICF','Mapa de café','2020','https://sigmof.icf.gob.hn/mapa-de-cafe/','catalog_verified','Check actual download and metadata; map not current field truth.'),
('CA-04','HN','ICF','Cobertura forestal y uso de tierra','2024','https://geoportal.icf.gob.hn/geoportal/main','catalog_verified','Locate source raster/vector, classification, license.'),
('CA-05','NI','INETER','Cultivos perennes, café, cacao, palma y plantaciones','2020','https://www.ineter.gob.ni/mapas/','catalog_verified','Locate machine-readable map and license.'),
('CA-06','NI','INETER','Cobertura histórica y geoservicios','2000-2020','https://www.ineter.gob.ni/ide-ineter/direccion-general-de-ordenamiento-territorial/','catalog_verified','Verify WMS service capabilities and dates.'),
('CA-07','CR','SNIT / ICAFE','Servicios geográficos del café',NULL,'https://www.snitcr.go.cr/servicios_ogc_completo','catalog_verified','Check service availability, data and permitted use.'),
('CA-08','CR','SINAC','Tipos de bosque y otras tierras','2021','https://www.sinac.go.cr/ES/bimapas/Paginas/mabosq2021.aspx','catalog_verified','Locate downloadable dataset; request inventory plot measurements.'),
('CA-09','PA','MiAmbiente / SINIA','Cobertura boscosa y uso de suelo','2021','https://geoportal.miambiente.gob.pa/server/rest/services/Nodo_Suelos/MapServer/1','catalog_verified','Inspect raster service metadata and downloadable original.'),
('CA-10','BZ','BNSDI / Forest Department','Land cover and forest monitoring',NULL,'https://portal.bnsdi.gov.bz/lic','catalog_verified','Locate public environmental layers and license.'),
('CA-11','SV','MARN','SIMACC, café e inventario forestal',NULL,'https://simacc.ambiente.gob.sv/api/documentation','request_submitted','User confirmed institutional access requested 2026-12-01. Await response; do not bypass 403.');
INSERT OR IGNORE INTO source_access_events VALUES
('SAE-04','SA-05','2026-12-01','request_submitted','User confirmed request sent to MARN; browser GET also returned 403; maps response indicated Cloudflare challenge. Await authorization and supported token renewal.','User confirmation 2026-12-01');
UPDATE source_access_register SET status='request_submitted',next_action='Await MARN response; verify read-only API access and renewal; no bypass of 403.',evidence_ref='User confirmation 2026-12-01' WHERE code IN ('SA-03','SA-04','SA-05') AND status IN ('pending','external_access_denied');
COMMIT;
