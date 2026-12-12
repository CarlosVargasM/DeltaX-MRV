-- SQL067: autorizacion expresa del usuario 2026-12-09. Inicio diciembre 2024.
-- Ejecutar una sola vez desde initialize; conservar todas las observaciones existentes.
BEGIN;
DROP TRIGGER task7_policy_no_update;
DROP TRIGGER task7_policy_no_delete;
CREATE TABLE task7_monthly_v2(cooperative_id TEXT NOT NULL REFERENCES task7_areas(cooperative_id),month TEXT NOT NULL CHECK(month BETWEEN '2024-12' AND '2026-12'),status TEXT NOT NULL CHECK(status IN ('pending_processing','missing_area','missing_coordinates','no_data','processing_error','partial','calculated')),source TEXT NOT NULL DEFAULT 'CDSE' CHECK(source='CDSE'),product_ids_json TEXT,observation_dates_json TEXT,evidence_sha256 TEXT,summary_json TEXT,PRIMARY KEY(cooperative_id,month),CHECK(status NOT IN ('calculated','partial') OR (product_ids_json IS NOT NULL AND observation_dates_json IS NOT NULL AND evidence_sha256 IS NOT NULL AND summary_json IS NOT NULL)));
CREATE TABLE task7_pixels_v2(cooperative_id TEXT NOT NULL,month TEXT NOT NULL,product_id TEXT NOT NULL,observed_at TEXT NOT NULL,source TEXT NOT NULL CHECK(source='CDSE'),resolution_m INTEGER NOT NULL CHECK(resolution_m IN(10,20)),lat REAL NOT NULL,lon REAL NOT NULL,scl INTEGER NOT NULL REFERENCES task7_scl(code),data_mask INTEGER NOT NULL CHECK(data_mask IN(0,1)),area_ha REAL NOT NULL CHECK(area_ha>0),bands_json TEXT NOT NULL,raw_indices_json TEXT,valid_indices_json TEXT,PRIMARY KEY(cooperative_id,month,product_id,resolution_m,lat,lon),FOREIGN KEY(cooperative_id,month) REFERENCES task7_monthly_v2(cooperative_id,month));
INSERT INTO task7_monthly_v2 SELECT * FROM task7_monthly;
INSERT INTO task7_pixels_v2 SELECT * FROM task7_pixels;
DROP TABLE task7_pixels;
DROP TABLE task7_monthly;
ALTER TABLE task7_monthly_v2 RENAME TO task7_monthly;
ALTER TABLE task7_pixels_v2 RENAME TO task7_pixels;
UPDATE task7_policy SET value='2024-12' WHERE parameter='start_month';
UPDATE task7_policy SET value='2026-12-09-v2' WHERE parameter='version';
UPDATE task7_steps SET procedure='25 cooperatives, December 2024 to December 2026 inclusive; December 2026 partial until month close.' WHERE step=8;
CREATE TRIGGER task7_policy_no_update BEFORE UPDATE ON task7_policy BEGIN SELECT RAISE(ABORT,'Task 7 policy: explicit authorization and versioned migration required'); END;
CREATE TRIGGER task7_policy_no_delete BEFORE DELETE ON task7_policy BEGIN SELECT RAISE(ABORT,'Task 7 policy: explicit authorization and versioned migration required'); END;
COMMIT;
