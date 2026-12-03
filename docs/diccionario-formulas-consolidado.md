# Diccionario consolidado de fórmulas — 02-12-2026

No activa metodologías. NULL: referencia no extraída, página no aplicable o no comprobada. Las ecuaciones agrícolas y sus variables permanecen en SQL 047. La fuente ESA histórica v3 no pudo reabrirse: pendiente recotejo; no adoptar parámetros. Unidades pendientes de precisión se indican explícitamente. Fuentes de datos son instrucciones de mapeo, no mediciones disponibles.

## NDVI

`(B08-B04)/(B08+B04)`

Finalidad: Vigor y densidad relativa de vegetación. Fuente: https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index. USGS — Landsat NDVI (adaptación de bandas Sentinel-2); versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Fórmula del índice. 10 m; bandas https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| NDVI | Índice de vegetación NDVI | adimensional | Resultado de la ecuación | resultado | — |
| B08 | Reflectancia de superficie Infrarrojo cercano | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B04 | Reflectancia de superficie Rojo | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |

## EVI

`2.5*(B08-B04)/(B08+6*B04-7.5*B02+1)`

Finalidad: Vegetación densa y corrección atmosférica. Fuente: https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index. USGS — Landsat EVI (adaptación de bandas Sentinel-2); versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Fórmula del índice. 10 m

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| EVI | Índice de vegetación EVI | adimensional | Resultado de la ecuación | resultado | — |
| B08 | Reflectancia de superficie Infrarrojo cercano | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B04 | Reflectancia de superficie Rojo | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B02 | Reflectancia de superficie Azul | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| 2.5 | Ganancia | adimensional | Fuente y alcance de la ecuación | constante | 2.5 |
| 6 | Corrección rojo | adimensional | Fuente y alcance de la ecuación | constante | 6 |
| 7.5 | Corrección azul | adimensional | Fuente y alcance de la ecuación | constante | 7.5 |
| 1 | Ajuste fondo | adimensional | Fuente y alcance de la ecuación | constante | 1 |

## SAVI

`1.5*(B08-B04)/(B08+B04+0.5)`

Finalidad: Reducir efecto del suelo. Fuente: https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index. USGS — Landsat SAVI (adaptación de bandas Sentinel-2); versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Fórmula del índice. 10 m

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| SAVI | Índice de vegetación SAVI | adimensional | Resultado de la ecuación | resultado | — |
| B08 | Reflectancia de superficie Infrarrojo cercano | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B04 | Reflectancia de superficie Rojo | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| 0.5 | Ajuste suelo | adimensional | Fuente y alcance de la ecuación | constante | 0.5 |
| 1.5 | Ganancia 1+L | adimensional | Fuente y alcance de la ecuación | constante | 1.5 |

## NDRE

`(B08-B05)/(B08+B05)`

Finalidad: Clorofila y vegetación. Fuente: https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/indexdb/. Copernicus — Sentinel Hub — Index Database; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Fórmula del índice. 20 m

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| NDRE | Índice de vegetación NDRE | adimensional | Resultado de la ecuación | resultado | — |
| B08 | Reflectancia de superficie Infrarrojo cercano | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B05 | Reflectancia de superficie Borde rojo | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |

## NDMI

`(B08-B11)/(B08+B11)`

Finalidad: Humedad de vegetación. Fuente: https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index. USGS — Landsat NDMI (adaptación de bandas Sentinel-2); versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Fórmula del índice. 20 m

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| NDMI | Índice de vegetación NDMI | adimensional | Resultado de la ecuación | resultado | — |
| B08 | Reflectancia de superficie Infrarrojo cercano | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B11 | Reflectancia de superficie SWIR 1 | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |

## NBR

`(B08-B12)/(B08+B12)`

Finalidad: Incendios y perturbaciones. Fuente: https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio. USGS — Landsat NBR (adaptación de bandas Sentinel-2); versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Fórmula del índice. 20 m

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| NBR | Índice de vegetación NBR | adimensional | Resultado de la ecuación | resultado | — |
| B08 | Reflectancia de superficie Infrarrojo cercano | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |
| B12 | Reflectancia de superficie SWIR 2 | fracción 0–1 | Sentinel-2 L2A; píxel y fecha coincidentes; aplicar escala radiométrica | entrada | — |

## DELTA-NDVI

`NDVI_t-NDVI_0`

Finalidad: Cambio temporal del mismo píxel: NDVI. Fuente: https://science.data.nasa.gov/disasters/data-gallery/planet-ndvi-change. NASA / DeltaX — Planet NDVI Change / regla DeltaX; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Comparación temporal. Regla de comparación DeltaX, no conversión a masa

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_NDVI | Diferencia temporal del índice | adimensional | Resultado de la ecuación | resultado | — |
| NDVI_t | Valor actual | adimensional | Píxel válido de fecha t | entrada | — |
| NDVI_0 | Valor histórico | adimensional | Mismo píxel, fecha estacional comparable | entrada | — |

## DELTA-EVI

`EVI_t-EVI_0`

Finalidad: Cambio temporal del mismo píxel: EVI. Fuente: https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py. DeltaX — engine/pixel_carbon.py; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Comparación temporal. Regla de comparación DeltaX, no conversión a masa

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_EVI | Diferencia temporal del índice | adimensional | Resultado de la ecuación | resultado | — |
| EVI_t | Valor actual | adimensional | Píxel válido de fecha t | entrada | — |
| EVI_0 | Valor histórico | adimensional | Mismo píxel, fecha estacional comparable | entrada | — |

## DELTA-SAVI

`SAVI_t-SAVI_0`

