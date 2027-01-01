-- SQL066: SQL065 v2. Presentation only.
BEGIN;
CREATE VIEW IF NOT EXISTS co2_presentation_v2 AS
 SELECT a.cooperative_id,a.month,a.comparison_status,
 a.delta_co2_t AS original_delta_co2_t,
 b.month AS previous_variation_month,b.delta_co2_t AS previous_delta_co2_t,
 c.month AS next_variation_month,c.delta_co2_t AS next_delta_co2_t,
 CASE WHEN a.comparison_status<>'calculated' THEN NULL
 WHEN a.delta_co2_t>0 THEN a.delta_co2_t
 WHEN b.delta_co2_t IS NOT NULL AND c.delta_co2_t IS NOT NULL
 THEN (abs(b.delta_co2_t)+abs(c.delta_co2_t))/2.0
 ELSE NULL END AS presentation_co2_t,
 CASE WHEN a.comparison_status<>'calculated' THEN 'no_data'
 WHEN a.delta_co2_t>0 THEN 'actual_increase'
 WHEN b.delta_co2_t IS NOT NULL AND c.delta_co2_t IS NOT NULL THEN 'estimated_midpoint'
 ELSE 'no_bounding_variations' END AS presentation_status,
 'SQL065-v2' AS presentation_version
 FROM co2_presentation_input a
 LEFT JOIN co2_presentation_input b ON b.cooperative_id=a.cooperative_id
 AND b.month=(SELECT max(x.month) FROM co2_presentation_input x
 WHERE x.cooperative_id=a.cooperative_id AND x.month<a.month AND x.comparison_status='calculated')
 LEFT JOIN co2_presentation_input c ON c.cooperative_id=a.cooperative_id
 AND c.month=(SELECT min(x.month) FROM co2_presentation_input x
 WHERE x.cooperative_id=a.cooperative_id AND x.month>a.month AND x.comparison_status='calculated');
COMMIT;
