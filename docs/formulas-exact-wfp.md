# EX-ACT y WFP — ampliación documental

EX-ACT v7 histórico, enero 2016; el manual 2026 no se pudo abrir. Texto oficial consultado, captura visual disponible p.51; las otras capturas fallaron. Las fórmulas derivadas se distinguen de las numeradas. No se activan modelos ni se cambian fórmulas operativas.

## EXACT-V7-04

`delta_C=Soil_C*(1-ksoil)`

Finalidad: Pérdida de carbono del suelo por conversión de bosque. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 33; ecuación 4; 5.c, Soil carbon. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Horizonte 20 años; signo positivo representa pérdida; ksoil tabla DM-10.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| delta_C | Pérdida acumulada de carbono | t C/ha | Resultado calculado | resultado | — |
| Soil_C | Stock inicial de carbono del suelo | t C/ha | Tabla 1 por clima y suelo o dato Tier 2 | entrada | — |
| ksoil | Razón stock posterior/inicial | adimensional | Tabla DM-10: uso posterior y clima | factor | — |

## EXACT-V7-05

`FSOM=delta_Cmineral*1000/R`

Finalidad: N mineralizado por pérdida de carbono. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 34; ecuación 5; 5.c, N2O mineralization. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. R=15 por defecto solo para las conversiones indicadas en página 34.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| FSOM | N mineralizado anual | kg N/año | Resultado calculado | resultado | — |
| delta_Cmineral | Pérdida media anual de carbono | t C/año | Stock de carbono del suelo y período | entrada | — |
| R | Razón carbono/nitrógeno del suelo | t C/t N | Análisis local o valor histórico 15 para bosque a anual, barbecho o degradado | factor | — |
| 1000 | Conversión toneladas a kg | kg/t | Constante de esta ecuación | constante | 1000 |

## EXACT-V7-06

`N2O_Ninputs=FCR*EF1`

Finalidad: Emisiones directas de nitrógeno como N2O por residuos de cultivo. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 51; ecuación 6; 8.b, Annual systems. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. EF1 histórico por defecto 0.01; no equivale a kg de N2O molecular.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| N2O_Ninputs | Emisiones directas expresadas como N2O-N | kg N2O-N/año | Resultado calculado | resultado | — |
| FCR | N en residuos aéreos y subterráneos reincorporados al suelo | kg N/año | Producción, proporciones residuo/rendimiento, contenido N; IPCC 2006 ecuación 11.6 | entrada | — |
| EF1 | Factor de emisión directa por entrada de N | kg N2O-N/kg N | v7 por defecto 0.01; parámetro aplicable según versión | factor | — |

## EXACT-V7-08

`CH4_rice_i=EF_i*t_i`

Finalidad: Emisión anual de metano por hectárea de arroz inundado. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 55; ecuación 8; 10.b, Flooded rice. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Cada sistema de arroz y período de cultivo.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| CH4_rice_i | Emisiones por sistema de arroz | kg CH4/ha/año | Resultado calculado | resultado | — |
| EF_i | Factor diario ajustado | kg CH4/ha/día | EXACT-V7-09 | resultado previo | — |
| t_i | Duración cultivo | días/año | Registros de siembra y cosecha | entrada | — |

## EXACT-V7-09

`EF_i=EFbaseline*EFbefore*EFduring*EFOA`

Finalidad: Factor diario de metano ajustado. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 55; ecuación 9; 10.b, Flooded rice. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Tabla RM-1 p.56: seleccionar por régimen real; factores de 2016.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| EF_i | Factor diario ajustado | kg CH4/ha/día | Resultado calculado | resultado | — |
| EFbaseline | Factor para inundación continua sin enmienda | kg CH4/ha/día | Valor histórico 1.30 | factor | — |
| EFbefore | Ajuste régimen hídrico previo | adimensional | Tabla RM-1, 1 / 0.68 / 1.90 según condición | factor | — |
| EFduring | Ajuste régimen hídrico durante cultivo | adimensional | Tabla RM-1, 1 / 0.56 / 0.27 según condición | factor | — |
| EFOA | Ajuste orgánico | adimensional | EXACT-V7-10 | resultado previo | — |

## EXACT-V7-10

`EFOA=(1+ROA*CFOA)^0.59`

