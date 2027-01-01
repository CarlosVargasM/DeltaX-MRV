# DeltaX historical observation register v1

Approved scope: SV, PE, DO, PA; baseline 2015-06-01 inclusive to 2025-06-01 exclusive, monitoring thereafter. Every available acquisition is considered, no fixed monthly image count or mandatory annual composite. Retain acquisition-level observations, native spatial support, quality and provenance. No replacement of legacy carbon records or change of carbon models. No extrapolation to periods without observations. A null is not zero. No routine copies of original imagery; original product IDs and links remain mandatory.

The Python registry imports streaming JSONL or gzip JSONL and exports filtered records without changing their values. It does not fetch satellite measurements yet; this is the storage contract and local implementation, not a deployed shared service. Source IDs must refer to real products in production. Synthetic tests do not establish live availability. Resolve conflicts explicitly; do not overwrite originals. The native grid ID must identify the original grid and georeferencing; keep source metadata (transform, pixel origin, calibration, QA flags) in the payload or linked immutable manifest. For regional products retain actual support; do not downscale to parcel resolution.

Source inventory (candidates, territorial coverage and access to be tested independently):
- ESA Sentinel-2 L2A and USGS Landsat C2 L2: native reflectance and optical indicators. Landsat calibration: https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products ; HLS independent comparison at 30 m: https://hls.gsfc.nasa.gov/data-products/ . No artificial NDRE on Landsat.
- Sentinel-1 SAR; NASA GEDI and ICESat-2: actual radar, footprints and track segments, no historical backfill before mission data.
- Copernicus DEM: static terrain source with acquisition provenance.
- NASA SMAP, GPM IMERG, MODIS, VIIRS, ECOSTRESS, GRACE-FO, OCO-2/3, FIRMS; ESA Sentinel-5P; ERA5-Land; SoilGrids; FAO WaPOR; JRC GSW and GHSL.
- Ground measurements, agricultural practices, cadastral/administrative boundaries, population, production, market and socioeconomic records: independent non-satellite sources with their own temporal and geographic support.

A shared deployment, access control, source adapters, verified coverage, per-pixel reconstruction, and storage benchmarking remain pending. This registry does not declare eligibility for Verra or Gold Standard. Existing databases and evidence remain untouched.
