-- DeltaX MRV: parámetros técnicos v1.2. SQLite, migración repetible.
BEGIN;
CREATE TABLE IF NOT EXISTS indicator_parameters (
 code TEXT PRIMARY KEY, indicator TEXT NOT NULL UNIQUE,
 min_value REAL NOT NULL, max_value REAL NOT NULL CHECK(max_value>min_value),
 resolution_m INTEGER NOT NULL CHECK(resolution_m IN (10,20)),
 reference_band TEXT NOT NULL, bands TEXT NOT NULL, formula TEXT NOT NULL,
 range_kind TEXT NOT NULL CHECK(range_kind IN ('mathematical','reference')),
 source_ref TEXT NOT NULL, version TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS exclusion_parameters (
 code TEXT PRIMARY KEY, description TEXT NOT NULL, method TEXT NOT NULL,
 scl_code INTEGER UNIQUE CHECK(scl_code BETWEEN 0 AND 11 AND scl_code NOT IN (4,5)),
 implementation TEXT NOT NULL CHECK(implementation IN ('implemented','pending')),
 threshold REAL, threshold_unit TEXT, source_ref TEXT NOT NULL, version TEXT NOT NULL,
 CHECK(threshold IS NULL OR threshold >= 0)
);
CREATE TABLE IF NOT EXISTS methodology_requirements (
 code TEXT PRIMARY KEY, title TEXT NOT NULL, criterion TEXT NOT NULL,
 section TEXT NOT NULL, source_url TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO indicator_parameters VALUES
('ESC-01', 'NDVI', -1, 1, 10, 'red', 'nir,red', '(B08-B04)/(B08+B04)', 'mathematical', 'F1', '1.2'),
('ESC-02', 'EVI', -1, 1, 10, 'red', 'nir,red,blue', '2.5*(B08-B04)/(B08+6*B04-7.5*B02+1)', 'reference', 'F2', '1.2'),
('ESC-03', 'SAVI', -1, 1, 10, 'red', 'nir,red', '1.5*(B08-B04)/(B08+B04+0.5)', 'reference', 'F3', '1.2'),
('ESC-04', 'NDRE', -1, 1, 20, 'rededge1', 'nir,rededge1', '(B08-B05)/(B08+B05)', 'mathematical', 'F4', '1.2'),
('ESC-05', 'NDMI', -1, 1, 20, 'swir16', 'nir,swir16', '(B08-B11)/(B08+B11)', 'mathematical', 'F5', '1.2'),
('ESC-06', 'NBR', -1, 1, 20, 'swir22', 'nir,swir22', '(B08-B12)/(B08+B12)', 'mathematical', 'F6', '1.2');
INSERT OR IGNORE INTO exclusion_parameters VALUES
('EXC-01', 'Ausencia de datos', 'SCL', 0, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-02', 'Píxel saturado o defectuoso', 'SCL', 1, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-03', 'Superficie oscura o sombra topográfica', 'SCL', 2, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-04', 'Sombra de nube', 'SCL', 3, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-05', 'Agua', 'SCL', 6, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-06', 'Superficie no clasificada', 'SCL', 7, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-07', 'Nube de probabilidad media', 'SCL', 8, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-08', 'Nube de probabilidad alta', 'SCL', 9, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-09', 'Nube delgada o cirro', 'SCL', 10, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-10', 'Nieve o hielo', 'SCL', 11, 'implemented', NULL, NULL, 'F7', '1.2'),
('EXC-11', 'Nubosidad residual o semitransparente', 's2cloudless', NULL, 'pending', NULL, 'probability', 'F9', '1.2'),
('EXC-12', 'Bordes contaminados por nubes', 'cloud_mask_buffer', NULL, 'pending', NULL, 'm', 'F8', '1.2'),
('EXC-13', 'Sombra de nube no detectada por SCL', 'cloud_shadow_filter', NULL, 'pending', NULL, NULL, 'F10', '1.2');
INSERT OR IGNORE INTO methodology_requirements VALUES
('VM0047-01', 'Resolución espacial', 'El SI final debe tener píxeles de hasta 30 m por lado durante todos los años suministrados.', '3.1', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0'),
('VM0047-02', 'Frecuencia temporal', 'Disponibilidad del SI al menos anual.', '3.2', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0'),
('VM0047-03', 'Cobertura histórica', 'Incluir los años pertinentes de línea base y monitoreo; documentar limitaciones y vacíos.', '3.2', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0'),
('VM0047-04', 'Estacionalidad', 'Utilizar imágenes ópticas de ventanas estacionales coherentes entre años.', '3.3', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0'),
('VM0047-05', 'Calidad de imágenes', 'Documentar filtros de calidad y reducir efectos atmosféricos y fenológicos.', '3.3', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0'),
('VM0047-06', 'Biomasa aérea', 'Aportar evidencia de correlación entre SI (o métrica equivalente) y biomasa aérea (AGB).', '3.4', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0'),
('VM0047-07', 'Representatividad', 'Demostrar la correlación para el tipo de bosque o ecorregión del proyecto; establecer evidencia específica del proyecto mediante parcelas locales, literatura o validación cruzada, según corresponda.', '3.4', 'https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/', '1.0');
COMMIT;
