-- DeltaX: requisito interno de resolución espacial nativa (30-11-2026).
BEGIN;
CREATE TABLE IF NOT EXISTS spatial_resolution_requirements (
 code TEXT PRIMARY KEY,
 max_native_resolution_m INTEGER NOT NULL CHECK(max_native_resolution_m>0),
 require_native INTEGER NOT NULL CHECK(require_native IN (0,1)),
 description TEXT NOT NULL,
 version TEXT NOT NULL
);
INSERT OR IGNORE INTO spatial_resolution_requirements VALUES
('RES-01',10,1,'Resolución espacial mínima de 10 m: tamaño de píxel nativo máximo de 10 m por lado. Se permiten resoluciones de mayor detalle. El remuestreo no acredita resolución nativa.','1.0');
CREATE VIEW IF NOT EXISTS indicator_resolution_status AS
SELECT i.code,i.indicator,i.resolution_m AS native_resolution_m,r.max_native_resolution_m AS max_pixel_size_m,
 CASE WHEN i.resolution_m<=r.max_native_resolution_m THEN 'eligible_by_resolution' ELSE 'not_eligible_by_resolution' END AS status
FROM indicator_parameters i CROSS JOIN spatial_resolution_requirements r WHERE r.code='RES-01';
COMMIT;