Finalidad: Cambio temporal del mismo píxel: SAVI. Fuente: https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py. DeltaX — engine/pixel_carbon.py; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Comparación temporal. Regla de comparación DeltaX, no conversión a masa

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_SAVI | Diferencia temporal del índice | adimensional | Resultado de la ecuación | resultado | — |
| SAVI_t | Valor actual | adimensional | Píxel válido de fecha t | entrada | — |
| SAVI_0 | Valor histórico | adimensional | Mismo píxel, fecha estacional comparable | entrada | — |

## DELTA-NDRE

`NDRE_t-NDRE_0`

Finalidad: Cambio temporal del mismo píxel: NDRE. Fuente: https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py. DeltaX — engine/pixel_carbon.py; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Comparación temporal. Regla de comparación DeltaX, no conversión a masa

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_NDRE | Diferencia temporal del índice | adimensional | Resultado de la ecuación | resultado | — |
| NDRE_t | Valor actual | adimensional | Píxel válido de fecha t | entrada | — |
| NDRE_0 | Valor histórico | adimensional | Mismo píxel, fecha estacional comparable | entrada | — |

## DELTA-NDMI

`NDMI_t-NDMI_0`

Finalidad: Cambio temporal del mismo píxel: NDMI. Fuente: https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py. DeltaX — engine/pixel_carbon.py; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Comparación temporal. Regla de comparación DeltaX, no conversión a masa

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_NDMI | Diferencia temporal del índice | adimensional | Resultado de la ecuación | resultado | — |
| NDMI_t | Valor actual | adimensional | Píxel válido de fecha t | entrada | — |
| NDMI_0 | Valor histórico | adimensional | Mismo píxel, fecha estacional comparable | entrada | — |

## DELTA-NBR

`NBR_t-NBR_0`

Finalidad: Cambio temporal del mismo píxel: NBR. Fuente: https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py. DeltaX — engine/pixel_carbon.py; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Comparación temporal. Regla de comparación DeltaX, no conversión a masa

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_NBR | Diferencia temporal del índice | adimensional | Resultado de la ecuación | resultado | — |
| NBR_t | Valor actual | adimensional | Píxel válido de fecha t | entrada | — |
| NBR_0 | Valor histórico | adimensional | Mismo píxel, fecha estacional comparable | entrada | — |

## AREA

`ancho_m*largo_m/10000`

Finalidad: Superficie de píxel en ha. Fuente: https://www.bipm.org/en/publications/si-brochure. BIPM — SI Brochure; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Unidad hectárea. ha

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| A | Área | ha | Resultado de la ecuación | resultado | — |
| ancho_m | Ancho | m | Geometría del píxel | entrada | — |
| largo_m | Largo | m | Geometría del píxel | entrada | — |
| 10000 | Metros cuadrados por hectárea | m2/ha | Fuente y alcance de la ecuación | constante | 10000 |

## BIOMASA

`AGBD*area_ha`

Finalidad: Masa seca aérea de píxel. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Definición AGBD. t; conversión dimensional

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| B | Masa aérea seca | t | Resultado de la ecuación | resultado | — |
| AGBD | Densidad de biomasa aérea | t/ha | Densidad correspondiente al ámbito y fecha; no inferir de NDVI sin ecuación | entrada | — |
| area_ha | Área observada | ha | Geometría de intersección | entrada | — |

## TOTAL

`SUM(B_i)`

Finalidad: Biomasa total. Fuente: Derivación matemática. DeltaX — Agregación matemática; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección no indicada. t; sin doble conteo

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| B_T | Biomasa total | t | Resultado de la ecuación | resultado | — |
| B_i | Masa seca por unidad i | t | Resultados de BIOMASA sin solapamiento | entrada | — |

## DELTA-B

`B_t-B_0`

Finalidad: Cambio de masa. Fuente: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf. DeltaX / IPCC — 2006 IPCC Guidelines, Volume 4, Annex 2; versión 2006; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Diferencia de stocks. t; diferencia de stocks

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_B | Variación de biomasa | t | Resultado de la ecuación | resultado | — |
| B_t | Masa al cierre | t | Mismo ámbito al cierre | entrada | — |
| B_0 | Masa inicial | t | Mismo ámbito inicial | entrada | — |

## CARBONO

`B*0.47`

Finalidad: Carbono almacenado. Fuente: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf. IPCC — 2006 IPCC Guidelines, Volume 4, Chapter 4; versión 2006; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección Tabla 4.3. Tabla 4.3; factor DeltaX, no universal

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| C | Carbono almacenado | t C | Resultado de la ecuación | resultado | — |
| B | Biomasa seca | t materia seca | Biomasa estimada o medida para el mismo ámbito | entrada | — |
| 0.47 | Fracción carbono seleccionada en DeltaX | t C/t materia seca | Fuente y alcance de la ecuación | constante | 0.47 |

## CO2

`C*44/12`

Finalidad: CO2 equivalente. Fuente: https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf. Gold Standard — Afforestation/Reforestation GHGs Emission Reduction & Sequestration Methodology; versión 2.1; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.10. Sección 3.10; tCO2

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| CO2 | CO2 correspondiente al carbono | t CO2 | Resultado de la ecuación | resultado | — |
| C | Carbono almacenado | t C | Resultado CARBONO | entrada | — |
| 44/12 | Relación masas moleculares CO2/C | t CO2/t C | Fuente y alcance de la ecuación | constante | 3.6666666666666665 |

## CO2-DIRECTO

`B*0.47*44/12`

Finalidad: Conversión directa. Fuente: Derivación de CARBONO y CO2. DeltaX — Derivación CARBONO + CO2; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección no indicada. tCO2; 1.723333...

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| CO2 | CO2 correspondiente a biomasa | t CO2 | Resultado de la ecuación | resultado | — |
| B | Biomasa seca | t materia seca | Biomasa estimada o medida para el mismo ámbito | entrada | — |
| 0.47 | Fracción seleccionada DeltaX | t C/t materia seca | Fuente y alcance de la ecuación | constante | 0.47 |
| 44/12 | Relación masas moleculares CO2/C | t CO2/t C | Fuente y alcance de la ecuación | constante | 3.6666666666666665 |

