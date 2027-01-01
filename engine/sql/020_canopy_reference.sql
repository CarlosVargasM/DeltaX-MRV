BEGIN;
CREATE TABLE IF NOT EXISTS canopy_reference_parameters (
 code TEXT PRIMARY KEY, parameter TEXT NOT NULL UNIQUE, value TEXT NOT NULL, source_ref TEXT NOT NULL, criterion TEXT NOT NULL
);
INSERT OR IGNORE INTO canopy_reference_parameters VALUES
('CH-01','eth_file_share','https://libdrive.ethz.ch/index.php/s/cO8or7iOe5dT2Rt/download','https://doi.org/10.3929/ethz-b-000609802','Public direct raster access; verify file before use.'),
('CH-02','eth_year','2020','https://doi.org/10.3929/ethz-b-000609802','Historical model only; not current height or field measurement.'),
('CH-03','eth_native_pixel_degrees','0.0000833333333333','https://doi.org/10.1038/s41559-023-02206-6','Geographic grid; nominal 10m, ground dimensions vary.'),
('CH-04','eth_nodata','255','https://doi.org/10.3929/ethz-b-000609802','Exclude nodata; never substitute zero.'),
('CH-05','eth_license','CC BY 4.0','https://doi.org/10.3929/ethz-b-000609802','Attribute Lang, Jetz, Schindler and Wegner (2023).'),
('CH-06','earth_engine_operational_gate','commercial_authorization_required','https://developers.google.com/earth-engine/guides/transition_to_commercial','Do not use noncommercial account for startup product or demonstration work. No paid plan without explicit approval.'),
('CH-07','canopy_reference_use','historical_context_only','https://doi.org/10.1038/s41559-023-02206-6','Height not proof of species, biomass, zero biomass or present-day cover.');
COMMIT;
