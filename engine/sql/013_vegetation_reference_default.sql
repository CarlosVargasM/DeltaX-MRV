BEGIN;
INSERT OR IGNORE INTO vegetation_type_parameters VALUES
('VP-22','io_tested_year','2023','Year of actual IO raster obtained via catalog, not publication date.','1.2'),
('VP-23','io_tested_url','https://ai4edataeuwest.blob.core.windows.net/io-lulc/io-annual-lulc-v02/16P_20230101-20240101.tif','Successfully read 19937 parcel centers; signed request may be needed.','1.2'),
('VP-24','san_carlos_reference_bounds','[-88.5,13.4,-87.9,14.05]','Internal pilot geographic scope in WGS84; automatically enable dated proxy maps only within this area.','1.2'),
('VP-25','io_sign_endpoint','https://planetarycomputer.microsoft.com/api/sas/v1/sign','Short-lived authenticated asset URL; never save signed query string.','1.2');
COMMIT;
