-- DeltaX: separate observed absence of aboveground vegetation from missing information.
BEGIN;
CREATE TABLE IF NOT EXISTS biomass_cover_rules (
 code TEXT PRIMARY KEY, cover TEXT NOT NULL UNIQUE, biomass_action TEXT NOT NULL CHECK(biomass_action IN ('zero','estimate','unavailable')),
 requires_independent_confirmation INTEGER NOT NULL CHECK(requires_independent_confirmation IN (0,1)),
 rule TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO biomass_cover_rules VALUES
('BC-01','water_no_vegetation','zero',1,'Agua confirmada sin vegetacion aerea viva en toda la unidad; no asignar cero a carbono del suelo, biomasa sumergida ni otros reservorios.','1.0'),
('BC-02','bare_soil','zero',1,'Suelo desnudo confirmado sin vegetacion aerea viva ni cobertura mixta; no asignar cero a carbono del suelo o madera muerta.','1.0'),
('BC-03','vegetation','estimate',1,'Usar modelo o medicion validada y aplicable; conservar incertidumbre.','1.0'),
('BC-04','dry_vegetation','estimate',1,'Vegetacion seca o muerta: distinguir biomasa viva de materia muerta; no asignar cero por signo del indice.','1.0'),
('BC-05','burned','estimate',1,'Evaluar biomasa viva remanente y cambios; no asumir ausencia total.','1.0'),
('BC-06','cloud_shadow','unavailable',0,'Medicion contaminada; excluir del calculo, no confundir con cero.','1.0'),
('BC-07','unknown','unavailable',0,'Cobertura no confirmada o informacion insuficiente: pendiente de revision.','1.0'),
('BC-08','mixed','estimate',1,'Estimar con modelo validado para fracciones de cobertura; no asignar cero a toda la unidad.','1.0'),
('BC-09','nodata','unavailable',0,'Sin observacion util; no asignar cero.','1.0');
CREATE TABLE IF NOT EXISTS biomass_cover_transitions (
 code TEXT PRIMARY KEY, previous_cover TEXT NOT NULL, current_cover TEXT NOT NULL, interpretation TEXT NOT NULL
);
INSERT OR IGNORE INTO biomass_cover_transitions VALUES
('BT-01','bare_soil','vegetation','Posible crecimiento o establecimiento de vegetacion; cuantificar con datos comparables.'),
('BT-02','vegetation','bare_soil','Posible perdida de biomasa viva; conservar medicion cero confirmada.'),
('BT-03','vegetation','water_no_vegetation','Posible inundacion o cambio de cobertura; verificar perdida o desplazamiento.'),
('BT-04','bare_soil','bare_soil','Sin biomasa aerea viva detectable si ambas clasificaciones se confirmaron.');
COMMIT;