## DELTA-CO2

`(B_t-B_0)*0.47*44/12`

Finalidad: Cambio de stock expresado en CO2. Fuente: Derivación de DELTA-B y CO2-DIRECTO. DeltaX — Derivación DELTA-B + CO2-DIRECTO; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección no indicada. tCO2; no créditos certificados

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_CO2 | Cambio de stock | t CO2 | Resultado de la ecuación | resultado | — |
| B_t | Biomasa final | t | Mismo ámbito y fecha final | entrada | — |
| B_0 | Biomasa inicial | t | Mismo ámbito y fecha inicial | entrada | — |
| 0.47 | Fracción seleccionada DeltaX | t C/t materia seca | Fuente y alcance de la ecuación | constante | 0.47 |
| 44/12 | Relación masas moleculares CO2/C | t CO2/t C | Fuente y alcance de la ecuación | constante | 3.6666666666666665 |

## AGBD-ORIGINAL

Pendiente

Finalidad: Relación original DeltaX entre indicadores y densidad de biomasa. Fuente: No identificada.  No recuperada; no autoriza sustitución

Sin variables: no se ha identificado ecuación.

## GEDI-01

`x=RH+predictor_offset`

Finalidad: Preparar altura relativa. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. L4A V3 FAQ

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| x | Predictor desplazado | m | Resultado de la ecuación | resultado | — |
| RH | Altura relativa del retorno LiDAR | m | GEDI L2A, métrica según predictor_id y rh_index | entrada | — |
| predictor_offset | Desplazamiento | m | predictor_offset de parámetros L4A | factor | — |

## GEDI-02

`x'=sqrt(x)`

Finalidad: Transformación de predictor. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. Si x_transform=sqrt

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| x' | Predictor raíz cuadrada | escala transformada | Resultado de la ecuación | resultado | — |
| x | Predictor desplazado | escala de altura del modelo | GEDI-01 | entrada | — |

## GEDI-03

`x'=ln(x)`

Finalidad: Transformación de predictor. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. Si x_transform=log

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| x' | Predictor logarítmico | escala transformada | Resultado de la ecuación | resultado | — |
| x | Predictor desplazado | escala de altura del modelo | GEDI-01 | entrada | — |

## GEDI-04

`yhat=p0+SUM(p_j*z_j)`

Finalidad: Predicción en escala de ajuste; z_j incluye interacciones. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. par, rh_index, predictor_id

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| yhat | Predicción transformada | escala del modelo | Resultado de la ecuación | resultado | — |
| p0 | Intercepto | escala del modelo | par por región y tipo funcional | factor | — |
| p_j | Coeficiente de cada predictor | según predictor | par de estrato oficial | factor | — |
| z_j | Predictor o interacción | según modelo | RH y transformaciones seleccionadas por predictor_id y rh_index | entrada | — |

## GEDI-05

`AGBD=yhat^2*k`

Finalidad: Transformación inversa Snowdon. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. k=bias_correction_value

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| AGBD | Densidad de biomasa | t/ha | Resultado de la ecuación | resultado | — |
| yhat | Predicción transformada | escala del modelo | GEDI-04 | resultado previo | — |
| k | Corrección de sesgo | escala del modelo | bias_correction_value del estrato GEDI | factor | — |

## GEDI-06

`AGBD=exp(yhat+k)`

Finalidad: Transformación inversa Baskerville. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. k=bias_correction_value

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| AGBD | Densidad de biomasa | t/ha | Resultado de la ecuación | resultado | — |
| yhat | Predicción transformada | escala del modelo | GEDI-04 | resultado previo | — |
| k | Corrección de sesgo | escala del modelo | bias_correction_value del estrato GEDI | factor | — |

## GEDI-07

`PI=yhat +/- t(1-alpha/2,dof)*SE`

Finalidad: Intervalo de predicción. Fuente: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. NASA / ORNL DAAC — GEDI L4A Footprint Level Aboveground Biomass Density V3; versión 3; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección FAQ / tablas de parámetros. agbd_t_se; escala transformada

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| PI | Intervalo de predicción | escala transformada | Resultado de la ecuación | resultado | — |
| yhat | Predicción transformada | escala del modelo | GEDI-04 | resultado previo | — |
| SE | Error estándar | escala transformada | agbd_t_se | entrada | — |
| alpha | Nivel significación | fracción | alpha del producto | factor | — |
| dof | Grados de libertad | conteo | dof del estrato | factor | — |
| t(1-alpha/2,dof) | Cuantil de distribución t | adimensional | Distribución t, alpha y dof | resultado previo | — |

## IPCC-25

`(C_t2-C_t1)/(t2-t1)`

Finalidad: Cambio anual de stock. Fuente: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf. IPCC — 2006 IPCC Guidelines, Volume 4, Annex 2; versión 2006; fecha no indicada; página no indicada/no aplica; ecuación 2.5; sección no indicada. Ecuación 2.5

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_C | Cambio anual de carbono | t C/año | Resultado de la ecuación | resultado | — |
| C_t2 | Carbono final | t C | Inventario final | entrada | — |
| C_t1 | Carbono inicial | t C | Inventario inicial | entrada | — |
| t2 | Año final | año | Fecha inventario | entrada | — |
| t1 | Año inicial | año | Fecha inventario | entrada | — |

## IPCC-27

`delta_CG-delta_CL`

Finalidad: Ganancias menos pérdidas. Fuente: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf. IPCC — 2006 IPCC Guidelines, Volume 4, Annex 2; versión 2006; fecha no indicada; página no indicada/no aplica; ecuación 2.7; sección no indicada. Ecuación 2.7

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_C | Cambio de carbono biomasa | t C/año | Resultado de la ecuación | resultado | — |
| delta_CG | Ganancias | t C/año | Crecimiento y aumentos de depósitos | entrada | — |
| delta_CL | Pérdidas | t C/año | Extracciones, mortalidad y perturbaciones | entrada | — |

