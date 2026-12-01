# San Carlos — resultados piloto 30-11-2026

## Filtros y cobertura
- Parcela 81ac2574-8243-5728-a0e6-c058a07573b8, 0.7134 ha. Escenas 02-03-2021, 23-03-2025 y 11-03-2026.
- NDMI medio -0.232414, -0.280384, -0.301586; NBR -0.047342, -0.097355, -0.147254; BSI 0.257729, 0.286762, 0.303700. En 2026 los 18 píxeles de 20 m son SCL 5; WorldCover 2021 asigna clase 30 (grassland) a los 74 centros de píxel de 10 m. El contraste histórico es compatible con pastizal seco y suelo expuesto, no confirma ausencia total de vegetación. No asignar biomasa cero.
- NDWI/MNDWI negativos, NDSI negativo, sin evidencia positiva de agua o nieve según estos índices. dNBR 2025-2026 medio 0.049899; no prueba incendio. Iluminación local de pendiente DEM 30 m: 0.791–0.879, no prueba ausencia de sombras proyectadas.
- WorldCover 2021 es un proxy anual basado en Sentinel-1/2, no verdad de terreno ni cobertura confirmada en 2026. Se requiere validación independiente. El piloto óptico utilizó SCL y no aplicó la máscara complementaria s2cloudless a todas las escenas. No hay umbrales de producción.
- Evidencia: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46547541762 (artifact 15440335027).

## GEDI y alternativas
- GFZ gediDB V003, https://gedidb.readthedocs.io/en/latest/user/tiledb_database.html ; proveedor declara correcciones EBT_SA/DBT_SA. Consulta de 2019-04-01 a 2026-11-30, bounding box ampliada. 41.842 huellas con filtros preliminares, 37 centros dentro de 27 de las 247 parcelas; última 2025-04-09; 0 vigentes <=30 días. No generalizar ausencia a todas las fuentes.
- NASA CMR 2026-10-31 a 2026-11-30: 0 candidatos GEDI V3, V2.1 y ATL08 V7 en la consulta específica. Earth Search Sentinel-1 GRD 7 escenas candidatas, última 2026-11-30; Planetary Computer 6, última 2026-11-25. Catálogo no equivale a medición radar ni disponibilidad de biomasa.
- Evidencia: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46547408746 (artifact 15439157849); https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46547998758 (artifact 15438873780).

## Calibración exploratoria de biomasa
- 37 huellas históricas; 28 emparejadas con Sentinel-2 (0–5 días de diferencia real), 9 no emparejadas. Soporte aproximado circular de 25 m; medias ponderadas por intersección con celdas 10/20 m; B08 promedio al soporte de 20 m. Parámetros experimentales: ventana ±15 días, cobertura mínima 80%, hasta 3 escenas por grupo. SCL solamente. GEDI AGBD modelada no constituye verdad de terreno.
- Validación cruzada por 13 bloques espaciales de 1 km y 8 fechas, separadas. NDVI: RMSE espacial 43.61 t/ha, MAE 22.97, sesgo 1.75, R² -0.202; RMSE temporal 44.25. Seis índices: RMSE espacial 46.72, MAE 24.48, sesgo 0.95, R² -0.380; RMSE temporal 46.45. Baseline espacial 41.80; temporal 42.37. Ningún modelo supera baseline. No aprobado.
- Evidencia: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46547944061 (artifact 15439586600).
- Próxima fase: muestra regional representativa estratificada; medición radar calibrada y corregida por terreno (no DN crudo); validar correspondencia temporal, cobertura, máscaras y referencia independiente; reevaluar modelos con bloques espaciales y fechas sin fuga de información. No emitir CO2 verificado. No reprocesar historial hasta cumplir controles.

## Calibración regional de filtros
Nueve ventanas de 8 x 8 km procesadas a 10/20 m; referencia anual WorldCover 2021, escena 02-03-2021, validación por bloques espaciales de 1 km. NDWI: umbral exploratorio -0.414485, exactitud balanceada de holdout 89.42%, sensibilidad 82.68%, especificidad 96.16%. NDBI: umbral exploratorio -0.022006, exactitud balanceada 64.06%, sensibilidad 88.03%, especificidad 40.09%. MNDWI, BSI y NDSI carecen de ejemplos suficientes bajo los criterios de muestra definidos para este ensayo. No adoptar umbrales: etiquetas proxy, no verdad de terreno, y falta validación temporal y de nubes residuales. NDBI no es evidencia independiente del NDMI. La primera ejecución excedió el límite de grilla; se dividió en ventanas no superpuestas y las nueve finalizaron correctamente. Evidencia: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46548331409 (artifact 15440600524).
