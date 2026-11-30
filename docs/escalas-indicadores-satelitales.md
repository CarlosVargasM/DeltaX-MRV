# Escalas de referencia de los indicadores satelitales

DeltaX-MRV | Registro metodológico | 30-11-2026 | Versión 1.0

## 1. Escalas numéricas

| Código | Indicador | Mínimo | Máximo | Naturaleza de la escala | Fuente |
|---|---|---:|---:|---|---|
| ESC-01 | NDVI | -1 | +1 | Rango de referencia USGS y límite matemático de diferencia normalizada para reflectancias no negativas | F1 |
| ESC-02 | EVI | -1 | +1 | Rango válido del producto Landsat USGS; no límite matemático universal de la fórmula | F2 |
| ESC-03 | SAVI | -1 | +1 | Rango válido del producto Landsat USGS; no límite matemático universal de la fórmula | F3 |
| ESC-04 | NDRE | -1 | +1 | Límite matemático de diferencia normalizada para reflectancias no negativas y denominador positivo | F4 |
| ESC-05 | NDMI | -1 | +1 | Rango válido USGS y límite matemático de diferencia normalizada para reflectancias no negativas | F5 |
| ESC-06 | NBR | -1 | +1 | Rango válido USGS y límite matemático de diferencia normalizada para reflectancias no negativas | F6 |

Los productos Landsat USGS citados utilizan enteros de -10000 a +10000 y factor de escala 0,0001. El intervalo se expresa aquí en unidades físicas adimensionales. NASA MODIS MOD13 Collection 6.1 especifica para NDVI y EVI un intervalo válido de -0,2 a +1 (F7). No trasladar automáticamente la especificación de un producto procesado a otro sensor.

## 2. Reglas de control de calidad

- Conservar los valores originales y su procedencia; no recortar, sustituir por cero ni eliminar silenciosamente valores anómalos.
- Para NDVI, NDRE, NDMI y NBR, un valor fuera de [-1,+1] contradice el límite matemático bajo las condiciones indicadas; investigar las bandas, denominadores, máscaras y radiometría.
- Para EVI y SAVI, utilizar [-1,+1] como referencia de revisión; una salida fuera de ese intervalo no prueba por sí sola un error matemático, pero requiere revisión antes de utilizarla en cálculos ambientales.
- Un NDVI de -1 con denominador positivo implica reflectancia NIR nula y roja positiva. Es una alerta crítica si el píxel está identificado como vegetación agrícola; contrastar las bandas originales y clasificación de superficie.
- Un valor negativo no equivale automáticamente a una medición inválida. Cada indicador debe interpretarse según su propio significado y la cobertura observada.
- Datos ausentes, inválidos y ceros son categorías distintas; no confundirlos.
- No utilizar mediciones no validadas para cuantificar crecimiento, biomasa o carbono.
- Los intervalos de interpretación ambiental específicos de cada indicador y cobertura requieren documentación técnica adicional; este registro no inventa umbrales agronómicos ni acredita el cumplimiento del motor.

## 3. Fuentes técnicas

- F1 — USGS, Landsat Normalized Difference Vegetation Index: https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index
- F2 — USGS, Landsat Enhanced Vegetation Index: https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index
- F3 — USGS, Landsat Soil Adjusted Vegetation Index: https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index
- F4 — Sentinel Hub, definición NDRE: https://custom-scripts.sentinel-hub.com/custom-scripts/planet/planetscope/ndre/ ; catálogo de índices Sentinel-2: https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/indexdb/
- F5 — USGS, Normalized Difference Moisture Index: https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index
- F6 — USGS, Landsat Normalized Burn Ratio: https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio
- F7 — NASA MODIS Vegetation Index User Guide Collection 6.1: https://lpdaac.usgs.gov/documents/621/MOD13_User_Guide_V61.pdf

Registro de referencia. No constituye un cambio del código ni una validación de las mediciones existentes.