## IPCC-28B

`SUM(A*V*BCEF*(1+R)*CF)`

Finalidad: Carbono aéreo y subterráneo. Fuente: https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf. IPCC — 2006 IPCC Guidelines, Volume 4, Annex 2; versión 2006; fecha no indicada; página no indicada/no aplica; ecuación 2.8b; sección no indicada. Ecuación 2.8b

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| C | Carbono total | t C | Resultado de la ecuación | resultado | — |
| A | Área del ámbito medido | ha | Intersección georreferenciada; sin doble conteo | entrada | — |
| V | Volumen comercial por superficie | m3/ha | Inventario forestal | entrada | — |
| BCEF | Factor conversión y expansión | t materia seca/m3 | Tabla IPCC según tipo y stock | factor | — |
| R | Razón raíces/aérea | adimensional | Tabla IPCC aplicable | factor | — |
| CF | Fracción de carbono de biomasa seca | t C/t materia seca | Metodología y categoría de biomasa aplicable | factor | — |

## FAO-01

`VOB*WD`

Finalidad: Biomasa de volumen inventariado. Fuente: https://www.fao.org/4/W4095E/w4095e06.htm. FAO — Methods for Estimating Biomass Density from Existing Data; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.1. t/ha

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| BV | Biomasa inventariada | t/ha | Resultado de la ecuación | resultado | — |
| VOB | Volumen sobre corteza | m3/ha | Inventario forestal | entrada | — |
| WD | Densidad básica madera | t materia seca/m3 | Especie y tabla forestal | factor | — |

## FAO-02

`VOB*WD*BEF`

Finalidad: Densidad de biomasa forestal. Fuente: https://www.fao.org/4/W4095E/w4095e06.htm. FAO — Methods for Estimating Biomass Density from Existing Data; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.1. Sección 3.1.1

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| AGBD | Densidad aérea seca | t/ha | Resultado de la ecuación | resultado | — |
| VOB | Volumen sobre corteza | m3/ha | Inventario forestal | entrada | — |
| WD | Densidad básica madera | t materia seca/m3 | Especie y tabla forestal | factor | — |
| BEF | Expansión de biomasa | adimensional | Inventario y factor aplicable | factor | — |

## FAO-03

`AGBD/BV`

Finalidad: Factor de expansión. Fuente: https://www.fao.org/4/W4095E/w4095e06.htm. FAO — Methods for Estimating Biomass Density from Existing Data; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.1. Adimensional

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| BEF | Expansión | adimensional | Resultado de la ecuación | resultado | — |
| AGBD | Biomasa aérea total | t/ha | Medición representativa | entrada | — |
| BV | Biomasa inventariada | t/ha | FAO-01 | entrada | — |

## USGS-MSAVI

`(2*NIR+1-sqrt((2*NIR+1)^2-8*(NIR-R)))/2`

Finalidad: Reducir efecto de suelo. Fuente: https://www.usgs.gov/landsat-missions/landsat-modified-soil-adjusted-vegetation-index. USGS — Landsat Modified Soil Adjusted Vegetation Index; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección no indicada. Referencia

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| MSAVI | Índice ajustado de suelo | adimensional | Resultado de la ecuación | resultado | — |
| NIR | Reflectancia infrarrojo cercano | fracción | Imagen corregida | entrada | — |
| R | Reflectancia rojo | fracción | Imagen corregida | entrada | — |

## USGS-NBR2

`(SWIR1-SWIR2)/(SWIR1+SWIR2)`

Finalidad: Humedad y recuperación de incendios. Fuente: https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio-2. USGS — Landsat Normalized Burn Ratio 2; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección no indicada. Referencia

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| NBR2 | Índice de quema 2 | adimensional | Resultado de la ecuación | resultado | — |
| SWIR1 | Reflectancia SWIR1 | fracción | Imagen corregida | entrada | — |
| SWIR2 | Reflectancia SWIR2 | fracción | Imagen corregida | entrada | — |

## CLMS-GDMP

`R*ec*fAPAR*eLUEc*eT*eCO2*eRES`

Finalidad: Productividad bruta materia seca. Fuente: https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file. Copernicus — ATBD Net Primary Production 300 m, version 2; versión 2; fecha no indicada; página no indicada/no aplica; ecuación 5; sección Productividad bruta. Eq. 5; eRES opcional; kgDM/ha/día

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| GDMP | Productividad bruta materia seca | kg DM/ha/día | Resultado de la ecuación | resultado | — |
| R | Radiación solar diaria | según ATBD | Radiación meteorológica | entrada | — |
| ec | Fracción PAR | adimensional | Fuente y alcance de la ecuación | constante | 0.48 |
| fAPAR | Fracción PAR absorbida | fracción | Producto satelital fAPAR | entrada | — |
| eLUEc | Eficiencia luz por cobertura | según ATBD | Tabla de cobertura ATBD | factor | — |
| eT | Ajuste temperatura | adimensional | Temperatura y algoritmo ATBD | factor | — |
| eCO2 | Ajuste CO2 | adimensional | CO2 atmosférico y algoritmo ATBD | factor | — |
| eRES | Factor de resolución | adimensional | Configuración ATBD; 1 si no corresponde | factor | — |

## CLMS-DMP

`GDMP*CUE`

Finalidad: Productividad neta materia seca. Fuente: https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file. Copernicus — ATBD Net Primary Production 300 m, version 2; versión 2; fecha no indicada; página no indicada/no aplica; ecuación 6; sección no indicada. Eq. 6; CUE=0.5

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| DMP | Productividad neta materia seca | kg DM/ha/día | Resultado de la ecuación | resultado | — |
| GDMP | Productividad bruta | kg DM/ha/día | CLMS-GDMP | resultado previo | — |
| CUE | Eficiencia uso carbono | adimensional | Fuente y alcance de la ecuación | constante | 0.5 |

