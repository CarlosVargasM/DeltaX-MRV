# Piloto de control de nubosidad — San Carlos

Fecha: 30-11-2026. Estado: ejecución real completada; validación local independiente pendiente.

- Escena L2A: S2B_T16PCA_20260311T162633_L2A.
- Parcela FTW candidata: 81ac2574-8243-5728-a0e6-c058a07573b8; 0,7134 ha.
- Entrada del ensayo original: primera parcela de una muestra retirada (las parcelas siguen en el maestro, SV-05); selección de conveniencia, no muestra representativa.
- Método: s2cloudless 1.7.3, diez bandas L1C de la misma adquisición, órbita y cuadrícula; escala y desplazamientos radiométricos de metadatos L1C.
- Fuente de datos L1C: conjunto público gcp-public-data-sentinel-2. No se sustituye por otra fecha o por probabilidad Sen2Cor. Disponibilidad efectiva confirmada para esta adquisición.
- Comparación: mismos píxeles y escena, máscara SCL original versus máscara complementaria con parámetros SQL v1.3/1.4. Resolución de probabilidad 10 m; exclusión conservadora para indicadores de 20 m.
- Código: engine/cloud_pilot.py.
- Ejecución: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46531261691.
- Evidencia esperada: artefacto san-carlos-cloud-pilot (cloud-pilot.json, probability.tif, manifest.json si disponibles). El piloto resume los seis indicadores y conteos de exclusión; no constituye una auditoría individual completa ni validación local independiente.
- No activar globalmente ni reprocesar la serie histórica hasta revisar evidencia real, casos con nubosidad y sombras, y trazabilidad píxel por píxel.

Fuente del modelo: https://github.com/sentinel-hub/sentinel2-cloud-detector

## Resultado de ejecución

- GitHub Actions: éxito; artefacto 15431982024, ZIP con manifest.json, cloud-pilot.json y probability.tif. SHA-256 comprobado: da6b2b46d500eadb5c43f49f59231978f1b89acd617b78e6fef54e9b5650a33f.
- Producto L1C: S2B_MSIL1C_20260311T160959_N0512_R140_T16PCA_20260311T212151.SAFE.
- Probabilidad: 58.080 píxeles de contexto válidos; mínimo 0,158773 %, máximo 45,670597 %. Sin exclusiones EXC-11/12/13 ni píxeles no evaluados en la parcela.

| Indicador | Píxeles SCL | Píxeles piloto | Media antes y después |
|---|---:|---:|---:|
| NDVI | 74 | 74 | 0,3104157448 |
| EVI | 74 | 74 | 0,1883520335 |
| SAVI | 74 | 74 | 0,1957748532 |
| NDRE | 18 | 18 | 0,2097877711 |
| NDMI | 18 | 18 | -0,3015864789 |
| NBR | 18 | 18 | -0,1472538859 |

La escena no permite validar detección positiva de contaminación por nubes o sombras. Los negativos NDMI/NBR no se explican por estos filtros en esta prueba. Pendientes: escena con contaminación comprobable, auditoría individual de bandas y validación independiente. El metadato del piloto declara versión 1.3 aunque SQL contiene la corrección de atribución 1.4; corregir trazabilidad de versión antes de la activación general. No se reprocesó la serie histórica.
