-- DeltaX: compulsory coverage gate; screening is not independent validation.
BEGIN;
CREATE TABLE IF NOT EXISTS coverage_screen_classes (
 code TEXT PRIMARY KEY, scl_code INTEGER NOT NULL UNIQUE CHECK(scl_code BETWEEN 0 AND 11),
 candidate TEXT NOT NULL, observation_status TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO coverage_screen_classes VALUES
('CS-00',0,'nodata','unavailable','1.0'),
('CS-01',1,'defective','unavailable','1.0'),
('CS-02',2,'dark_or_topographic_shadow','unavailable','1.0'),
('CS-03',3,'cloud_shadow','unavailable','1.0'),
('CS-04',4,'vegetation_candidate','review_pending','1.0'),
('CS-05',5,'nonvegetated_or_sparse_candidate','review_pending','1.0'),
('CS-06',6,'water_candidate','review_pending','1.0'),
('CS-07',7,'unclassified','review_pending','1.0'),
('CS-08',8,'cloud_medium','unavailable','1.0'),
('CS-09',9,'cloud_high','unavailable','1.0'),
('CS-10',10,'cirrus','unavailable','1.0'),
('CS-11',11,'snow_ice_candidate','review_pending','1.0');
CREATE TABLE IF NOT EXISTS coverage_gate_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL, version TEXT NOT NULL
);
INSERT OR IGNORE INTO coverage_gate_parameters VALUES
('CG-01','required','true','Every in-parcel native grid pixel, irrespective of index sign; missing SCL is unknown.','1.0'),
('CG-02','scl_native_m','20','10m index grids may inherit SCL context, not an independent 10m classification.','1.0'),
('CG-03','require_independent_evidence','true','SCL, index sign, historic maps and OSM hints alone do not verify current cover.','1.0'),
('CG-04','require_full_quality','true','Cloud residual/shadow and radiometry must be validated before verified stock.','1.0'),
('CG-05','require_full_unit_for_zero','true','Only independently confirmed absence of living aboveground vegetation across the unit permits zero.','1.0'),
('CG-06','require_approved_model','true','No verified biomass or CO2 estimate without a validated applicable model or measurement.','1.0'),
('CG-07','allow_exploratory_by_default','true','Exploratory outputs are permitted without opt-in and must be labelled nonverified.','1.0'),
('CG-08','approved_model_status','none','San Carlos NDVI and six-index models rejected; no approved model registered.','1.0'),
('CG-09','unavailable_policy','null','Unknown/missing coverage, cloud or unvalidated model: null, never zero.','1.0'),
('CG-10','historical_reference_year','2021','WorldCover historical proxy; no current confirmation or automatic zero.','1.0');
UPDATE coverage_gate_parameters SET value='true', criterion='Exploratory outputs are permitted without opt-in and must be labelled nonverified.' WHERE code='CG-07';
CREATE TABLE IF NOT EXISTS coverage_reference_sources (
 code TEXT PRIMARY KEY, source TEXT NOT NULL, spatial_support TEXT NOT NULL, role TEXT NOT NULL, url TEXT NOT NULL
);
INSERT OR IGNORE INTO coverage_reference_sources VALUES
('CR-01','Sentinel-2 L2A SCL','20 m','Initial scene classification; not ground truth','https://sentiwiki.copernicus.eu/web/s2-processing'),
('CR-02','ESA WorldCover 2021','10 m','Historic proxy; detect conflicting or mixed historical classes','https://esa-worldcover.org/en/data-access'),
('CR-03','OpenStreetMap','Mapped vector geometry; variable completeness','Building, parking and road hints; line center not road width; absence not evidence','https://www.openstreetmap.org/'),
('CR-04','Independent dated high-resolution image or ground survey','As acquired','Verification of living vegetation presence/absence and fractions','https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/');
INSERT OR IGNORE INTO biomass_cover_rules VALUES
('BC-10','building_no_vegetation','zero',1,'Techo o construcción sin vegetación aérea viva confirmada en toda la unidad.','1.0'),
('BC-11','parking_unpaved','zero',1,'Estacionamiento de tierra sin vegetación aérea viva confirmada en toda la unidad.','1.0'),
('BC-12','parking_paved','zero',1,'Estacionamiento pavimentado sin vegetación aérea viva confirmada en toda la unidad.','1.0'),
('BC-13','road_unpaved','zero',1,'Camino de tierra sin vegetación aérea viva confirmada en toda la unidad.','1.0'),
('BC-14','road_paved','zero',1,'Camino pavimentado sin vegetación aérea viva confirmada en toda la unidad.','1.0'),
('BC-15','other_impervious_no_vegetation','zero',1,'Superficie impermeable sin vegetación aérea viva confirmada en toda la unidad.','1.0');
COMMIT;
