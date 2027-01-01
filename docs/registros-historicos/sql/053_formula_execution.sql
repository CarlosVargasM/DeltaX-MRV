-- Enlace ejecutable, no selección automática de un modelo de biomasa.
BEGIN;
CREATE TABLE IF NOT EXISTS formula_execution (code TEXT PRIMARY KEY REFERENCES formula_catalog(code), output_symbol TEXT NOT NULL, inputs_json TEXT NOT NULL, expression_mode TEXT NOT NULL CHECK(expression_mode IN ('arithmetic','assignment')), execution_scope TEXT NOT NULL, note TEXT NOT NULL);
INSERT OR REPLACE INTO formula_execution VALUES
('GEDI-05','AGBD','["yhat","k"]','assignment','method_reference','Transformación Snowdon; exige predicción y corrección del mismo estrato.'),
('GEDI-06','AGBD','["yhat","k"]','assignment','method_reference','Transformación Baskerville; exige predicción y corrección del mismo estrato.'),
('ESA-3-6','AGB','["H","p1","p2"]','assignment','method_reference','ATBD v3; altura y coeficientes aplicables; no adoptar automáticamente.'),
('BIOMASA','B','["AGBD","area_ha"]','arithmetic','conversion','Densidad propia y superficie correspondiente.'),
('DELTA-B','delta_B','["B_t","B_0"]','arithmetic','conversion','Mismo ámbito y modelo entre períodos.'),
('CARBONO','C','["B"]','arithmetic','conversion','Fracción DeltaX registrada en fórmula.'),
('CO2','CO2','["C"]','arithmetic','conversion','Conversión de carbono a CO2.'),
('CO2-DIRECTO','CO2','["B"]','arithmetic','conversion','Conversión directa de biomasa.'),
('DELTA-CO2','delta_CO2','["B_t","B_0"]','arithmetic','conversion','Mismo ámbito y modelo entre períodos.');
CREATE TABLE IF NOT EXISTS formula_execution_checks (code TEXT PRIMARY KEY, detail TEXT NOT NULL);
INSERT OR REPLACE INTO formula_execution_checks VALUES
('EXE-01','Leer expresión y entradas desde SQL; solo operaciones matemáticas expresamente soportadas; sin eval.'),
('EXE-02','Entrada ausente o no finita: null, no imputar; error de fórmula o dominio se distingue.'),
('EXE-03','Una referencia institucional ejecutable no equivale a modelo propio autorizado; conservar PROV-01 a 03.'),
('EXE-04','No publicar biomasa o carbono si no existe resultado propio reproducible del piloto y período.');
COMMIT;
