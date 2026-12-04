-- Control conjunto sobre el soporte de biomasa, sin alterar SQL056 ni exclusiones.
CREATE TABLE IF NOT EXISTS joint_control_rules(code TEXT PRIMARY KEY,rule TEXT NOT NULL);
INSERT OR REPLACE INTO joint_control_rules VALUES
('JC-01','Relacionar cada variacion firmada de biomasa y CO2 con los seis indicadores de ambas fechas; misma huella fisica y CRS.'),
('JC-02','Un indicador de resolucion mas gruesa solo aporta contexto si contiene completamente el pixel NDVI; no interpolar ni desagregar.'),
('JC-03','Conservar las variaciones positivas, negativas y nulas; la ausencia de contexto no cambia la estimacion.'),
('JC-04','Comparar cada indicador con el rango observado del mismo mes de anos previos; rango descriptivo, no intervalo de confianza.'),
('JC-05','No inferir perdida real de materia seca, estres hidrico ni incendio a partir de la sola concordancia espectral. Sin nuevos factores.'),
('JC-06','Cuadrar las diferencias y hectareas con los resultados originales; conservar trazabilidad de ambas escenas.');
CREATE TABLE IF NOT EXISTS joint_pixel_validation(
 month TEXT NOT NULL, initial_scene TEXT NOT NULL, final_scene TEXT NOT NULL,
 support_id TEXT NOT NULL, area_ha REAL NOT NULL, delta_biomass_t REAL NOT NULL,
 delta_co2_t REAL NOT NULL, ndvi_initial REAL NOT NULL, ndvi_final REAL NOT NULL,
 initial_context_json TEXT NOT NULL, final_context_json TEXT NOT NULL,
 direction_json TEXT NOT NULL, complete_context INTEGER NOT NULL,
 PRIMARY KEY(month,support_id));
