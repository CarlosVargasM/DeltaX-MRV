BEGIN;
-- Explicit input lineage, never join unrelated variables merely by name.
CREATE TABLE IF NOT EXISTS formula_input_bindings (
 code TEXT NOT NULL REFERENCES formula_execution(code), symbol TEXT NOT NULL,
 binding_type TEXT NOT NULL, source_key TEXT NOT NULL, unit TEXT, source_detail TEXT NOT NULL,
 PRIMARY KEY(code,symbol));
INSERT OR REPLACE INTO formula_input_bindings
SELECT e.code,j.value,
 CASE WHEN v.role='constante' AND v.fixed_value IS NOT NULL THEN 'sql_constant'
 WHEN v.role='factor' THEN 'conditional_factor'
 WHEN v.role='resultado previo' THEN 'upstream_required'
 ELSE 'source_required' END,
 CASE WHEN v.role='constante' AND v.fixed_value IS NOT NULL THEN e.code||':'||j.value
 ELSE e.code||':'||j.value END,
 v.unit,COALESCE(v.data_origin,'Variable sin definición: requiere resolver')
 FROM formula_execution e,json_each(e.inputs_json) j
 LEFT JOIN formula_variables v ON v.code=e.code AND v.symbol=j.value;
UPDATE formula_input_bindings SET binding_type='native_reflectance',source_key=symbol
 WHERE code IN ('NDVI','EVI','SAVI','NDRE','NDMI','NBR');
UPDATE formula_input_bindings SET binding_type='native_geometry',source_key=symbol WHERE code='AREA';
UPDATE formula_input_bindings SET binding_type='native_reflectance',source_key=CASE symbol WHEN 'NIR' THEN 'B08' ELSE 'B04' END WHERE code='USGS-MSAVI';
UPDATE formula_input_bindings SET binding_type='native_reflectance',source_key=CASE symbol WHEN 'SWIR1' THEN 'B11' ELSE 'B12' END WHERE code='USGS-NBR2';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='NDVI' WHERE code='WAPOR-FPAR' AND symbol='NDVI';
UPDATE formula_input_bindings SET binding_type='temporal_pair',source_key=symbol WHERE code IN ('DELTA-NDVI','DELTA-EVI','DELTA-SAVI','DELTA-NDRE','DELTA-NDMI','DELTA-NBR');
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GEDI-01' WHERE code IN ('GEDI-02','GEDI-03') AND symbol='x';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GEDI-04' WHERE code IN ('GEDI-05','GEDI-06','GEDI-07') AND symbol='yhat';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='CLMS-GDMP' WHERE code IN ('CLMS-DMP','CLMS-GPP') AND symbol='GDMP';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='CLMS-DMP' WHERE code='CLMS-NPP' AND symbol='DMP';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='NOAA-VCI' WHERE code='NOAA-VHI' AND symbol='VCI';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='NOAA-TCI' WHERE code='NOAA-VHI' AND symbol='TCI';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='AQUACROP-B' WHERE code='AQUACROP-Y' AND symbol='B';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='EXACT-V7-10' WHERE code='EXACT-V7-09' AND symbol='EFOA';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='EXACT-V7-09' WHERE code='EXACT-V7-08' AND symbol='EF_i';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GS-02' WHERE code='GS-01' AND symbol='delta_C_SOC';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GS-AR-02' WHERE code='GS-03' AND symbol='AGB_CO2';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GR-12' WHERE code='GR-11' AND symbol='EF_BL';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GR-13' WHERE code='GR-11' AND symbol='EF_P';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='GR-11' WHERE code='GR-09S' AND symbol='EF_ER';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='VR-20' WHERE code='VR-19' AND symbol='FSN';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='VR-21' WHERE code='VR-19' AND symbol='FON';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='VR-22' WHERE code IN ('VR-19','EXACT-V7-06') AND symbol='FCR' AND code='VR-19';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='VM0047-03' WHERE code='VM0047-02' AND symbol='delta_CW';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='VM0047-02' WHERE code='VM0047-01' AND symbol='delta_CB';
UPDATE formula_input_bindings SET binding_type='own_stock_required',source_key='registered_own_AGBD' WHERE code='BIOMASA' AND symbol='AGBD';
UPDATE formula_input_bindings SET binding_type='own_stock_required',source_key='registered_own_B' WHERE code IN ('CARBONO','CO2-DIRECTO') AND symbol='B';
UPDATE formula_input_bindings SET binding_type='derived_same_support',source_key='CARBONO' WHERE code='CO2' AND symbol='C';
UPDATE formula_input_bindings SET binding_type='own_stock_required',source_key='registered_own_B_i' WHERE code='TOTAL';
UPDATE formula_input_bindings SET binding_type='own_stock_required',source_key=symbol WHERE code IN ('DELTA-B','DELTA-CO2');
CREATE TABLE IF NOT EXISTS formula_input_observations (
 run_id TEXT NOT NULL REFERENCES formula_execution_runs(run_id), code TEXT NOT NULL,
 support_id TEXT NOT NULL, symbol TEXT NOT NULL, value_json TEXT NOT NULL, unit TEXT,
 source_ref TEXT NOT NULL, PRIMARY KEY(run_id,code,support_id,symbol),
 FOREIGN KEY(code,symbol) REFERENCES formula_input_bindings(code,symbol));
COMMIT;
