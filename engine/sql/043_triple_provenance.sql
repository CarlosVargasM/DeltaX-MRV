-- Triple restricción de procedencia, no de certificación. MOD-10.
BEGIN;
CREATE TABLE IF NOT EXISTS own_model_provenance_controls (
 code TEXT PRIMARY KEY, control TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR REPLACE INTO own_model_provenance_controls VALUES
('PROV-01','SQL','Solo modelo propio DeltaX registrado con código y huella verificables; observaciones propias del periodo y polígono solicitados. Referencias externas únicamente para contraste/calibración.'),
('PROV-02','Motor','Reproducir con el código registrado y las observaciones originales identificadas; rechazar sustitución de resultados externos, fechas o polígonos. No exigir certificación.'),
('PROV-03','Publicación','Publicar exclusivamente el resultado reproducido por el motor, con su evidencia. Rechazar archivos no reproducibles o etiquetas de origen sin respaldo.');
CREATE TABLE IF NOT EXISTS own_carbon_models (
 model_id TEXT PRIMARY KEY, version TEXT NOT NULL, entrypoint TEXT NOT NULL UNIQUE,
 code_sha256 TEXT NOT NULL CHECK(length(code_sha256)=64),
 origin TEXT NOT NULL CHECK(origin='deltax_own_model')
);
CREATE TABLE IF NOT EXISTS own_carbon_inputs (
 input_id TEXT PRIMARY KEY, pilot TEXT NOT NULL REFERENCES pilot_scope(code),
 period_year INTEGER NOT NULL, path TEXT NOT NULL UNIQUE,
 sha256 TEXT NOT NULL CHECK(length(sha256)=64),
 role TEXT NOT NULL CHECK(role='deltax_processed_observations')
);
CREATE TABLE IF NOT EXISTS own_carbon_runs (
 run_id TEXT PRIMARY KEY, model_id TEXT NOT NULL REFERENCES own_carbon_models(model_id),
 input_id TEXT NOT NULL REFERENCES own_carbon_inputs(input_id),
 pilot TEXT NOT NULL REFERENCES pilot_scope(code), period_year INTEGER NOT NULL,
 origin TEXT NOT NULL CHECK(origin='deltax_own_model'),
 result_sha256 TEXT NOT NULL CHECK(length(result_sha256)=64)
);
CREATE TRIGGER IF NOT EXISTS own_carbon_scope_insert BEFORE INSERT ON own_carbon_runs
WHEN NOT EXISTS (SELECT 1 FROM own_carbon_inputs i JOIN own_carbon_models m ON m.model_id=NEW.model_id WHERE i.input_id=NEW.input_id AND i.pilot=NEW.pilot AND i.period_year=NEW.period_year)
BEGIN SELECT RAISE(ABORT,'PROV-01: modelo o insumo incompatible'); END;
CREATE TRIGGER IF NOT EXISTS own_carbon_scope_update BEFORE UPDATE ON own_carbon_runs
WHEN NOT EXISTS (SELECT 1 FROM own_carbon_inputs i JOIN own_carbon_models m ON m.model_id=NEW.model_id WHERE i.input_id=NEW.input_id AND i.pilot=NEW.pilot AND i.period_year=NEW.period_year)
BEGIN SELECT RAISE(ABORT,'PROV-01: modelo o insumo incompatible'); END;
COMMIT;