Finalidad: Ajuste de metano por enmienda orgánica. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 57; ecuación 10; 10.b, Flooded rice. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Tabla RM-2; paja seca, otras enmiendas frescas; default histórico ROA=5.5 t/ha sustituible.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| EFOA | Factor de ajuste orgánico | adimensional | Resultado calculado | resultado | — |
| ROA | Tasa de aplicación orgánica | t/ha | Registro de masa aplicada por hectárea; default v7 5.5 | entrada | — |
| CFOA | Conversión por enmienda | ha/t (normalización de ROA) | Tabla RM-2: 0 quema/exportación; 1 paja incorporada reciente; 0.29 antigua; 0.05 compost; 0.14 estiércol; 0.5 abono verde | factor | — |
| 1 | Término base | adimensional | Constante de esta ecuación | constante | 1 |
| 0.59 | Exponente de ajuste | adimensional | Constante de esta ecuación | constante | 0.59 |

## EXACT-V7-RICE-FIRE

`GHGfire=MBiomass*CF*Gef`

Finalidad: Emisiones no-CO2 por quema de residuos de arroz. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 58; ecuación Sin número; 10.b, Non-CO2 GHG emissions. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Calcular por gas. Defaults históricos 5.5 t/ha, CF 0.8, Gef 0.07 N2O o 2.7 CH4.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| GHGfire | Emisión por gas | kg gas/ha | Resultado calculado | resultado | — |
| MBiomass | Masa seca disponible para combustión | t DM/ha | Medición o registro de residuos; default v7 5.5 | entrada | — |
| CF | Fracción consumida | adimensional | Valor histórico 0.8; método aplicable | factor | — |
| Gef | Factor por gas | kg gas/t DM quemada | Tabla IPCC 2006 2.5; valores históricos indicados | factor | — |

## EXACT-V7-ANNUAL-MAX

`M=max(M_practice)`

Finalidad: Potencial de mitigación representativo para cultivos anuales. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 50; ecuación Regla textual; 8.b, Annual systems, tabla Annual-1. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Formalización algebraica de regla descrita, no ecuación numerada; tomar máximo de prácticas seleccionadas, no sumar Tier 1; 20 años, suelo 0–30 cm.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| M | Potencial anual de mitigación | t CO2/ha/año | Resultado calculado | resultado | — |
| M_practice | Potencial por práctica seleccionada y clima | t CO2/ha/año | Tabla Annual-1: mejor agronomía, nutrientes, labranza, agua, estiércol | factor | — |

## EXACT-V7-PERENNIAL-C

`delta_C_AG=A*g_AG*dt`

Finalidad: Crecimiento de carbono de biomasa aérea de sistemas perennes. Fuente: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf. Página impresa: 53; ecuación Derivación dimensional; 9.c, Above and below ground biomass. Referencia histórica FAO EX-ACT v7 (enero 2016); no usar automáticamente factores de 2016 en la versión vigente. Expresión derivada de tasa documentada, no ecuación textual numerada; nueva plantación perenne después de conversión; tasa local Tier 2 preferible. No adoptar valores por defecto sin verificar situación.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| delta_C_AG | Incremento carbono aéreo | t C | Resultado calculado | resultado | — |
| A | Área de cultivo perenne | ha | Polígono del sistema | entrada | — |
| g_AG | Tasa de incremento de carbono aéreo | t C/ha/año | p.53: templado/boreal 2.1; tropical seco/montano 1.8; tropical húmedo (moist) 2.6; tropical muy húmedo (wet) 10; perenne que permanece perenne default histórico 0, no inferir ausencia de crecimiento real | factor | — |
| dt | Tiempo efectivo de crecimiento | años | Edad y calendario; limitar a período de aplicación de la tasa | entrada | — |

## WFP-RSMV-IMPROVED

`percentage_improved=100*E/D`

Finalidad: Porcentaje de hectáreas verificadas con condiciones biofísicas mejoradas. Fuente: https://monitoringhandbook.manuals.wfp.org/wfp-indicator-compendium/docs/wfp-outcome-template-2026-8. Página impresa: no aplica; ecuación Indicador 27; Indicator calculation, step 3. Versión 4.0, marzo 2026; grupos 1–3 y 10 FFA. D=E+F+G, D>0; clasificación relativa a línea base y control comparable. No equivale a t biomasa o tCO2; solo E% es indicador corporativo CRF.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| percentage_improved | Porcentaje de superficie evaluada mejoradas | % | Resultado calculado | resultado | — |
| E | Hectáreas clasificadas mejoradas | ha | AIMS: evaluación satelital posterior, línea base y control | entrada | — |
| D | Total hectáreas verificadas y evaluadas | ha | AIMS: polígonos verificados, sin duplicar | entrada | — |
| 100 | Factor porcentual | % | Constante de esta ecuación | constante | 100 |

## WFP-RSMV-MAINTAINED

