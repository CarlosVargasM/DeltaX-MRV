# Direct central archive access

MRV and EarthEngine are the central satellite data authorities. Consumers use their existing read-only APIs directly through DELTAX_MRV_API and DELTAX_EARTHENGINE_API. The shared gateway has been removed. Configure these variables with the actual authorized service origins; do not assume a localhost service is reachable from GitHub Actions.

MRV: engine/satellite_archive_api.py. EarthEngine: archive_api.py in DeltaX-EarthEngine. Use the existing centrally mounted SQL archives and filter by territory, product and available observation metadata. Do not create per-territory databases or contact satellite providers.

The historical restore script is retained for provenance, not as a current production deployment instruction. Do not restore purged datasets. Keep SQL private and use authorized authenticated access. Verify the current archive scope and actual API response before declaring a consumer operational.

## Verified existing archive access
MRV run 49127238029 contains the four existing Step 13 SQL artifacts for September–December 2026. Verification run 49892934753 successfully queried SV-05 using satellite_observations.id = satellite_observation_territories.observation_id and territory_id as a filter. All payload SHA-256 hashes passed. Consumers may execute read-only queries in the authorized MRV execution environment using existing artifacts; no gateway, new database or satellite acquisition is required. Verify current master geometry before use. EarthEngine remains the other central authority; use its existing authorized archive access, not MRV's schema for EarthEngine.

The CoffeeProbability read-only consumer was also exercised successfully in all four monthly jobs of MRV run 49894825137. This verifies MRV archive consumption, not EarthEngine connectivity or coffee classification.
