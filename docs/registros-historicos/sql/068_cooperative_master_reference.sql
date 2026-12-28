-- Authorized change of roster reference only, 2026-12-12.
BEGIN;
DROP TRIGGER task7_policy_no_update;
UPDATE task7_policy SET value='https://raw.githubusercontent.com/CarlosVargasM/DeltaX-MRV/main/engine/DeltaX-Master-Cooperatives.json' WHERE parameter='registry';
CREATE TRIGGER task7_policy_no_update BEFORE UPDATE ON task7_policy BEGIN SELECT RAISE(ABORT,'Task 7 policy: explicit authorization and versioned migration required'); END;
COMMIT;
