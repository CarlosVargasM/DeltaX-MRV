-- DeltaX MRV: actualizacion temporal y alternativas de GEDI.
PRAGMA foreign_keys=ON;
BEGIN;
CREATE TABLE IF NOT EXISTS biomass_freshness_parameters (
 code TEXT PRIMARY KEY,
 source_code TEXT NOT NULL REFERENCES biomass_source_parameters(code),
 max_age_days INTEGER NOT NULL CHECK(max_age_days>=0),
 reference_date TEXT NOT NULL,
 observation_date_field TEXT NOT NULL,
 fallback_on_missing INTEGER NOT NULL CHECK(fallback_on_missing IN (0,1)),
 fallback_on_stale INTEGER NOT NULL CHECK(fallback_on_stale IN (0,1)),
 fallback_on_invalid INTEGER NOT NULL CHECK(fallback_on_invalid IN (0,1)),
 version TEXT NOT NULL
);
INSERT OR IGNORE INTO biomass_freshness_parameters VALUES
('GEDI-AGE-01','BIO-01',30,'target_observation_date_utc','acquisition_date_utc',1,1,1,'1.0'),
('GEDI-AGE-02','BIO-02',30,'target_observation_date_utc','acquisition_date_utc',1,1,1,'1.0');
CREATE TABLE IF NOT EXISTS biomass_fallback_sources (
 code TEXT PRIMARY KEY,
 source_code TEXT NOT NULL UNIQUE REFERENCES biomass_source_parameters(code),
 use_role TEXT NOT NULL,
 require_validated_model INTEGER NOT NULL CHECK(require_validated_model IN (0,1)),
 temporal_rule TEXT NOT NULL
);
INSERT OR IGNORE INTO biomass_fallback_sources VALUES
('ALT-01','BIO-02','biomass_reference',0,'GEDI alternate version: acquisition <=30 days and quality valid'),
('ALT-02','BIO-03','structural_predictor',1,'Check observation date and compatibility with target period; do not assert direct biomass'),
('ALT-03','BIO-04','radar_predictor',1,'Check observation date and compatibility with target period; do not assert direct biomass'),
('ALT-04','BIO-05','radar_predictor',1,'Check observation date and compatibility with target period; annual mosaic is not current observation'),
('ALT-05','BIO-06','structural_reference',1,'Check acquisition date and compatibility with target period; validated allometry or biomass model'),
('ALT-06','BIO-07','field_biomass_reference',0,'Check inventory date, representativeness and valid allometry; historical inventory only for calibration'),
('ALT-07','BIO-08','historical_context_only',1,'100 m annual product; no substitution as current <=30 m biomass');
INSERT OR IGNORE INTO biomass_quality_rules VALUES
('BQ-04','GEDI reciente: antiguedad entre 0 y 30 dias calendario inclusive respecto de la fecha objetivo, segun fecha real de adquisicion UTC. Ausente, futuro, vencido o invalido: activar alternativas. Fecha de descarga, actualizacion de catalogo o publicacion no acredita actualidad. Datos historicos validos conservados para calibracion, no como observacion actual.','DeltaX internal requirement 2026-11-30'),
('BQ-05','Sin fuente actual apta o modelo validado aplicable: biomasa y CO2 verificados no disponibles; conservar indicadores satelitales y motivo. Las alternativas de estructura y radar no equivalen a biomasa directa.','DeltaX internal requirement 2026-11-30');
COMMIT;
