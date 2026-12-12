-- SQL056. Único modelo de estimación aprobado por el usuario.
-- Sin coeficientes inventados. Las operaciones de unidades no son modelos.
PRAGMA foreign_keys=ON;
BEGIN;
CREATE TABLE IF NOT EXISTS formula_catalog (
 code TEXT PRIMARY KEY, category TEXT NOT NULL, formula TEXT NOT NULL,
 purpose TEXT NOT NULL, source_url TEXT, scope_note TEXT NOT NULL);
INSERT OR REPLACE INTO formula_catalog VALUES
 ('DELTAX-LINEAR','modelo_biomasa','beta0+SUM(beta*X)',
 'Densidad de biomasa seca t/ha',
 NULL,'Forma general de regresión lineal aprobada por el usuario el 03-12-2026; no se atribuye a NASA ni se presume calibración universal. NDVI solo es un caso particular.');
CREATE TABLE IF NOT EXISTS formula_execution(
 code TEXT PRIMARY KEY REFERENCES formula_catalog(code), output_symbol TEXT NOT NULL,
 inputs_json TEXT NOT NULL, expression_mode TEXT NOT NULL, execution_scope TEXT NOT NULL,note TEXT NOT NULL);
INSERT OR REPLACE INTO formula_execution VALUES
 ('DELTAX-LINEAR','AGBD','["beta0","beta","X"]','arithmetic','own_model',
 'Coeficientes versionados en SQL; solo observaciones originales procesadas por DeltaX.');
CREATE TABLE IF NOT EXISTS formula_vector_inputs(code TEXT PRIMARY KEY REFERENCES formula_execution(code),symbols_json TEXT NOT NULL);
INSERT OR REPLACE INTO formula_vector_inputs VALUES ('DELTAX-LINEAR','["beta","X"]');
CREATE TABLE IF NOT EXISTS formula_variables (
 code TEXT NOT NULL REFERENCES formula_catalog(code),symbol TEXT NOT NULL,meaning TEXT NOT NULL,
 unit TEXT NOT NULL,data_origin TEXT NOT NULL,role TEXT NOT NULL,fixed_value REAL,PRIMARY KEY(code,symbol));
INSERT OR REPLACE INTO formula_variables VALUES
 ('DELTAX-LINEAR','AGBD','Densidad biomasa seca estimada','t MS/ha','Motor DeltaX','resultado',NULL),
 ('DELTAX-LINEAR','beta0','Intercepto','t MS/ha','Conjunto de coeficientes aprobado','factor',NULL),
 ('DELTAX-LINEAR','beta','Coeficientes de predictores seleccionados','t MS/ha','Conjunto de coeficientes aprobado','factor',NULL),
 ('DELTAX-LINEAR','X','Indicadores seleccionados alineados espacialmente','adimensional','NDVI,EVI,SAVI,NDRE,NDMI,NBR; observaciones propias','entrada',NULL);
CREATE TABLE IF NOT EXISTS formula_support (
 code TEXT PRIMARY KEY,formula TEXT NOT NULL,output_symbol TEXT NOT NULL,inputs_json TEXT NOT NULL,
 expression_mode TEXT NOT NULL,execution_scope TEXT NOT NULL,source_url TEXT,note TEXT NOT NULL,
 vector_inputs_json TEXT NOT NULL DEFAULT '[]');
INSERT OR REPLACE INTO formula_support VALUES
 ('BIOMASA','AGBD*area_ha','B','["AGBD","area_ha"]','arithmetic','conversion',NULL,'Densidad por superficie efectiva','[]'),
 ('TOTAL','SUM(B_i)','B_T','["B_i"]','arithmetic','conversion',NULL,'Suma sin solapamiento','["B_i"]'),
 ('DELTA-B','B_t-B_0','delta_B','["B_t","B_0"]','arithmetic','conversion',NULL,'Mismo modelo y soporte','[]'),
 ('CARBONO','B*0.47','C','["B"]','arithmetic','conversion','https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf','Fracción seca de carbono DeltaX previamente registrada; no universal','[]'),
 ('CO2','C*44/12','CO2','["C"]','arithmetic','conversion',NULL,'Relación masas moleculares','[]'),
 ('CO2-DIRECTO','B*0.47*44/12','CO2','["B"]','arithmetic','conversion',NULL,'Conversión de stock, no crédito certificado','[]'),
 ('DELTA-CO2','(B_t-B_0)*0.47*44/12','delta_CO2','["B_t","B_0"]','arithmetic','conversion',NULL,'Mismo modelo y soporte','[]');
