-- Access dependencies, 2026-12-01. No credential material.
BEGIN;
CREATE TABLE IF NOT EXISTS source_access_register (
 code TEXT PRIMARY KEY, source TEXT NOT NULL, url TEXT NOT NULL, status TEXT NOT NULL,
 next_action TEXT NOT NULL, priority INTEGER NOT NULL, recorded_date TEXT NOT NULL,
 evidence_ref TEXT NOT NULL
);
INSERT OR IGNORE INTO source_access_register VALUES
('SA-01','Google Earth Engine','https://earthengine.google.com/','connection_verified','Read research coffee probability pixels; noncommercial eligibility must remain valid.',0,'2026-12-01','https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46652660965'),
('SA-02','NASA Earthdata GEDI and ICESat-2','https://urs.earthdata.nasa.gov/users/new','pending','Authorize direct data access and test actual footprint retrieval. No passwords in repository.',1,'2026-12-01','User confirmed pending access list'),
('SA-03','MARN specific coffee mapping','https://services9.arcgis.com/fddoXteKcs9epFNO/ArcGIS/rest/services/Cobertura_de_caf%C3%A9_en_El_Salvador/FeatureServer','pending','Identify service administrator and request authorized read access.',2,'2026-12-01','Prior service query required authentication'),
('SA-04','MARN National Forest Inventory','https://www.ambiente.gob.sv/servicios/inventarionacionalbosques/','pending','Request georeferenced field observations, sampling dates, methods and permitted use.',3,'2026-12-01','User confirmed pending access list');
COMMIT;
