# Independent MRV / EarthEngine archive crosswalk

Both engines and SQL stores remain independent. This is a schema-level mapping, not an executed synchronization.

| EarthEngine | MRV | Mapping |
|---|---|---|
| territory.id, geometry | territories; satellite_observation_territories | Match master territory ID and verify canonical geometry/hash; never overwrite master |
| acquisition.source, asset, stamp, collection, metadata | sources, product_versions, acquisitions | Map provider product identity and version explicitly; convert epoch milliseconds to UTC only when known; preserve original identifier and metadata |
| grid.id, crs, transform | spatial_supports | Preserve CRS, affine transform, native grid and pixel indexing |
| variable.source, asset, band, grid, dtype | product_variables, spatial_supports | Match native variable, units, dtype, processing level, scale and offset; unknown metadata stays unknown |
| observation.territory, source, asset, band, grid, col, row, value, valid | satellite_observations, satellite_observation_territories | Decode/encode native blocks losslessly; preserve pixel coordinates, masks, numeric precision, provenance and territorial associations |
| progress | ingestion_runs and observation coverage | Compare expected/valid counts and status; not a direct row mapping |

MRV-specific platform, sensor, asset, checksum, encoding and ingestion metadata must remain intact. EarthEngine-specific progress and grid records must remain intact. MRV native observations are immutable; conflicts require explicit versioning, not updates.

Compare canonical provider identity, version, variable, native spatial support, coordinate and timestamp before copying. Do not infer missing metadata, equate aggregates with pixels, or treat missing/invalid values as zero. Keep an explicit unresolved mapping report. Verify source and target integrity, geometry, payload checksums, counts and round-trip equality on copies before publishing. No provider downloads, master changes or destructive SQL are authorized by this mapping. Actual mounted archive coverage and bidirectional synchronization remain unverified.
