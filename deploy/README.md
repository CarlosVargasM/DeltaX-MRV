# Private shared archive gateway

The two central authorities run under the same private origin, with MRV at /mrv and EarthEngine at /earthengine. This is not a new data-acquisition engine. The verified existing artifacts are mounted read-only, and consumer HTML receives the central API URLs via /config.js. No satellite provider is contacted by the gateway. Do not publish SQL archives or expose the unauthenticated local gateway.

1. Check out DeltaX-MRV and DeltaX-EarthEngine side by side.
2. Run `bash deploy/restore_existing_archives.sh` with authenticated GitHub CLI access; this restores three already recovered, SHA-256-verified artifacts.
3. Install `python -m pip install -r deploy/requirements-archive.txt`.
4. Set optional DELTAX_SATELLITE_UI, DELTAX_TERRITORY3D_UI, DELTAX_NATURALRESOURCES_UI, DELTAX_CLIMATE_UI and DELTAX_FORECAST_UI to their actual existing web directories. Run `python deploy/private_archive_gateway.py`.
5. Test http://127.0.0.1:8765/health and the relevant /apps/ route. A production deployment requires an authorized private server with authentication and HTTPS. GitHub Pages cannot execute this service.

Existing local HTTP verification: MRV one real L2A scene, 32 original records for SV-01 with verified payload hashes; EarthEngine two real L2A scenes, elevation for all three Panama areas, 4878 native DEM records for one territory. Outside-area point returned null. Exact CHIRPS3 RNL and NASA POWER solar archives remain unmounted; return 503, never substitute or acquire directly. Only the three checked partitions are configured by default, not the full four-country historical archive.
