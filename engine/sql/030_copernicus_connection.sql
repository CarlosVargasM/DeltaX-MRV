BEGIN;
CREATE TABLE IF NOT EXISTS copernicus_connection_parameters (
 code TEXT PRIMARY KEY, parameter TEXT UNIQUE NOT NULL, value TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO copernicus_connection_parameters VALUES
('CDSE-01','token_url','https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token','Official OAuth2 endpoint.'),
('CDSE-02','catalog_url','https://sh.dataspace.copernicus.eu/catalog/v1/search','Official authenticated Sentinel Hub STAC search.'),
('CDSE-03','client_id_env','COPERNICUS_CLIENT_ID','GitHub Actions secret, never persisted in SQL or logs.'),
('CDSE-04','client_secret_env','COPERNICUS_CLIENT_SECRET','GitHub Actions secret, never persisted in SQL or logs.'),
('CDSE-05','collection','sentinel-2-l2a','Read only catalog access for PILOT-10HA.'),
('CDSE-06','start','2026-02-04','Existing pilot dates; no reprocessing.'),
('CDSE-07','end','2026-03-01','Existing pilot dates; no reprocessing.'),
('CDSE-08','limit','10','Bounded catalog metadata query, no Process API jobs.'),
('CDSE-09','credential_expiry','2027-03-02','Expiry displayed during user registration; verify renewal before date.'),
('CDSE-10','cost_policy','no_paid_services','No paid requests, no processing jobs, no purchases.');
INSERT OR IGNORE INTO source_access_register VALUES
('SA-06','Copernicus Data Space Sentinel Hub','https://sh.dataspace.copernicus.eu/','credentials_configured_user_report','Test OAuth and actual catalog access without exposing credentials.',1,'2026-12-02','User confirmed secrets created in GitHub');
COMMIT;
