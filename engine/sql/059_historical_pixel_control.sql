-- Historical observation evidence; no new thresholds or biomass factors.
CREATE TABLE IF NOT EXISTS history_scene(
 scene TEXT NOT NULL, day TEXT NOT NULL, indicator TEXT NOT NULL,
 status TEXT NOT NULL, source_sha256 TEXT, PRIMARY KEY(scene,indicator));
CREATE TABLE IF NOT EXISTS history_pixel(
 scene TEXT NOT NULL, day TEXT NOT NULL, indicator TEXT NOT NULL,
 native_support TEXT NOT NULL, row INTEGER NOT NULL, col INTEGER NOT NULL,
 scl INTEGER, raw_value REAL, value REAL, status TEXT NOT NULL,
 PRIMARY KEY(scene,indicator,native_support),
 FOREIGN KEY(scene,indicator) REFERENCES history_scene(scene,indicator));
CREATE INDEX IF NOT EXISTS history_lookup ON history_pixel(indicator,native_support,day);
-- Comparable calendar months, exact same native grid and location, no averaging.
-- No negative original indicators; signed differences remain evidence.
CREATE VIEW IF NOT EXISTS history_seasonal_pairs AS
 SELECT a.indicator,a.native_support,a.scene initial_scene,b.scene final_scene,
 a.day initial_date,b.day final_date,a.value initial_value,b.value final_value,
 b.value-a.value delta
 FROM history_pixel a JOIN history_pixel b
 ON a.indicator=b.indicator AND a.native_support=b.native_support
 AND substr(a.day,6,2)=substr(b.day,6,2) AND substr(a.day,1,4)<substr(b.day,1,4)
 WHERE a.status='observed' AND b.status='observed';
