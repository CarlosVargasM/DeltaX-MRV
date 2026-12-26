# Resultados históricos de la primera demostración

Mediciones de 247 parcelas FTW (199,29 ha) hechas el 29 y 30 de noviembre de 2026, antes de que existiera el maestro de territorios.

- No son el ámbito de ninguna cooperativa y no alimentan ninguna página ni consulta. Los motores y flujos toman las parcelas del maestro con `engine/master_aoi.py --format parcels`.
- Se conservan porque la serie mensual de cinco años no está en otro archivo y DeltaX-AI la cita en su comparación de modelos.
- Cinco comprobaciones de método (`audit_negative_indices.py`, `cloud_pilot.py`, `coverage_calibration_pilot.py`, `mandatory_coverage_pilot.py` y `vegetation-engine-check.yml`) usan la primera parcela con su escena Sentinel-2 fija, para poder repetir el mismo cálculo. `regional_proxy_calibration.py` usa el conjunto con una escena de 2021.
