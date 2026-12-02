BEGIN;
DELETE FROM own_carbon_runs WHERE model_id='DELTAX-RIDGE-SIX';
DELETE FROM own_carbon_models WHERE model_id='DELTAX-RIDGE-SIX';
COMMIT;