## CLMS-NPP

`DMP*0.5*0.1`

Finalidad: Productividad primaria neta de carbono. Fuente: https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file. Copernicus — ATBD Net Primary Production 300 m, version 2; versión 2; fecha no indicada; página no indicada/no aplica; ecuación 8; sección no indicada. Eq. 8; gC/m2/día

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| NPP | Productividad carbono | g C/m2/día | Resultado de la ecuación | resultado | — |
| DMP | Productividad materia seca | kg DM/ha/día | CLMS-DMP | resultado previo | — |
| 0.5 | Fracción carbono del producto | g C/g DM | Fuente y alcance de la ecuación | constante | 0.5 |
| 0.1 | Conversión kg/ha a g/m2 | factor | Fuente y alcance de la ecuación | constante | 0.1 |

## CLMS-GPP

`GDMP*0.5*0.1`

Finalidad: Productividad primaria bruta de carbono. Fuente: https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file. Copernicus — ATBD Net Primary Production 300 m, version 2; versión 2; fecha no indicada; página no indicada/no aplica; ecuación 8; sección no indicada. Eq. 8; gC/m2/día

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| GPP | Productividad carbono | g C/m2/día | Resultado de la ecuación | resultado | — |
| GDMP | Productividad materia seca | kg DM/ha/día | CLMS-GDMP | resultado previo | — |
| 0.5 | Fracción carbono del producto | g C/g DM | Fuente y alcance de la ecuación | constante | 0.5 |
| 0.1 | Conversión kg/ha a g/m2 | factor | Fuente y alcance de la ecuación | constante | 0.1 |

## GS-01

`B*CF*44/12`

Finalidad: CO2 de biomasa seca. Fuente: https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf. Gold Standard — Afforestation/Reforestation GHGs Emission Reduction & Sequestration Methodology; versión 2.1; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.9–3.10. 3.9-3.10; CF árbol 0.475, no árbol 0.4

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| CO2 | Carbono biomasa expresado en CO2 | t CO2 | Resultado de la ecuación | resultado | — |
| B | Biomasa seca | t materia seca | Biomasa estimada o medida para el mismo ámbito | entrada | — |
| CF | Fracción de carbono de biomasa seca | t C/t materia seca | Metodología y categoría de biomasa aplicable | factor | — |
| 44/12 | Relación masas moleculares CO2/C | t CO2/t C | Fuente y alcance de la ecuación | constante | 3.6666666666666665 |

## GS-02

`V_stem*BEF*WD*CF*44/12`

Finalidad: CO2 de biomasa arbórea aérea. Fuente: https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf. Gold Standard — Afforestation/Reforestation GHGs Emission Reduction & Sequestration Methodology; versión 2.1; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.9.4. 3.9.4

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| AGB_CO2 | CO2 biomasa aérea | t CO2 | Resultado de la ecuación | resultado | — |
| V_stem | Volumen de fuste | m3 | Inventario según método | entrada | — |
| BEF | Expansión de biomasa | adimensional | Inventario y factor aplicable | factor | — |
| WD | Densidad básica madera | t materia seca/m3 | Especie y tabla forestal | factor | — |
| CF | Fracción de carbono de biomasa seca | t C/t materia seca | Metodología y categoría de biomasa aplicable | factor | — |
| 44/12 | Relación masas moleculares CO2/C | t CO2/t C | Fuente y alcance de la ecuación | constante | 3.6666666666666665 |

## GS-03

`AGB_CO2*R`

Finalidad: CO2 de biomasa subterránea. Fuente: https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf. Gold Standard — Afforestation/Reforestation GHGs Emission Reduction & Sequestration Methodology; versión 2.1; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3.9.4. 3.9.4

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| BGB_CO2 | CO2 biomasa subterránea | t CO2 | Resultado de la ecuación | resultado | — |
| AGB_CO2 | CO2 biomasa aérea | t CO2 | GS-02 | resultado previo | — |
| R | Razón raíz/aérea | adimensional | Factor por especie/cobertura de método | factor | — |

## ESA-CCI

Pendiente

Finalidad: Recuperación radar de biomasa y mapas 100 m. Fuente: https://climate.esa.int/en/projects/biomass/.  ATBD v7; ecuaciones específicas aún no extraídas; no sustituir

Sin variables: no se ha identificado ecuación.

## VERRA-VM0047

Pendiente

Finalidad: Correlación de índice de existencias con biomasa aérea y comparación de desempeño. Fuente: https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/.  Sección 3.4; no ecuación universal de conversión

Sin variables: no se ha identificado ecuación.

## VM0047-01

`delta_CO2=(delta_CB+delta_CSOC)*44/12`

Finalidad: Cambio total stock carbono en CO2. Fuente: https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf. Verra — VM0047 Afforestation, Reforestation, and Revegetation; versión 1.1; fecha 2025-05-14; página 19; ecuación 1; sección 8.2 / Apéndice 1. Referencia institucional; Enfoque por área; hasta año t; cotejada p.19.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_CO2 | Cambio de carbono del proyecto | t CO2e | Resultado de la ecuación | resultado | — |
| delta_CB | Cambio depósitos de biomasa | t C | Cambio de stock proyecto, mismo período | entrada | — |
| delta_CSOC | Cambio carbono orgánico del suelo | t C | Cambio de stock proyecto, mismo período | entrada | — |
| 44/12 | Relación masas moleculares CO2/C | t CO2/t C | Fuente y alcance de la ecuación | constante | 3.6666666666666665 |

## VM0047-02

`delta_CB=delta_CW+delta_CH+delta_CDW+delta_CLI`

