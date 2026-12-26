-- The annual reference maps are published in tiles. The tile follows from the location of the
-- analysed territory, so every territory of the master is served, not only the first pilot area.
BEGIN;
DELETE FROM vegetation_type_parameters WHERE parameter='san_carlos_reference_bounds';
INSERT OR IGNORE INTO vegetation_type_parameters VALUES
('VP-31','worldcover_url_template','https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{tile}_Map.tif','Three-degree tile named after its south-west corner.','1.3'),
('VP-32','io_url_template','https://ai4edataeuwest.blob.core.windows.net/io-lulc/io-annual-lulc-v02/{tile}_{year}0101-{next_year}0101.tif','UTM zone and latitude band; signed request may be needed.','1.3');
COMMIT;