CREATE TABLE IF NOT EXISTS biomass_config(
 code TEXT PRIMARY KEY,model_code TEXT NOT NULL REFERENCES formula_catalog(code),
 version TEXT NOT NULL,intercept REAL,calibration_ref TEXT,approved INTEGER NOT NULL CHECK(approved IN (0,1)),
 CHECK(approved=0 OR (intercept IS NOT NULL AND calibration_ref IS NOT NULL AND length(trim(calibration_ref))>0)));
INSERT OR IGNORE INTO biomass_config VALUES ('PILOT-10HA','DELTAX-LINEAR','1',NULL,NULL,0);
CREATE TABLE IF NOT EXISTS biomass_coefficients(
 code TEXT PRIMARY KEY,config_code TEXT NOT NULL REFERENCES biomass_config(code),
 indicator TEXT NOT NULL CHECK(indicator IN ('NDVI','EVI','SAVI','NDRE','NDMI','NBR')),
 enabled INTEGER NOT NULL CHECK(enabled IN (0,1)),coefficient REAL,UNIQUE(config_code,indicator));
INSERT OR IGNORE INTO biomass_coefficients VALUES
 ('PILOT-10HA:NDVI','PILOT-10HA','NDVI',1,NULL),
 ('PILOT-10HA:EVI','PILOT-10HA','EVI',0,NULL),
 ('PILOT-10HA:SAVI','PILOT-10HA','SAVI',0,NULL),
 ('PILOT-10HA:NDRE','PILOT-10HA','NDRE',0,NULL),
 ('PILOT-10HA:NDMI','PILOT-10HA','NDMI',0,NULL),
 ('PILOT-10HA:NBR','PILOT-10HA','NBR',0,NULL);
-- Fórmulas y factores de origen; conservar la forma matemática publicada.
CREATE TABLE IF NOT EXISTS biomass_model_source_parameters (
 version TEXT PRIMARY KEY, biomass_formula TEXT NOT NULL, carbon_formula TEXT NOT NULL,
 co2_formula TEXT NOT NULL, ndvi_offset REAL NOT NULL, ndvi_multiplier REAL NOT NULL,
 carbon_fraction REAL NOT NULL, co2_molar_mass REAL NOT NULL, carbon_molar_mass REAL NOT NULL,
 source_url TEXT NOT NULL, carbon_source_url TEXT NOT NULL, note TEXT NOT NULL);
INSERT OR IGNORE INTO biomass_model_source_parameters VALUES
 ('2','(NDVI-0.2)*80','B*0.47','C*44/12',0.2,80,0.47,44,12,
 'https://www.agsrt.com/post/forest-carbon-stock-analysis-google-earth-engine-gisblogs',
 'https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf',
 'Incorporación 03-12-2026. La fuente de biomasa no explicita unidades ni calibración; t MS/ha es la convención del motor, pendiente de confirmación.');
-- Migración de la configuración inicial vacía, sin sustituir configuraciones posteriores.
UPDATE biomass_config
 SET version='2',intercept=-(SELECT ndvi_offset*ndvi_multiplier FROM biomass_model_source_parameters WHERE version='2'),
 calibration_ref=(SELECT source_url FROM biomass_model_source_parameters WHERE version='2'),approved=1
 WHERE code='PILOT-10HA' AND version='1' AND approved=0 AND intercept IS NULL
 AND NOT EXISTS (SELECT 1 FROM biomass_coefficients WHERE config_code='PILOT-10HA' AND coefficient IS NOT NULL)
 AND NOT EXISTS (SELECT 1 FROM biomass_coefficients WHERE config_code='PILOT-10HA' AND indicator<>'NDVI' AND enabled=1)
 AND EXISTS (SELECT 1 FROM biomass_coefficients WHERE config_code='PILOT-10HA' AND indicator='NDVI' AND enabled=1);
UPDATE biomass_coefficients SET coefficient=(SELECT ndvi_multiplier FROM biomass_model_source_parameters WHERE version='2')
 WHERE config_code='PILOT-10HA' AND indicator='NDVI' AND coefficient IS NULL
 AND EXISTS (SELECT 1 FROM biomass_config WHERE code='PILOT-10HA' AND version='2' AND approved=1 AND intercept=-16);