Finalidad: Suma depósitos biomasa. Fuente: https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf. Verra — VM0047 Afforestation, Reforestation, and Revegetation; versión 1.1; fecha 2025-05-14; página 20; ecuación 2; sección 8.2 / Apéndice 1. Referencia institucional; Depósitos incluidos según metodología; cotejada p.20.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_CB | Cambio carbono biomasa | t C | Resultado de la ecuación | resultado | — |
| delta_CW | Biomasa leñosa | t C | Cambio de stock proyecto, mismo período | entrada | — |
| delta_CH | Biomasa no leñosa | t C | Cambio de stock proyecto, mismo período | entrada | — |
| delta_CDW | Madera muerta | t C | Cambio de stock proyecto, mismo período | entrada | — |
| delta_CLI | Hojarasca | t C | Cambio de stock proyecto, mismo período | entrada | — |

## VM0047-03

`delta_CW=A*(CW_t-CW_0)`

Finalidad: Cambio carbono leñoso. Fuente: https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf. Verra — VM0047 Afforestation, Reforestation, and Revegetation; versión 1.1; fecha 2025-05-14; página 20; ecuación 3; sección 8.2 / Apéndice 1. Referencia institucional; Enfoque por área; cotejada p.20.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta_CW | Cambio carbono leñoso | t C | Resultado de la ecuación | resultado | — |
| A | Área del ámbito medido | ha | Intersección georreferenciada; sin doble conteo | entrada | — |
| CW_t | Stock promedio final | t C/ha | Muestreo de proyecto año t | entrada | — |
| CW_0 | Stock promedio inicial | t C/ha | Muestreo de proyecto año 0 | entrada | — |

## VM0047-04

`CW_t=CAB_t*(1+R)`

Finalidad: Carbono leñoso aéreo y subterráneo. Fuente: https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf. Verra — VM0047 Afforestation, Reforestation, and Revegetation; versión 1.1; fecha 2025-05-14; página 20; ecuación 4; sección 8.2 / Apéndice 1. Referencia institucional; Cotejada p.20.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| CW_t | Carbono leñoso por área | t C/ha | Resultado de la ecuación | resultado | — |
| CAB_t | Carbono leñoso aéreo | t C/ha | Muestreo de proyecto | entrada | — |
| R | Razón biomasa raíz/aérea | adimensional | Factor aplicable en VM0047 | factor | — |

## VM0047-A7

`Z=(delta_SI_wp-delta_SI_control)/sqrt(SE_wp^2+SE_control^2)`

Finalidad: Significancia de diferencia de pendientes. Fuente: https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf. Verra — VM0047 Afforestation, Reforestation, and Revegetation; versión 1.1; fecha 2025-05-14; página 73; ecuación A7; sección 8.2 / Apéndice 1. Referencia institucional; Diferencia significativa |Z| >= 1.96; cotejada p.73.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| Z | Estadístico Z | adimensional | Resultado de la ecuación | resultado | — |
| delta_SI_wp | Pendiente anual media ponderada SI de wp | unidades SI/año | Series de parcelas comparables hasta t; Apéndice 1 | entrada | — |
| delta_SI_control | Pendiente anual media ponderada SI de control | unidades SI/año | Series de parcelas comparables hasta t; Apéndice 1 | entrada | — |
| SE_wp | Error estándar pendiente proyecto | unidades SI/año | Ajuste de serie proyecto | entrada | — |
| SE_control | Error estándar pendiente control | unidades SI/año | Ajuste de serie control | entrada | — |

## VM0047-A8

`PB=delta_SI_control/delta_SI_wp`

Finalidad: Referencia desempeño. Fuente: https://verra.org/wp-content/uploads/2025/05/VM0047-v1.1_Final.pdf. Verra — VM0047 Afforestation, Reforestation, and Revegetation; versión 1.1; fecha 2025-05-14; página 73; ecuación A8; sección 8.2 / Apéndice 1. Referencia institucional; Si |Z|<1.96 PB=1 y A8 no aplica; control no significativo p>0.05 o negativo se fija en cero según p.73; cotejada.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| PB | Referencia desempeño | adimensional | Resultado de la ecuación | resultado | — |
| delta_SI_control | Pendiente anual media ponderada SI de control | unidades SI/año | Series de parcelas comparables hasta t; Apéndice 1 | entrada | — |
| delta_SI_wp | Pendiente anual media ponderada SI de wp | unidades SI/año | Series de parcelas comparables hasta t; Apéndice 1 | entrada | — |

## ESA-3-5

`CD=1-exp(-q*h)`

Finalidad: Densidad de cobertura. Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf. ESA — CCI Biomass Algorithm Theoretical Basis Document; versión 3.0; fecha 2021-06-14; página 73; ecuación 3-5; sección no indicada. Referencia histórica v3; transcripción anterior pendiente de recotejo en documento original y v7.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| CD | Cobertura vegetal | fracción | Resultado de la ecuación | resultado | — |
| h | Altura de vegetación | m | Medición LiDAR o entrada del modelo ESA | entrada | — |
| q | Coeficiente de cobertura/altura | 1/m | Parámetro de configuración ESA; pendiente cotejo | factor | — |

## ESA-3-6

`AGB=p1*H^p2`

Finalidad: Biomasa en función de altura. Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf. ESA — CCI Biomass Algorithm Theoretical Basis Document; versión 3.0; fecha 2021-06-14; página 76; ecuación 3-6; sección no indicada. Referencia histórica v3; transcripción anterior pendiente de recotejo en documento original y v7.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| AGB | Densidad de biomasa aérea | t/ha | Resultado de la ecuación | resultado | — |
| H | Altura de vegetación | m | Medición LiDAR o estimación ESA | entrada | — |
| p1 | Escala alométrica | dependiente de p2 | Parámetro ESA por cobertura | factor | — |
| p2 | Exponente alométrico | adimensional | Parámetro ESA por cobertura | factor | — |

