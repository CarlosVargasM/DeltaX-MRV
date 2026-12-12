# Fórmulas agrícolas y diccionario de variables — 02-12-2026

Referencias institucionales; no activan modelos. Símbolos abreviados, conservando cálculo original; los índices de año, escenario y unidad se aplican según el documento. Orígenes de datos son instrucciones de mapeo, no evidencia de disponibilidad. No imputar.

## GR-09 — Gold Standard 437 v1.0

Methane Emission Reduction by Adjusted Water Management Practice in Rice Cultivation (2023-07-06), ecuación 9, p. 14: https://globalgoals.goldstandard.org/standards/437_V1.0_LUF_AGR_Methane-emission-reduction-by-AWM-practice-in-rice-cultivation.pdf

**Fórmula:** `ER_y=(BE_y-PE_y)*(1-U_d)`

**Finalidad:** Reducción anual de emisiones. **Aplicabilidad:** Arroz; mejora elegible del régimen hídrico. Método general.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| ER_y | Reducción anual | t CO2e | Resultado de esta ecuación | resultado | — |
| BE_y | Emisiones de línea base del año | t CO2e | Cálculo sección 3.5 | entrada | — |
| PE_y | Emisiones del proyecto del año | t CO2e | Cálculo sección 3.6 | entrada | — |
| U_d | Descuento por incertidumbre (ingresar fracción, no porcentaje entero) | fracción | Secciones 3.8 y 6 | factor | — |

## GR-09S — Gold Standard 437 v1.0

Methane Emission Reduction by Adjusted Water Management Practice in Rice Cultivation (2023-07-06), ecuación 9 (simplificada), p. 15: https://globalgoals.goldstandard.org/standards/437_V1.0_LUF_AGR_Methane-emission-reduction-by-AWM-practice-in-rice-cultivation.pdf

**Fórmula:** `ER_y=EF_ER*A_y*L_y*0.001*GWP_CH4*(1-U_d)`

**Finalidad:** Reducción anual con factor de metano. **Aplicabilidad:** Arroz; mejora elegible del régimen hídrico. Micro y pequeña escala; si factor estacional omitir L_y.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| ER_y | Reducción anual | t CO2e | Resultado de esta ecuación | resultado | — |
| EF_ER | Diferencia ajustada de factor de metano | kg CH4/ha/día o temporada | GR-11 | resultado previo | — |
| A_y | Área cultivada del proyecto | ha | Polígonos y registros agrícolas | entrada | — |
| L_y | Días de cultivo del año | días/año | Fechas siembra y cosecha | entrada | — |
| 0.001 | Conversión kg a toneladas | t/kg | Documento oficial, misma ecuación | constante | 0.001 |
| GWP_CH4 | Potencial de calentamiento global CH4 | t CO2e/t CH4 | Valor oficial aplicable al programa y período | factor | — |
| U_d | Descuento incertidumbre | fracción | 15% para valores IPCC por defecto; otros casos según método | factor | — |

## GR-11 — Gold Standard 437 v1.0

Methane Emission Reduction by Adjusted Water Management Practice in Rice Cultivation (2023-07-06), ecuación 11, p. 15: https://globalgoals.goldstandard.org/standards/437_V1.0_LUF_AGR_Methane-emission-reduction-by-AWM-practice-in-rice-cultivation.pdf

**Fórmula:** `EF_ER=EF_BL-EF_P`

**Finalidad:** Diferencia entre factores de emisión. **Aplicabilidad:** Arroz; mejora elegible del régimen hídrico. Usar misma base temporal.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| EF_ER | Factor de reducción | kg CH4/ha/día o temporada | Resultado de esta ecuación | resultado | — |
| EF_BL | Factor de línea base | kg CH4/ha/día o temporada | GR-12 | resultado previo | — |
| EF_P | Factor del proyecto | kg CH4/ha/día o temporada | GR-13 | resultado previo | — |

## GR-12 — Gold Standard 437 v1.0

Methane Emission Reduction by Adjusted Water Management Practice in Rice Cultivation (2023-07-06), ecuación 12, p. 15: https://globalgoals.goldstandard.org/standards/437_V1.0_LUF_AGR_Methane-emission-reduction-by-AWM-practice-in-rice-cultivation.pdf

**Fórmula:** `EF_BL=EF_BL_c*SF_BL_w*SF_BL_p*SF_BL_o`

