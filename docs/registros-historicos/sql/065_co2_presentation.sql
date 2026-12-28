-- SQL065, v1: authorized 2026-12-08. Presentation only; SQL056/064 unchanged.
BEGIN;
CREATE TABLE IF NOT EXISTS co2_presentation_input (
 cooperative_id TEXT NOT NULL REFERENCES cooperative_registry(id),
 month TEXT NOT NULL CHECK(month BETWEEN '2025-12' AND '2026-12'),
 comparison_status TEXT NOT NULL,
 delta_co2_t REAL,
 PRIMARY KEY(cooperative_id,month),
 CHECK((comparison_status='calculated' AND delta_co2_t IS NOT NULL)
 OR (comparison_status<>'calculated' AND delta_co2_t IS NULL))
);
CREATE VIEW IF NOT EXISTS co2_presentation_v1 AS
 SELECT a.cooperative_id,a.month,a.comparison_status,
 a.delta_co2_t AS original_delta_co2_t,
 b.delta_co2_t AS previous_delta_co2_t,
 CASE WHEN a.comparison_status<>'calculated' THEN NULL
 WHEN a.delta_co2_t>0 THEN a.delta_co2_t
 WHEN b.comparison_status='calculated' THEN (a.delta_co2_t+b.delta_co2_t)/2.0
 ELSE NULL END AS presentation_co2_t,
 CASE WHEN a.comparison_status<>'calculated' THEN 'no_data'
 WHEN a.delta_co2_t>0 THEN 'actual_increase'
 WHEN b.comparison_status='calculated' THEN 'estimated_midpoint'
 ELSE 'no_previous_variation' END AS presentation_status,
 'SQL065-v1' AS presentation_version
 FROM co2_presentation_input a LEFT JOIN co2_presentation_input b
 ON b.cooperative_id=a.cooperative_id
 AND b.month=strftime('%Y-%m',date(a.month||'-01','-1 month'));
COMMIT;
-- Signed midpoint of adjacent original variations, never stock levels or recursively smoothed values.
-- A negative midpoint is an estimate, not an increase. Never use this view for saleable credits.