## ESA-4-1

`sigma_f=(1-eta)*sigma_g+eta*sigma_g*T+eta*sigma_v*(1-T)`

Finalidad: Señal de suelo y vegetación. Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf. ESA — CCI Biomass Algorithm Theoretical Basis Document; versión 3.0; fecha 2021-06-14; página 87; ecuación 4-1; sección no indicada. Referencia histórica v3; transcripción anterior pendiente de recotejo en documento original y v7.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| sigma_f | Retrodispersión total | lineal | Resultado de la ecuación | resultado | — |
| eta | Fracción cubierta | fracción | Modelo de cobertura ESA | entrada | — |
| sigma_g | Retrodispersión suelo | lineal | Parámetro radar suelo | entrada | — |
| sigma_v | Retrodispersión vegetación | lineal | Parámetro radar vegetación | entrada | — |
| T | Transmisividad | fracción | Modelo radar ESA | entrada | — |

## ESA-4-2

`sigma_f=sigma_g*exp(-beta*V)+sigma_v*(1-exp(-beta*V))`

Finalidad: Relación radar volumen. Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf. ESA — CCI Biomass Algorithm Theoretical Basis Document; versión 3.0; fecha 2021-06-14; página 87; ecuación 4-2; sección no indicada. Referencia histórica v3; transcripción anterior pendiente de recotejo en documento original y v7.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| sigma_f | Retrodispersión total | lineal | Resultado de la ecuación | resultado | — |
| sigma_g | Retrodispersión suelo | lineal | Parámetro radar suelo | entrada | — |
| sigma_v | Retrodispersión vegetación | lineal | Parámetro radar vegetación | entrada | — |
| beta | Atenuación por volumen | ha/m3 | Parámetro radar por configuración | factor | — |
| V | Volumen forestal | m3/ha | Inventario o recuperación radar | entrada | — |

## ESA-4-5

`V=-ln((sigma_m-sigma_v)/(sigma_g-sigma_v))/beta`

Finalidad: Inversión de volumen. Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf. ESA — CCI Biomass Algorithm Theoretical Basis Document; versión 3.0; fecha 2021-06-14; página 94; ecuación 4-5; sección no indicada. Referencia histórica v3; transcripción anterior pendiente de recotejo en documento original y v7.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| V | Volumen forestal | m3/ha | Resultado de la ecuación | resultado | — |
| sigma_m | Retrodispersión medida | lineal | Radar procesado | entrada | — |
| sigma_g | Retrodispersión suelo | lineal | Parámetro radar suelo | entrada | — |
| sigma_v | Retrodispersión vegetación | lineal | Parámetro radar vegetación | entrada | — |
| beta | Atenuación por volumen | ha/m3 | Parámetro radar por configuración | factor | — |

## ESA-4-16

`h=-ln(1-eta)/q`

Finalidad: Altura de cobertura. Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf. ESA — CCI Biomass Algorithm Theoretical Basis Document; versión 3.0; fecha 2021-06-14; página 111; ecuación 4-16; sección no indicada. Referencia histórica v3; transcripción anterior pendiente de recotejo en documento original y v7.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| h | Altura | m | Resultado de la ecuación | resultado | — |
| eta | Fracción cubierta | fracción | Modelo de cobertura ESA | entrada | — |
| q | Coeficiente de cobertura/altura | 1/m | Parámetro de configuración ESA; pendiente cotejo | factor | — |

## WAPOR-FPAR

`fPAR=clip(1.257*NDVI-0.161,0,1)`

Finalidad: Fracción radiación absorbida. Fuente: https://www.fao.org/aquastat/py-wapor/et_look_rsts/biomass.html. FAO — pyWaPOR — Biomass; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección fpar(). Referencia pyWaPOR; parámetros por defecto de esta función, no universales.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| fPAR | Fracción PAR absorbida | fracción | Resultado de la ecuación | resultado | — |
| NDVI | Valor de NDVI | adimensional | Indicadores procesados por DeltaX, píxel y fecha | entrada | — |
| 1.257 | Pendiente NDVI-fPAR | adimensional | Fuente y alcance de la ecuación | constante | 1.257 |
| -0.161 | Intercepto | adimensional | Fuente y alcance de la ecuación | constante | -0.161 |

## WAPOR-PAR

`PAR=0.48*Rs`

Finalidad: Radiación fotosintética incidente. Fuente: https://www.fao.org/aquastat/py-wapor/et_look_rsts/biomass.html. FAO — pyWaPOR — Biomass; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección par(). Referencia pyWaPOR.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| PAR | Radiación PAR | W/m2 | Resultado de la ecuación | resultado | — |
| Rs | Radiación solar onda corta incidente | W/m2 | Radiación diaria meteorológica | entrada | — |
| 0.48 | Fracción PAR/radiación solar | adimensional | Fuente y alcance de la ecuación | constante | 0.48 |

## AQUACROP-TR

`Tr=KcTr*ETo`

Finalidad: Transpiración sin estrés hídrico. Fuente: https://www.fao.org/aquacrop/overview/calculation-scheme/. FAO — AquaCrop — Calculation scheme; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 2. Condiciones bien regadas.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| Tr | Transpiración diaria | mm/día | Resultado de la ecuación | resultado | — |
| KcTr | Coeficiente transpiración | adimensional | Cobertura y etapa del cultivo | factor | — |
| ETo | Evapotranspiración referencia | mm/día | Datos meteorológicos | entrada | — |

## AQUACROP-B

`B=WPstar*SUM(Tr/ETo)`

