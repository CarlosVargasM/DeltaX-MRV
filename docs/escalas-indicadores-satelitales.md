# Escalas de referencia de los indicadores satelitales

DeltaX-MRV | Registro metodológico | 30-11-2026 | Versión 1.5

## 1. Escalas numéricas

| Código | Indicador | Mínimo | Máximo | Naturaleza de la escala | Fuente |
|---|---|---:|---:|---|---|
| ESC-01 | NDVI | -1 | +1 | Rango de referencia USGS y límite matemático de diferencia normalizada para reflectancias no negativas | F1 |
| ESC-02 | EVI | -1 | +1 | Rango válido del producto Landsat USGS; no límite matemático universal de la fórmula | F2 |
| ESC-03 | SAVI | -1 | +1 | Rango válido del producto Landsat USGS; no límite matemático universal de la fórmula | F3 |
| ESC-04 | NDRE | -1 | +1 | Límite matemático de diferencia normalizada para reflectancias no negativas y denominador positivo | F4 |
| ESC-05 | NDMI | -1 | +1 | Rango válido USGS y límite matemático de diferencia normalizada para reflectancias no negativas | F5 |
| ESC-06 | NBR | -1 | +1 | Rango válido USGS y límite matemático de diferencia normalizada para reflectancias no negativas | F6 |

Los productos Landsat USGS citados utilizan enteros de -10000 a +10000 y factor de escala 0,0001. El intervalo se expresa aquí en unidades físicas adimensionales. No trasladar automáticamente la especificación de un producto procesado a otro sensor.

## 2. Reglas de control de calidad

- Conservar los valores originales y su procedencia; no recortar, sustituir por cero ni eliminar silenciosamente valores anómalos.
- Para NDVI, NDRE, NDMI y NBR, un valor fuera de [-1,+1] contradice el límite matemático bajo las condiciones indicadas; investigar las bandas, denominadores, máscaras y radiometría.
- Para EVI y SAVI, utilizar [-1,+1] como referencia de revisión; una salida fuera de ese intervalo no prueba por sí sola un error matemático, pero requiere revisión antes de utilizarla en cálculos ambientales.
- Un NDVI de -1 con denominador positivo implica reflectancia NIR nula y roja positiva. Es una alerta crítica si el píxel está identificado como vegetación agrícola; contrastar las bandas originales y clasificación de superficie.
- Un valor negativo no equivale automáticamente a una medición inválida. Cada indicador debe interpretarse según su propio significado y la cobertura observada.
- Datos ausentes, inválidos y ceros son categorías distintas; no confundirlos.
- No utilizar mediciones no validadas para cuantificar crecimiento, biomasa o carbono.
- Los intervalos de interpretación ambiental específicos de cada indicador y cobertura requieren documentación técnica adicional; este registro no inventa umbrales agronómicos ni acredita el cumplimiento del motor.

## 3. Parámetros de exclusión por calidad — Sentinel-2

Aplicables a NDVI, EVI, SAVI, NDRE, NDMI y NBR, píxel por píxel y antes de aceptar una medición.

| Código | Condición de exclusión | Identificación | Estado en el motor revisado |
|---|---|---|---|
| EXC-01 | Ausencia de datos | SCL 0 | Implementado |
| EXC-02 | Píxel saturado o defectuoso | SCL 1 | Implementado |
| EXC-03 | Superficie oscura o sombra topográfica según versión de procesamiento | SCL 2 | Implementado |
| EXC-04 | Sombra de nube | SCL 3 | Implementado |
| EXC-05 | Agua | SCL 6 | Implementado |
| EXC-06 | Superficie no clasificada | SCL 7 | Implementado |
| EXC-07 | Nube de probabilidad media | SCL 8 | Implementado |
| EXC-08 | Nube de probabilidad alta | SCL 9 | Implementado |
| EXC-09 | Nube delgada o cirro | SCL 10 | Implementado |
| EXC-10 | Nieve o hielo | SCL 11 | Implementado |
| EXC-11 | Nubosidad residual o semitransparente | Probabilidad de nube s2cloudless | Pendiente |
| EXC-12 | Bordes contaminados por nubes | Ampliación de máscara de nube | Pendiente |
| EXC-13 | Sombra de nube no detectada por SCL | Filtro complementario de sombras | Pendiente |

- Solo SCL 4 (vegetación) y SCL 5 (superficie sin vegetación) son candidatos a aceptación, sujetos a los demás controles.
- Excluir si cualquiera de los filtros aplicables identifica contaminación. s2cloudless no es por sí solo un detector de sombras; requiere un método complementario.
- Los valores iniciales de referencia se establecen en la sección 4; su aplicación y validación local siguen pendientes. Documentar resolución efectiva y alineación de máscaras con las bandas.
- Registrar coordenadas, fecha, escena, indicador, código de exclusión, SCL, probabilidad de nube cuando exista, versión del filtro y cobertura válida. Conservar la lectura original para auditoría; la medición aceptada debe quedar nula/no válida si se excluye, nunca reemplazada por cero.
- Excluir observaciones contaminadas de comparaciones temporales y cálculos de crecimiento, biomasa y carbono. No interpolar ni sustituir silenciosamente mediciones excluidas.
- Si falta un filtro adicional obligatorio, registrar control pendiente/no evaluado; no declarar la observación plenamente validada.
- Los estados implementados se refieren a la máscara SCL 4/5 constatada en engine/sentinel_indices.py y engine/parcel_indices.py; no acreditan la calidad de resultados históricos.

