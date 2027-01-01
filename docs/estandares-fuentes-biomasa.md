# Estándares, fuentes de biomasa y vigencia GEDI — DeltaX MRV
Registro metodológico v1.1 | 30-11-2026.

## Estándares registrados
- Verra VM0047: máximo 30 m para el SI final, frecuencia al menos anual, años pertinentes, estacionalidad comparable, calidad de imágenes, correlación con biomasa aérea y representatividad. Fuente: https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/
- Gold Standard LUF v1.2.1, Anexo C: evaluación bosque/no bosque al inicio y al menos 10 años antes; clasificación a resolución original; documentación de nubes y sombras; validación con terreno o imágenes de mayor resolución; exactitud de 90% recomendada por clase. Sin límite numérico general de píxel en ese anexo. Fuente: https://globalgoals.goldstandard.org/203-ar-luf-activity-requirements/
- Gold Standard gestión sostenible de manglares v1.0: hasta 30 m y recomendación de 10–20 m para el procedimiento geoespacial aplicable. Fuente: https://globalgoals.goldstandard.org/443-bcfw-methodology-sustainable-management-of-mangroves/
- DeltaX RES-01 v2.0: hasta 30 m, conservar resolución nativa de los insumos. Se mantienen los seis índices Sentinel-2 de 10 y 20 m. No implica certificación.

## Fuentes de biomasa y alternativas
| Código | Fuente | Soporte espacial | Función |
|---|---|---|---|
| BIO-01 | GEDI L4A V3 | Huella de ~25 m | Referencia preferente de biomasa y error estándar |
| BIO-02 | GEDI L4A V2.1 | Huella de ~25 m | Alternativa histórica; vigencia verificable |
| BIO-03 | ICESat-2 ATL08 V7 | Segmentos de 20 y 100 m | Altura; priorizar geosegmentos de 20 m, no biomasa directa |
| BIO-04 | Sentinel-1 IW GRD HR | Resolución efectiva 20 x 22 m; espaciado 10 m | Predictor radar |
| BIO-05 | ALOS-2 PALSAR-2 | Mosaicos de 25 m | Predictor radar banda L |
| BIO-06 | LiDAR aéreo | Variable | Altura y estructura |
| BIO-07 | Inventarios forestales | Parcelas muestreadas | Referencia de biomasa alométrica |
| BIO-08 | ESA CCI Biomass | 100 m | Contraste histórico/regional; no sustituye medición actual de hasta 30 m |

## Vigencia y selección
- GEDI-AGE-01 / GEDI-AGE-02: máximo 30 días calendario, inclusive, para observaciones GEDI V3 y V2.1 respecto de la fecha objetivo UTC. Usar fecha real de adquisición, nunca fecha de descarga o actualización del catálogo. Aceptar antigüedad entre 0 y 30 días. Fecha futura, ausente, inválida o antigüedad mayor de 30 días: activar alternativas.
- Aplicar por parcela o unidad de análisis; verificar ubicación, cobertura representativa, calidad, versión, estrato, agbd y agbd_se. Una huella válida no acredita cobertura total.
- GEDI no es obligatorio para cada parcela o fecha. Los datos históricos válidos permanecen disponibles para calibración; no se etiquetan como actuales.
- Al faltar GEDI reciente y válido, consultar las fuentes alternativas registradas ALT-01 a ALT-07. Verificar sus fechas y compatibilidad con el período objetivo; un mosaico anual o una referencia de 100 m no constituyen observaciones actuales de hasta 30 m. No imponer un umbral universal de antigüedad a otros productos sin definirlo.
- ICESat-2, radar y LiDAR estructural requieren un modelo de biomasa aplicable y validado. Los inventarios requieren diseño representativo y alometría válida. No usar un predictor como biomasa directa. Sin fuente apta o modelo validado aplicable, registrar biomasa y CO2 verificados como no disponibles (no cero).
- Alerta NASA sobre GEDI V3: revisar estratos EBT_SA y DBT_SA afectados; bloquear predicciones afectadas hasta contar con corrección oficial verificable o fuente alternativa válida. La V2 no presenta ese error específico. Conservar flags y procedencia.
- Registrar motivo de activación de alternativas, fecha y versión de cada insumo, modelo, incertidumbre y condición de aceptación. No confundir stock de carbono con remoción neta.

## Fuentes
- GEDI: https://doi.org/10.3334/ORNLDAAC/2508 ; https://doi.org/10.3334/ORNLDAAC/2056 ; https://forum.earthdata.nasa.gov/viewtopic.php?t=8261
- ICESat-2: https://nsidc.org/data/atl08/versions/7
- Sentinel-1: https://sentiwiki.copernicus.eu/web/s1-products
- ALOS-2: https://www.eorc.jaxa.jp/ALOS/en/dataset/dataset_e.htm
- ESA: https://climate.esa.int/en/projects/biomass/

SQL: engine/sql/004_standards_biomass.sql y engine/sql/005_biomass_freshness.sql. Requisito interno de 30 días aprobado por el usuario, no exigencia de Verra o Gold Standard. Registro de configuración; no acredita integración de consultas automáticas ni validación de fuentes/modelos. No se descargaron nuevas huellas ni se recalculó biomasa.