**Finalidad:** Factor ajustado de línea base. **Aplicabilidad:** Arroz; mejora elegible del régimen hídrico. Régimen de agua y enmiendas de escenario correspondiente.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| EF_BL | Factor ajustado | kg CH4/ha/día o temporada | Resultado de esta ecuación | resultado | — |
| EF_BL_c | Factor arroz inundado continuo sin enmiendas | kg CH4/ha/día o temporada | Factor documentado; nivel IPCC o datos admisibles por metodología | factor | — |
| SF_BL_w | Régimen hídrico durante cultivo | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.12; seleccionar según registros de manejo | factor | — |
| SF_BL_p | Régimen hídrico previo al cultivo | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.13; seleccionar según registros de manejo | factor | — |
| SF_BL_o | Tipo y cantidad de enmienda orgánica | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.14 y procedimiento aplicable; seleccionar según registros de manejo | factor | — |

## GR-13 — Gold Standard 437 v1.0

Methane Emission Reduction by Adjusted Water Management Practice in Rice Cultivation (2023-07-06), ecuación 13, p. 15: https://globalgoals.goldstandard.org/standards/437_V1.0_LUF_AGR_Methane-emission-reduction-by-AWM-practice-in-rice-cultivation.pdf

**Fórmula:** `EF_P=EF_BL_c*SF_P_w*SF_P_p*SF_P_o`

**Finalidad:** Factor ajustado del proyecto. **Aplicabilidad:** Arroz; mejora elegible del régimen hídrico. Régimen de agua y enmiendas de escenario correspondiente.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| EF_P | Factor ajustado | kg CH4/ha/día o temporada | Resultado de esta ecuación | resultado | — |
| EF_BL_c | Factor arroz inundado continuo sin enmiendas | kg CH4/ha/día o temporada | Factor documentado; nivel IPCC o datos admisibles por metodología | factor | — |
| SF_P_w | Régimen hídrico durante cultivo | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.12; seleccionar según registros de manejo | factor | — |
| SF_P_p | Régimen hídrico previo al cultivo | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.13; seleccionar según registros de manejo | factor | — |
| SF_P_o | Tipo y cantidad de enmienda orgánica | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.14 y procedimiento aplicable; seleccionar según registros de manejo | factor | — |

## GS-01 — Gold Standard 402 v1.0

Soil Organic Carbon Framework Methodology (2020-01), ecuación 1, p. 11: https://globalgoals.goldstandard.org/standards/402_V1.0_LUF_AGR_FM_Soil-Organic-Carbon-Framework-Methodolgy.pdf

**Fórmula:** `ER=(delta_C_SOC*44/12-PE-LK)*(1-BUF)`

**Finalidad:** Beneficio neto de GEI atribuible al proyecto. **Aplicabilidad:** Suelos minerales; cultivos elegibles según módulo de actividad. BUF=0 para reducciones de emisiones SOC; en secuestro aplicar regla de reserva.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| ER | Reducción emitible del período | t CO2e | Resultado de esta ecuación | resultado | — |
| delta_C_SOC | Cambio de carbono en suelo mineral | t C | GS-02 | resultado previo | — |
| 44/12 | Relación masa CO2/carbono | t CO2e/t C | Documento oficial, misma ecuación | constante | 3.6666666666666665 |
| PE | Emisiones adicionales del proyecto | t CO2e | Sección 10 | entrada | — |
| LK | Fugas de emisiones | t CO2e | Sección 11 | entrada | — |
| BUF | Fracción de reserva de cumplimiento | fracción | Requisitos de producto y sección 13 | factor | — |

## GS-02 — Gold Standard 402 v1.0

Soil Organic Carbon Framework Methodology (2020-01), ecuación 2, p. 11: https://globalgoals.goldstandard.org/standards/402_V1.0_LUF_AGR_FM_Soil-Organic-Carbon-Framework-Methodolgy.pdf

**Fórmula:** `delta_C_SOC=(SOC_t-SOC_0)*(1-UD)`

**Finalidad:** Cambio de reservas de carbono del suelo. **Aplicabilidad:** Suelos minerales; cultivos elegibles según módulo de actividad. Mismo ámbito y período comparables.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| delta_C_SOC | Cambio de stock de suelo | t C | Resultado de esta ecuación | resultado | — |
| SOC_t | Reserva al cierre | t C | Muestreo, literatura o factores admisibles; sección 7 | entrada | — |
| SOC_0 | Reserva al inicio | t C | Línea base; sección 6 | entrada | — |
| UD | Descuento incertidumbre | fracción | Sección 9 | factor | — |

## VA-03 — Verra VM0042 v2.2

Improved Agricultural Land Management (2025-10-21), ecuación 3, p. 36: https://verra.org/wp-content/uploads/2024/09/VM0042v2.2.pdf

**Fórmula:** `M_SOC=(M_sample/(pi*(D/2)^2*N)*10000)*OC`