## 4. Parámetros numéricos de filtros complementarios

| Código | Parámetro | Valor | Fuente |
|---|---|---:|---|
| EXC-11.01 | Probabilidad de nube; excluir si supera el umbral | 50 % | F11 |
| EXC-12.01 | Ampliación de máscara de nubes | 80 m | F8 |
| EXC-12.02 | Ampliación de máscara de cirros | 20 m | Parámetro interno provisional |
| EXC-13.01 | Reflectancia B08 inferior al umbral para posibles sombras (excluir agua) | 0,15 | F11 |
| EXC-13.02 | Distancia máxima de proyección de sombra según dirección solar | 1.000 m | F11 |
| EXC-13.03 | Ampliación de máscara de sombras | 40 m | F8 |

Valores de referencia aprobados para iniciar la implementación, no umbrales obligatorios de Verra. F11 es un ejemplo comunitario de Google Earth Engine; F8 documenta 80 m para nubes, 40 m para sombras y 20 m para nieve (no cirros). Se conserva el valor de 20 m para cirros únicamente como parámetro interno provisional, pendiente de validación. Evitar aplicar nuevamente las ampliaciones ya presentes en SCL; usarlas para contaminación adicional detectada y validar su efecto. Los seis valores quedan registrados en SQL en cloud_filter_parameters, vinculados a EXC-11, EXC-12 y EXC-13. El modo piloto está integrado en sentinel_indices.py y parcel_indices.py, con máscaras en cloud_quality.py y cloud_scene.py. Requiere DELTAX_S2CLOUDLESS_MANIFEST y un raster s2cloudless de 10 m correspondiente a cada escena. Sin ese dato se registra not_evaluated; el procesamiento heredado SCL no equivale a validación completa. Prueba sintética de 11 condiciones del algoritmo de máscaras satisfactoria; validación de escenas reales y activación general pendientes.

## 5. Resolución espacial mínima exigida por DeltaX (RES-01)

Tamaño de píxel nativo máximo: 10 m por lado (100 m² para píxeles cuadrados). Se admiten resoluciones de mayor detalle. Este requisito interno no sustituye ni modifica el máximo de 30 m de Verra VM0047 para el SI final.

| Indicador | Resolución nativa efectiva Sentinel-2 | Elegibilidad por resolución |
|---|---:|---|
| NDVI | 10 m | Cumple |
| EVI | 10 m | Cumple |
| SAVI | 10 m | Cumple |
| NDRE | 20 m | No cumple |
| NDMI | 20 m | No cumple |
| NBR | 20 m | No cumple |

Remuestrear bandas de 20 m a 10 m no satisface RES-01. Conservar resultados anteriores como evidencia diagnóstica, sin atribuirles elegibilidad por resolución. El registro SQL expone la vista indicator_resolution_status; aún falta integrar el bloqueo de uso en todos los productos y cálculos derivados. No se cambia la resolución declarada de las bandas ni se acredita por este registro la calidad de ninguna medición.

## 6. Fuentes técnicas

- F1 — USGS, Landsat Normalized Difference Vegetation Index: https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index
- F2 — USGS, Landsat Enhanced Vegetation Index: https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index
- F3 — USGS, Landsat Soil Adjusted Vegetation Index: https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index
- F4 — Sentinel Hub, definición NDRE: https://custom-scripts.sentinel-hub.com/custom-scripts/planet/planetscope/ndre/ ; catálogo de índices Sentinel-2: https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/indexdb/
- F5 — USGS, Normalized Difference Moisture Index: https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index
- F6 — USGS, Landsat Normalized Burn Ratio: https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio

- F7 — Copernicus, Sentinel-2 L2A Scene Classification: https://s2.pages.eopf.copernicus.eu/msi/s2msi/main/PDFS_ADFS/L2/PDFS_S2_MSI_L2.html
- F8 — Copernicus, S2 Processing: https://sentiwiki.copernicus.eu/web/s2-processing
- F9 — Sentinel Hub, Cloud Masks: https://docs.sentinel-hub.com/api/latest/user-guides/cloud-masks/
- F10 — Digital Earth Australia, Surface Reflectance OA Sentinel-2C MSI (limitación de detección de sombras de s2cloudless): https://knowledge.dea.ga.gov.au/data/product/dea-surface-reflectance-oa-sentinel-2c-msi/

- F11 — Google Earth Engine, tutorial comunitario Sentinel-2 Cloud Masking with s2cloudless: https://developers.google.com/earth-engine/tutorials/community/sentinel-2-s2cloudless

Registro de referencia. No constituye un cambio del código ni una validación de las mediciones existentes.
