BEGIN;
CREATE TABLE IF NOT EXISTS coffee_shade_parameters(code TEXT PRIMARY KEY,parameter TEXT UNIQUE NOT NULL,value TEXT NOT NULL,criterion TEXT NOT NULL);
INSERT OR IGNORE INTO coffee_shade_parameters VALUES
('SH-01','reference_labels','{"Cafe bajo sombra":"cafe_bajo_sombra","Cafe sin sombra":"cafe_sin_sombra"}','Use existing MARN labels and archived signatures, without new species classes.'),
('SH-02','scope','PILOT-10HA_cafe_only','Only observed coffee support classified in step 3. Preserve prior steps and separate no_data.'),
('SH-03','method','nearest_standardized_signature','Experimental DeltaX adaptation of CCAD-GIZ approach; reuse archived six-index signatures and training scale. No arbitrary thresholds.'),
('SH-04','validation','same_archived_split','Compare historical reference polygons; report empty test set as null. No assertion of shade coverage from spectral similarity alone.'),
('SH-05','context','complementary_nonblocking','SQL 039 remains optional. Do not invent missing data or block processing for confirmed absence.'),
('SH-06','status','experimental_only','Do not certify classification or advance to step 5 on unvalidated shade result.');
COMMIT;