**Finalidad:** Masa de carbono orgánico por capa de muestra. **Aplicabilidad:** Manejo agrícola mejorado; diversos cultivos sujetos a elegibilidad. Masa de suelo equivalente; índices n y dl corresponden a muestra y capa.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| M_SOC | Masa SOC por capa | kg C/ha | Resultado de esta ecuación | resultado | — |
| M_sample | Masa de suelo de la muestra por capa | g | Pesaje de muestra | entrada | — |
| D | Diámetro interno de barreno | mm | Ficha o medición de equipo | entrada | — |
| N | Número de testigos muestreados | conteo | Registro muestreo | entrada | — |
| OC | Concentración de carbono orgánico | g/kg | Análisis de laboratorio | entrada | — |
| pi | Constante geométrica | adimensional | Documento oficial, misma ecuación | constante | 3.141592653589793 |
| 10000 | Conversión conforme ecuación oficial | factor | Documento oficial, misma ecuación | constante | 10000 |

## VA-04 — Verra VM0042 v2.2

Improved Agricultural Land Management (2025-10-21), ecuación 4, p. 37: https://verra.org/wp-content/uploads/2024/09/VM0042v2.2.pdf

**Fórmula:** `SOC_model=100*BD_corr*d*OC`

**Finalidad:** Stock SOC para inicializar modelo. **Aplicabilidad:** Manejo agrícola mejorado; diversos cultivos sujetos a elegibilidad. OC debe expresarse como fracción de masa para coherencia dimensional con factor 100; convertir g/kg dividiendo por 1000. La p.37 no redefine OC; no aplicar 100 a g/kg directamente.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| SOC_model | Stock de carbono inicial | t C/ha | Resultado de esta ecuación | resultado | — |
| BD_corr | Densidad aparente corregida de suelo fino | g/cm3 | Muestreo; sección 8.2.1.5 | entrada | — |
| d | Profundidad de suelo | cm | Medición de capa | entrada | — |
| OC | Fracción másica de carbono orgánico | g/g | Laboratorio; convertir g/kg a g/g | entrada | — |
| 100 | Conversión g/cm2 a t/ha | factor | Documento oficial, misma ecuación | constante | 100 |

## VA-07 — Verra VM0042 v2.2

Improved Agricultural Land Management (2025-10-21), ecuación 7, p. 39: https://verra.org/wp-content/uploads/2024/09/VM0042v2.2.pdf

**Fórmula:** `EFF=FFC*EF_CO2`

**Finalidad:** Emisiones de combustibles agrícolas. **Aplicabilidad:** Manejo agrícola mejorado; diversos cultivos sujetos a elegibilidad. Por tipo de combustible j, unidad i, año t, escenario base.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| EFF | Emisiones por combustible | t CO2e | Resultado de esta ecuación | resultado | — |
| FFC | Consumo de combustible por tipo | L | Bitácora agrícola y facturas | entrada | — |
| EF_CO2 | Factor de combustión por tipo | t CO2e/L | Factor oficial aplicable; parámetros metodología | factor | — |

## VR-06 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 6, p. 26: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `EF_bsl=EF_bsl_c*SC_bsl_w*SC_bsl_p*SC_bsl_o`

**Finalidad:** Factor de metano ajustado. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. Escenario base; proyecto según sección 8.3.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| EF_bsl | Factor ajustado | kg CH4/ha/día | Resultado de esta ecuación | resultado | — |
| EF_bsl_c | Factor inundación continua sin enmiendas | kg CH4/ha/día | Factor admisible; historial y sección 8.2 | factor | — |
| SC_bsl_w | Ajuste régimen de agua durante cultivo | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.12; seleccionar según registros de manejo | factor | — |
| SC_bsl_p | Ajuste régimen de agua previo | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.13; seleccionar según registros de manejo | factor | — |
| SC_bsl_o | Ajuste enmiendas orgánicas | adimensional | VR-07 | resultado previo | — |

## VR-07 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 7, p. 26: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `SC_bsl_o=(1+SUM(ROA_a*CFOA_a))^0.59`

**Finalidad:** Ajuste por enmiendas orgánicas. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. Por tipo a; paja en masa seca, otras en masa fresca.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| SC_bsl_o | Ajuste de enmiendas | adimensional | Resultado de esta ecuación | resultado | — |
| ROA_a | Tasa de aplicación por enmienda | t/ha | Registros agrícolas y pesajes | entrada | — |
| CFOA_a | Conversión por tipo de enmienda | adimensional | IPCC 2019, vol.4 cap.5 tabla 5.14; seleccionar según registros de manejo | factor | — |
| 0.59 | Exponente de ajuste | adimensional | Documento oficial, misma ecuación | constante | 0.59 |
| 1 | Término base | adimensional | Documento oficial, misma ecuación | constante | 1 |

