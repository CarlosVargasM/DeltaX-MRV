# Direct central archive access

MRV and EarthEngine are the central satellite data authorities. Consumers use their existing read-only APIs directly through DELTAX_MRV_API and DELTAX_EARTHENGINE_API. The shared gateway has been removed. Configure these variables with the actual authorized service origins; do not assume a localhost service is reachable from GitHub Actions.

MRV: engine/satellite_archive_api.py. EarthEngine: archive_api.py in DeltaX-EarthEngine. Use the existing centrally mounted SQL archives and filter by territory, product and available observation metadata. Do not create per-territory databases or contact satellite providers.

The historical restore script is retained for provenance, not as a current production deployment instruction. Do not restore purged datasets. Keep SQL private and use authorized authenticated access. Verify the current archive scope and actual API response before declaring a consumer operational.
