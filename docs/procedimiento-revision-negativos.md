# Revisión de indicadores negativos — DeltaX MRV
Versión 1.0 | 30-11-2026

## Procedimiento
1. NR-01: verificar bandas originales, escena, DN, escala/offset, NoData, saturación, resolución y alineación.
2. NR-02: recalcular fórmula, controlar denominador y rango; conservar el valor original. Los índices de diferencia normalizada tienen rango matemático [-1,1] bajo reflectancias no negativas; EVI y SAVI tienen rango de referencia en el registro, no límite matemático universal.
3. NR-03: identificar cobertura mediante SCL y evidencia independiente; no interpretar la clase SCL como verdad de terreno.
4. NR-04: aplicar filtros diagnósticos según causa potencial. Un índice negativo no justifica exclusión automática.
5. NR-05: comparar mismo píxel, grilla y períodos estacionales comparables; documentar fechas y ausencia de datos.
6. NR-06: registrar causa, evidencia, decisión y propósito; aceptar con evidencia, excluir del uso específico con motivo, o mantener revisión pendiente. Una pérdida real de cobertura o biomasa no se elimina como error de medición.

## Filtros registrados
| Código | Condición | Método | Resolución nativa |
|---|---|---|---|
| NF-01 | Agua | NDWI = (B03-B08)/(B03+B08) | 10 m |
| NF-02 | Agua | MNDWI = (B03-B11)/(B03+B11) | 20 m |
| NF-03 | Suelo desnudo | BSI = ((B11+B04)-(B08+B02))/((B11+B04)+(B08+B02)) | 20 m |
| NF-04 | Construcciones | NDBI = (B11-B08)/(B11+B08) + cobertura independiente | 20 m |
| NF-05 | Incendios | dNBR = NBR previo - NBR posterior | 20 m |
| NF-06 | Nieve/hielo | NDSI = (B03-B11)/(B03+B11) + contexto y SCL | 20 m |
| NF-07 | Sombra topográfica | DEM y posición solar | Según DEM |
| NF-08 | Vegetación seca/muerta | Serie espectral y temporal | Según bandas |
| NF-09 | Píxel mixto | Cobertura de mayor resolución | Según fuente |

NDBI es exactamente el negativo de NDMI con las mismas bandas y grilla; no es evidencia independiente de urbanización. MNDWI y NDSI tienen la misma expresión, de modo que el contexto distingue agua de nieve. No se fijan umbrales universales sin calibración local. Se mantienen los controles SCL y s2cloudless existentes.

## Parámetros y funcionamiento
SQL 006_negative_review.sql: disparador <0, referencia [-1,1], denominador >1e-6 y tolerancia interna de recálculo 1e-6. Estos dos últimos criterios son técnicos internos, no umbrales Verra/Gold Standard. 
negative_review.py y sentinel_indices.calculate: detectan cada píxel negativo y fuera de rango, resumen cantidad por SCL, repiten la división con las mismas entradas y asignan review_pending. El control no es una auditoría independiente de DN originales. El estado review_pending no altera valores ni el control de cobertura heredado. La función decision exige evidencia de las cinco revisiones y causa documentada antes de aceptar o excluir.
Pendiente: ejecutar automáticamente NF-01 a NF-09 con fuentes pertinentes, cotejar serie temporal y persistir evidencia individual; hacer obligatorio el estado de revisión en todos los módulos derivados de biomasa, CO2 y exportaciones. Los resultados históricos no fueron modificados. No se afirma una causa sin evidencia.
Fuentes: https://knowledge.dea.ga.gov.au/notebooks/How_to_guides/Calculating_band_indices/ ; https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/ndwi/ ; https://burnseverity.cr.usgs.gov/glossary ; https://sentiwiki.copernicus.eu/web/s2-processing .