## VR-17 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 17, p. 30: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `CH4_bb=GWP_CH4*MB*CF_r*EF_CH4/(1000000*A_i)`

**Finalidad:** Metano por quema de residuos. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. QA3 si fuente está en límites del proyecto.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| CH4_bb | Emisión media de metano de quema | t CO2e/ha | Resultado de esta ecuación | resultado | — |
| GWP_CH4 | Potencial de calentamiento global CH4 | t CO2e/t CH4 | Valor oficial aplicable al programa y período | factor | — |
| MB | Masa de paja de arroz destinada a quema | kg | Registro de residuos y pesaje | entrada | — |
| CF_r | Fracción consumida por combustión | fracción | Factor admisible para paja | factor | — |
| EF_CH4 | Factor de emisión por quema de paja | g CH4/kg materia seca quemada | Factor oficial aplicable | factor | — |
| 1000000 | Conversión g a t | g/t | Documento oficial, misma ecuación | constante | 1000000 |
| A_i | Área de la unidad de cuantificación | ha | Delimitación georreferenciada y registro de parcelas | entrada | — |

## VR-19 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 19, p. 31: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `N2O_soil=(FSN+FON+FCR)*EF_N*(44/28)*GWP_N2O/A_i`

**Finalidad:** Óxido nitroso por aportes de nitrógeno. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. QA3; fuentes incluidas según tabla 1.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| N2O_soil | Emisión media de N2O del suelo | t CO2e/ha | Resultado de esta ecuación | resultado | — |
| FSN | Nitrógeno sintético total | t N | VR-20 | resultado previo | — |
| FON | Nitrógeno orgánico total | t N | VR-21 | resultado previo | — |
| FCR | Nitrógeno de residuos total | t N | VR-22 | resultado previo | — |
| EF_N | Factor N2O de adiciones de N en arroz inundado | t N2O-N/t N | Factor oficial aplicable | factor | — |
| 44/28 | Relación masas N2O/N | adimensional | Documento oficial, misma ecuación | constante | 1.5714285714285714 |
| GWP_N2O | Potencial de calentamiento global N2O | t CO2e/t N2O | Valor oficial aplicable al programa y período | factor | — |
| A_i | Área de la unidad de cuantificación | ha | Delimitación georreferenciada y registro de parcelas | entrada | — |

## VR-20 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 20, p. 31: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `FSN=SUM(M_SF*NC_SF)`

**Finalidad:** Nitrógeno aportado por fertilizante sintético. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. Sumar por tipo; definiciones en pp.31–32.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| FSN | Nitrógeno total | t N | Resultado de esta ecuación | resultado | — |
| M_SF | Masa por tipo de fertilizante sintético | t | Registro de aplicaciones o masa seca de residuos | entrada | — |
| NC_SF | Contenido de nitrógeno por unidad de masa | t N/t | Análisis o factor admisible por tipo | factor | — |

## VR-21 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 21, p. 31: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `FON=SUM(M_OF*NC_OF)`

**Finalidad:** Nitrógeno aportado por fertilizante orgánico. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. Sumar por tipo; definiciones en pp.31–32.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| FON | Nitrógeno total | t N | Resultado de esta ecuación | resultado | — |
| M_OF | Masa por tipo de fertilizante orgánico | t | Registro de aplicaciones o masa seca de residuos | entrada | — |
| NC_OF | Contenido de nitrógeno por unidad de masa | t N/t | Análisis o factor admisible por tipo | factor | — |

## VR-22 — Verra VM0051 v1.1

Improved Management in Rice Production Systems (2026-07-14), ecuación 22, p. 31: https://verra.org/documents/vm0051-improved-management-in-rice-production-systems-v1-1/

**Fórmula:** `FCR=SUM(M_CR*NC_CR)`

**Finalidad:** Nitrógeno aportado por residuos aéreos y subterráneos. **Aplicabilidad:** Arroz inundado; manejo mejorado y fuentes de emisión incluidas. Sumar por tipo; definiciones en pp.31–32.

| Variable | Significado | Unidad | Dato de origen | Rol | Constante |
|---|---|---|---|---|---|
| FCR | Nitrógeno total | t N | Resultado de esta ecuación | resultado | — |
| M_CR | Masa por tipo de residuos aéreos y subterráneos | t materia seca | Registro de aplicaciones o masa seca de residuos | entrada | — |
| NC_CR | Contenido de nitrógeno por unidad de masa | t N/t materia seca | Análisis o factor admisible por tipo | factor | — |
