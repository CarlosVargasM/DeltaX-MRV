# Piloto de control de nubosidad — San Carlos

Fecha: 30-11-2026. Estado: ejecución iniciada, resultado aún no verificado.

- Escena L2A: S2B_T16PCA_20260311T162633_L2A.
- Parcela FTW candidata: 81ac2574-8243-5728-a0e6-c058a07573b8; 0,7134 ha.
- Entrada: data/demo/parcel-indicators.geojson, primera parcela; selección de conveniencia, no muestra representativa.
- Método: s2cloudless 1.7.3, diez bandas L1C de la misma adquisición, órbita y cuadrícula; escala y desplazamientos radiométricos de metadatos L1C.
- Fuente de datos L1C: conjunto público gcp-public-data-sentinel-2. No se sustituye por otra fecha o por probabilidad Sen2Cor. Disponibilidad efectiva pendiente de confirmar.
- Comparación: mismos píxeles y escena, máscara SCL original versus máscara complementaria con parámetros SQL v1.3/1.4. Resolución de probabilidad 10 m; exclusión conservadora para indicadores de 20 m.
- Código: engine/cloud_pilot.py.
- Ejecución: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46531261691.
- Evidencia esperada: artefacto san-carlos-cloud-pilot (cloud-pilot.json, probability.tif, manifest.json si disponibles). El piloto resume los seis indicadores y conteos de exclusión; no constituye una auditoría individual completa ni validación local independiente.
- No activar globalmente ni reprocesar la serie histórica hasta revisar evidencia real, casos con nubosidad y sombras, y trazabilidad píxel por píxel.

Fuente del modelo: https://github.com/sentinel-hub/sentinel2-cloud-detector