CREATE TABLE IF NOT EXISTS biomass_runs (
 run_id TEXT PRIMARY KEY,pilot TEXT NOT NULL REFERENCES pilot_scope(code),period_year INTEGER NOT NULL,
 scene TEXT NOT NULL,observation_datetime TEXT NOT NULL,source_sha256 TEXT NOT NULL,
 model_code TEXT NOT NULL REFERENCES formula_catalog(code),model_version TEXT NOT NULL,
 configuration_json TEXT NOT NULL,engine_sha256 TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS biomass_pixel_results (
 run_id TEXT NOT NULL REFERENCES biomass_runs(run_id),support_id TEXT NOT NULL,
 row_index INTEGER NOT NULL,col_index INTEGER NOT NULL,area_ha REAL NOT NULL CHECK(area_ha>0),
 inputs_json TEXT NOT NULL,status TEXT NOT NULL,missing_json TEXT NOT NULL,
 agbd_t_ha REAL,biomass_t REAL,carbon_t REAL,co2_t REAL,
 PRIMARY KEY(run_id,support_id));
CREATE VIEW IF NOT EXISTS biomass_scene_summary AS
 SELECT r.run_id,r.scene,r.observation_datetime,r.model_version,
 COUNT(*) AS pixels,SUM(p.area_ha) AS polygon_area_ha,
 SUM(CASE WHEN p.status='calculated' THEN p.area_ha ELSE 0 END) AS calculated_area_ha,
 SUM(CASE WHEN p.status='calculated' THEN 1 ELSE 0 END) AS calculated_pixels,
 SUM(p.biomass_t) AS biomass_t,SUM(p.carbon_t) AS carbon_t,SUM(p.co2_t) AS co2_t
 FROM biomass_runs r JOIN biomass_pixel_results p USING(run_id)
 GROUP BY r.run_id,r.scene,r.observation_datetime,r.model_version;
-- Variación temporal de CO2: instrucción del usuario, 03-12-2026.
INSERT OR REPLACE INTO formula_support VALUES
 ('DELTA-CO2-STOCK','CO2_t-CO2_0','delta_CO2','["CO2_t","CO2_0"]','arithmetic','conversion',NULL,'Resta firmada de existencias sobre idéntico soporte, no crédito certificado','[]');
CREATE TABLE IF NOT EXISTS co2_comparison (
 initial_run TEXT NOT NULL REFERENCES biomass_runs(run_id) ON DELETE CASCADE,
 final_run TEXT NOT NULL REFERENCES biomass_runs(run_id) ON DELETE CASCADE,
 formula_code TEXT NOT NULL REFERENCES formula_support(code),
 PRIMARY KEY(initial_run,final_run),CHECK(initial_run<>final_run));
CREATE TABLE IF NOT EXISTS co2_pixel_change (
 initial_run TEXT NOT NULL,final_run TEXT NOT NULL,support_id TEXT NOT NULL,
 area_ha REAL NOT NULL CHECK(area_ha>0),initial_co2_t REAL NOT NULL,final_co2_t REAL NOT NULL,delta_co2_t REAL NOT NULL,
 PRIMARY KEY(initial_run,final_run,support_id),
 FOREIGN KEY(initial_run,final_run) REFERENCES co2_comparison(initial_run,final_run) ON DELETE CASCADE);
CREATE VIEW IF NOT EXISTS co2_change_summary AS
 SELECT c.initial_run,c.final_run,a.observation_datetime AS initial_date,b.observation_datetime AS final_date,
 c.formula_code,COUNT(p.support_id) AS comparable_pixels,COALESCE(SUM(p.area_ha),0) AS comparable_area_ha,
 SUM(p.initial_co2_t) AS initial_co2_t,SUM(p.final_co2_t) AS final_co2_t,SUM(p.delta_co2_t) AS delta_co2_t
 FROM co2_comparison c JOIN biomass_runs a ON a.run_id=c.initial_run
 JOIN biomass_runs b ON b.run_id=c.final_run
 LEFT JOIN co2_pixel_change p ON p.initial_run=c.initial_run AND p.final_run=c.final_run
 GROUP BY c.initial_run,c.final_run;
COMMIT;
