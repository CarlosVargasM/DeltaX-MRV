BEGIN;
INSERT OR IGNORE INTO source_eligibility_policy VALUES
('SE-04','OpenStreetMap','authorized_complementary_only','Explicit user authorization 2026-12-01. Context and discrepancy detection only; never official evidence, automatic crop exclusion, biomass zero or verified height. ODbL attribution and separate storage required.','2026-12-01');
INSERT OR IGNORE INTO infrastructure_source_parameters VALUES
('IS-07','osm_role','complementary_only','Do not override official or satellite classification.','1.1'),
('IS-08','osm_license','ODbL 1.0','https://www.openstreetmap.org/copyright ; attribute © OpenStreetMap contributors; review distribution obligations.','1.1'),
('IS-09','osm_timeout_s','30','Bounded read-only Overpass request.','1.1'),
('IS-10','osm_max_bbox_degrees','0.05','Maximum width and height of pilot query; split larger public areas explicitly.','1.1'),
('IS-11','osm_max_elements','10000','Reject oversized response; never silently truncate.','1.1'),
('IS-12','osm_temporal_policy','snapshot_context_only','Object edit time is not construction date. Current snapshot not historical truth.','1.1'),
('IS-13','osm_privacy','explicit_public_bbox_only','No automatic transmission of private parcel geometries or identifiers.','1.1'),
('IS-14','osm_attribution','© OpenStreetMap contributors','https://www.openstreetmap.org/copyright','1.1');
COMMIT;
