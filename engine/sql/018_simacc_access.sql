BEGIN;
INSERT OR IGNORE INTO source_access_register VALUES
('SA-05','MARN SIMACC API','https://simacc.ambiente.gob.sv/api/documentation','external_access_denied','Compare authorized browser GET against GitHub HTTP 403; request read-only institutional access and supported renewal procedure. Do not bypass restrictions.',2,'2026-12-01','https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46678684633');
INSERT OR IGNORE INTO source_access_events VALUES
('SAE-03','SA-05','2026-12-01','external_access_denied','User obtained JWT and GitHub secret present. Public specification and authorized GET /api/v1/data returned HTTP 403. Unverified JWT expiry claim 2026-12-01T16:21:06Z; no data downloaded. Cause not established.','https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46678684633');
COMMIT;
