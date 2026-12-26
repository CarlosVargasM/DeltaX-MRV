-- SQL071: autorización expresa del usuario 2026-12-26. Solo cambia el origen de las coordenadas.
-- El maestro de cooperativas ya no las incluye; están en el de geometrías.
-- No cambia fuente satelital, periodo, fórmulas, hectáreas ni número de cooperativas.
BEGIN;
DROP TRIGGER task7_policy_no_update;
INSERT INTO task7_policy VALUES('reference_registry','https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Geometries.json');
UPDATE task7_policy SET value='2026-12-26-v3' WHERE parameter='version';
ALTER TABLE task7_areas ADD COLUMN reference_sha256 TEXT;
CREATE TRIGGER task7_policy_no_update BEFORE UPDATE ON task7_policy BEGIN SELECT RAISE(ABORT,'Task 7 policy: explicit authorization and versioned migration required'); END;
COMMIT;