`percentage_maintained=100*F/D`

Finalidad: Porcentaje de hectáreas verificadas con condiciones biofísicas mantenidas. Fuente: https://monitoringhandbook.manuals.wfp.org/wfp-indicator-compendium/docs/wfp-outcome-template-2026-8. Página impresa: no aplica; ecuación Indicador 27; Indicator calculation, step 3. Versión 4.0, marzo 2026; grupos 1–3 y 10 FFA. D=E+F+G, D>0; clasificación relativa a línea base y control comparable. No equivale a t biomasa o tCO2; solo E% es indicador corporativo CRF.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| percentage_maintained | Porcentaje de superficie evaluada mantenidas | % | Resultado calculado | resultado | — |
| F | Hectáreas clasificadas mantenidas | ha | AIMS: evaluación satelital posterior, línea base y control | entrada | — |
| D | Total hectáreas verificadas y evaluadas | ha | AIMS: polígonos verificados, sin duplicar | entrada | — |
| 100 | Factor porcentual | % | Constante de esta ecuación | constante | 100 |

## WFP-RSMV-DECLINED

`percentage_declined=100*G/D`

Finalidad: Porcentaje de hectáreas verificadas con condiciones biofísicas deterioradas. Fuente: https://monitoringhandbook.manuals.wfp.org/wfp-indicator-compendium/docs/wfp-outcome-template-2026-8. Página impresa: no aplica; ecuación Indicador 27; Indicator calculation, step 3. Versión 4.0, marzo 2026; grupos 1–3 y 10 FFA. D=E+F+G, D>0; clasificación relativa a línea base y control comparable. No equivale a t biomasa o tCO2; solo E% es indicador corporativo CRF.

| Símbolo | Significado | Unidad | Procedencia | Rol | Constante |
|---|---|---|---|---|---|
| percentage_declined | Porcentaje de superficie evaluada deterioradas | % | Resultado calculado | resultado | — |
| G | Hectáreas clasificadas deterioradas | ha | AIMS: evaluación satelital posterior, línea base y control | entrada | — |
| D | Total hectáreas verificadas y evaluadas | ha | AIMS: polígonos verificados, sin duplicar | entrada | — |
| 100 | Factor porcentual | % | Constante de esta ecuación | constante | 100 |

## Constantes históricas

- EXACT-V7-EF1-DEFAULT — 0.01 — FAO — Default histórico N2O-N por kg N aportado, p.51 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- EXACT-V7-R-CN — 15 — FAO — Default C:N para conversiones específicas p.34 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- EXACT-V7-EFBASELINE — 1.3 — FAO — kg CH4/ha/día, arroz inundación continua p.55 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- EXACT-V7-ROA — 5.5 — FAO — t/ha enmienda por defecto p.57 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- EXACT-V7-RICE-CF — 0.8 — FAO — Fracción combustión arroz p.58 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- EXACT-V7-RICE-EF-CH4 — 2.7 — FAO — kg CH4/t DM quemada p.58 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- EXACT-V7-RICE-EF-N2O — 0.07 — FAO — kg N2O/t DM quemada p.58 — https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf

## Referencias de uso institucional

- EXACT-2026-HANDBOOK — FAO — EX-ACT handbook — Guiding sustainable investments, julio 2026 — https://doi.org/10.4060/ce0739en — Manual vigente identificado en listado oficial; acceso al texto completo bloqueado, ecuaciones nuevas no extraídas.
- WFP-RSMV-2026 — WFP — RSMV indicador 27 v4.0 — https://monitoringhandbook.manuals.wfp.org/wfp-indicator-compendium/docs/wfp-outcome-template-2026-8 — Comparación espacial y temporal de vegetación/suelo con control; no es conversión a biomasa.
- IFAD-EXACT-ACCOUNTING — FIDA — Paris alignment greenhouse gas accounting analysis for IFAD investment portfolio in AFOLU — https://www.ifad.org/en/w/publications/paris-alignment-greenhouse-gas-accounting-analysis-for-ifad-investment-portfolio-in-the-afolu-sector — Aplicación institucional de contabilidad GEI; no atribuir algoritmos propios sin fuente.
- GEF-EXACT — GEF — GEF-9 Results Measurement Framework, mayo 2026 — https://www.thegef.org/sites/default/files/documents/2026-05/EN_GEF.C.71.Inf_.09%20Guidelines%20on%20the%20Implementation%20of%20the%20GEF-9%20RMS_V2.pdf — Recomienda herramientas FAO para beneficios GEI AFOLU; referencia p.30.