Finalidad: Producción biomasa aérea seca. Fuente: https://www.fao.org/aquacrop/overview/calculation-scheme/. FAO — AquaCrop — Calculation scheme; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 3. Forma normalizada; WP ajustado según CO2 y cultivo, no stock de biomasa permanente.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| B | Producción seca acumulada | g/m2 | Resultado de la ecuación | resultado | — |
| WPstar | Productividad hídrica normalizada ajustada | g/m2 | Parámetros oficiales de cultivo y CO2 | factor | — |
| Tr | Transpiración diaria | mm/día | Balance hídrico del cultivo | entrada | — |
| ETo | Evapotranspiración referencia diaria | mm/día | Meteorología | entrada | — |

## AQUACROP-Y

`Y=B*HI`

Finalidad: Rendimiento seco cosechable. Fuente: https://www.fao.org/aquacrop/overview/calculation-scheme/. FAO — AquaCrop — Calculation scheme; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación no indicada; sección 4. HI ajustado por estrés.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| Y | Rendimiento cosechable seco | g/m2 | Resultado de la ecuación | resultado | — |
| B | Biomasa seca | g/m2 | AQUACROP-B | resultado previo | — |
| HI | Índice de cosecha | fracción | Parámetros del cultivo ajustados por estrés | factor | — |

## NOAA-VCI

`VCI=100*(NDVI-NDVI_min)/(NDVI_max-NDVI_min)`

Finalidad: Condición relativa de vegetación. Fuente: https://www.ospo.noaa.gov/products/land/vegetation/vhp/algo.html. NOAA — VIIRS Vegetation Health Product — Algorithm Description; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación 3.1; sección no indicada. Historial comparable; denominador no nulo.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| VCI | Condición vegetación | índice 0–100 | Resultado de la ecuación | resultado | — |
| NDVI | Valor de NDVI | adimensional | Indicadores procesados por DeltaX, píxel y fecha | entrada | — |
| NDVI_min | Mínimo histórico | adimensional | Mismo píxel y período climatológico | entrada | — |
| NDVI_max | Máximo histórico | adimensional | Mismo píxel y período climatológico | entrada | — |
| 100 | Escala del índice | adimensional | Fuente y alcance de la ecuación | constante | 100 |

## NOAA-TCI

`TCI=100*(BT_max-BT)/(BT_max-BT_min)`

Finalidad: Condición térmica relativa. Fuente: https://www.ospo.noaa.gov/products/land/vegetation/vhp/algo.html. NOAA — VIIRS Vegetation Health Product — Algorithm Description; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación 3.2; sección no indicada. Historial comparable; denominador no nulo.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| TCI | Condición térmica | índice 0–100 | Resultado de la ecuación | resultado | — |
| BT | Temperatura de brillo | K | Producto térmico satelital | entrada | — |
| BT_max | Máximo histórico | K | Mismo píxel y período | entrada | — |
| BT_min | Mínimo histórico | K | Mismo píxel y período | entrada | — |
| 100 | Escala del índice | adimensional | Fuente y alcance de la ecuación | constante | 100 |

## NOAA-VHI

`VHI=0.5*VCI+0.5*TCI`

Finalidad: Salud vegetal y sequía. Fuente: https://www.ospo.noaa.gov/products/land/vegetation/vhp/algo.html. NOAA — VIIRS Vegetation Health Product — Algorithm Description; versión no indicada; fecha no indicada; página no indicada/no aplica; ecuación 3.3; sección no indicada. Peso actual descrito; no masa.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| VHI | Salud vegetación | índice 0–100 | Resultado de la ecuación | resultado | — |
| VCI | Condición vegetal | índice 0–100 | NOAA-VCI | resultado previo | — |
| TCI | Condición térmica | índice 0–100 | NOAA-TCI | resultado previo | — |
| 0.5 | Peso de cada índice | adimensional | Fuente y alcance de la ecuación | constante | 0.5 |

## EXACT-ADOPTION

`delta(t)=(x1-x0)*(1-exp(-k*t))`

Finalidad: Dinámica exponencial de adopción de prácticas. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/exact_ghg.pdf. FAO — EX-ACT — Ex-ante greenhouse gas balance; versión 2010; fecha 2010; página no indicada/no aplica; ecuación no indicada; sección Dynamics / Figure 3. Referencia EX-ACT 2010; k elegido para 99% al final de implementación.

| Símbolo | Significado | Unidad | Origen | Rol | Valor fijo |
|---|---|---|---|---|---|
| delta(t) | Cambio acumulado | unidad de x | Resultado de la ecuación | resultado | — |
| x1 | Nivel final previsto | unidad actividad | Escenario de intervención | entrada | — |
| x0 | Nivel inicial | unidad actividad | Línea base | entrada | — |
| t | Tiempo desde inicio | años | Calendario del proyecto | entrada | — |
| k | Tasa exponencial | 1/año | Calibrar por duración de implementación en metodología | factor | — |

## Uso institucional

- IFAD-EXACT — FIDA — EX-ACT — https://www.ifad.org/en/w/news/ifad-finds-that-its-investments-in-small-scale-farming-are-net-negative-new-report — Uso institucional de metodología FAO para balance GEI; no fórmula propia.
- WB-EXACT — Banco Mundial — EX-ACT — https://blogs.worldbank.org/en/climatechange/greenhouse-gas-accounting-step-forward-climate-smart-agriculture — Desarrollo conjunto con FAO, no algoritmo independiente.
- WFP-VHI — WFP — Evaluación sequía Sri Lanka 2017, anexo I p.14 — https://cdn.wfp.org/wfp.org/publications/SLA_Drought_20170119_updated.pdf — Utiliza VCI con EVI en lugar de NDVI y TCI; peso no especificado en informe; referenciar NOAA sin atribuir ecuación propia.
- FAO-WAPOR-V3 — FAO — WaPOR v3 — https://www.fao.org/in-action/remote-sensing-for-water-productivity/wapor-database/database-history/ — Cobertura nivel 1 global; parámetros pyWaPOR anteriores no atribuir automáticamente a v3.
