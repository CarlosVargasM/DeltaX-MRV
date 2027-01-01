# EVI fuera de rango: origen y causa de cada registro

Los 25 registros son reales en el archivo y están bien calculados, pero no describen la vegetación. El satélite vio bruma, nube fina o un punto muy brillante que la máscara de nubes dejó pasar. Vienen de 9 imágenes y 16 celdas-mes: una celda que pertenece a varios territorios aparece una vez en cada uno.

## Qué se comprobó

- **Fuente.** Sentinel-2 nivel 2A, Copernicus, servido por Earth Search. Los 25 son de la colección `sentinel-2-c1-l2a`.
- **Factor de escala.** 0,0001, con desfase −0,1. Es el correcto para estas imágenes: no es la causa.
- **Cálculo.** Cada registro se recalculó desde las bandas originales azul, roja e infrarroja. Los 55 coinciden con lo guardado.
- **Causa.** EVI = 2,5 × (infrarrojo − rojo) ÷ (infrarrojo + 6 × rojo − 7,5 × azul + 1). Cuando el azul es alto, el divisor se acerca a cero y el resultado se dispara. Con un divisor de 0,0006, un solo punto dio un EVI de 886.
- **Por qué pasó.** La clasificación de la escena marcó esos puntos como vegetación o suelo. El motor de DeltaX-MRV solo exige un divisor mayor que 0,000001 y no limita el EVI.
- **Referencia de rango.** El producto EVI de la NASA (MOD13) usa de −0,2 a 1.

## Los 25 registros

| N.º | Territorio | Mes | Celda H3 | EVI guardado | Imagen | Hora UTC | EVI en la imagen | Recalculado | Azul | Denominador menor | Clase de la escena | Sin esa imagen | Causa |
|---:|---|---|---|---:|---|---|---:|---:|---:|---:|---|---:|---|
| 1 | SV-11 | 2023-04 | 8a6d75a2502ffff | 8,277 | S2B_T16PCV_20230426T161739_L2A | 26-04-2023 16:29 | 24,493 | 24,493 | 0,460 | 0,0021 | suelo sin vegetación | 0,169 | Bruma o nube fina sin detectar |
| 2 | PA-BIOMUSEO-01 | 2023-09 | 8a66a50484b7fff | 4,677 | S2B_T17PPK_20230901T154552_L2A | 01-09-2023 15:51 | 8,827 | 8,827 | 0,103 | 0,0006 | vegetación, suelo sin vegetación | 0,527 | Uno o dos puntos muy brillantes |
| 3 | SV-11 | 2020-05 | 8a6d75b194affff | 2,864 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 10,058 | 10,058 | 0,352 | 0,0007 | suelo sin vegetación | 0,466 | Bruma o nube fina sin detectar |
| 4 | SV-21 | 2020-05 | 8a6d75b194affff | 2,864 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 10,058 | 10,058 | 0,352 | 0,0007 | suelo sin vegetación | 0,466 | Bruma o nube fina sin detectar |
| 5 | SV-05 | 2024-05 | 8a6d66c9a5affff | 2,446 | S2B_T16PCA_20240520T162745_L2A | 20-05-2024 16:29 | 2,446 | 2,446 | 0,362 | 0,1184 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 6 | SV-18 | 2024-05 | 8a6d66c9a5affff | 2,446 | S2B_T16PCA_20240520T162745_L2A | 20-05-2024 16:29 | 2,446 | 2,446 | 0,362 | 0,1184 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 7 | SV-05 | 2024-05 | 8a6d66c9a437fff | 2,296 | S2B_T16PCA_20240520T162745_L2A | 20-05-2024 16:29 | 2,296 | 2,296 | 0,354 | 0,0944 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 8 | SV-18 | 2024-05 | 8a6d66c9a437fff | 2,296 | S2B_T16PCA_20240520T162745_L2A | 20-05-2024 16:29 | 2,296 | 2,296 | 0,354 | 0,0944 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 9 | SV-07 | 2024-05 | 8a6d75844b57fff | 2,236 | S2B_T16PCV_20240520T162745_L2A | 20-05-2024 16:29 | 3,936 | 3,936 | 0,352 | 0,1496 | suelo sin vegetación | 0,536 | Bruma o nube fina sin detectar |
| 10 | SV-05 | 2024-05 | 8a6d66c9a51ffff | 1,961 | S2B_T16PCA_20240520T162745_L2A | 20-05-2024 16:29 | 1,961 | 1,961 | 0,350 | 0,0812 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 11 | SV-18 | 2024-05 | 8a6d66c9a51ffff | 1,961 | S2B_T16PCA_20240520T162745_L2A | 20-05-2024 16:29 | 1,961 | 1,961 | 0,350 | 0,0812 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 12 | SV-06 | 2024-05 | 8a6d75844b5ffff | 1,905 | S2B_T16PCV_20240520T162745_L2A | 20-05-2024 16:29 | 3,348 | 3,348 | 0,358 | 0,1594 | suelo sin vegetación | 0,462 | Bruma o nube fina sin detectar |
| 13 | SV-07 | 2024-05 | 8a6d75844b5ffff | 1,905 | S2B_T16PCV_20240520T162745_L2A | 20-05-2024 16:29 | 3,348 | 3,348 | 0,358 | 0,1594 | suelo sin vegetación | 0,462 | Bruma o nube fina sin detectar |
| 14 | SV-08 | 2024-05 | 8a6d75844b5ffff | 1,905 | S2B_T16PCV_20240520T162745_L2A | 20-05-2024 16:29 | 3,348 | 3,348 | 0,358 | 0,1594 | suelo sin vegetación | 0,462 | Bruma o nube fina sin detectar |
| 15 | SV-11 | 2020-05 | 8a6d75b1941ffff | 1,873 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 6,064 | 6,064 | 0,350 | 0,0062 | suelo sin vegetación | 0,476 | Bruma o nube fina sin detectar |
| 16 | SV-21 | 2020-05 | 8a6d75b1941ffff | 1,873 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 6,064 | 6,064 | 0,350 | 0,0062 | suelo sin vegetación | 0,476 | Bruma o nube fina sin detectar |
| 17 | SV-01 | 2025-09 | 8a6d74a91a8ffff | 1,808 | S2A_T15PZR_20250922T163333_L2A | 22-09-2025 16:39 | 4,685 | 4,685 | 0,643 | 0,0082 | suelo sin vegetación | 0,369 | Bruma o nube fina sin detectar |
| 18 | SV-11 | 2020-05 | 8a6d75a24acffff | 1,712 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 5,555 | 5,555 | 0,345 | 0,0038 | suelo sin vegetación | 0,432 | Bruma o nube fina sin detectar |
| 19 | SV-05 | 2023-06 | 8a6d66464b27fff | 1,687 | S2A_T16PCA_20230610T161903_L2A | 10-06-2023 16:29 | 3,811 | 3,811 | 0,447 | 0,0520 | suelo sin vegetación | 0,625 | Bruma o nube fina sin detectar |
| 20 | SV-11 | 2020-05 | 8a6d75b1bb27fff | 1,675 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 5,322 | 5,322 | 0,362 | 0,0017 | suelo sin vegetación | 0,459 | Bruma o nube fina sin detectar |
| 21 | SV-21 | 2020-05 | 8a6d75b1bb27fff | 1,675 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 5,322 | 5,322 | 0,362 | 0,0017 | suelo sin vegetación | 0,459 | Bruma o nube fina sin detectar |
| 22 | SV-11 | 2020-05 | 8a6d75b1bb2ffff | 1,596 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 5,579 | 5,579 | 0,421 | 0,0032 | suelo sin vegetación | 0,269 | Bruma o nube fina sin detectar |
| 23 | SV-21 | 2020-05 | 8a6d75b1bb2ffff | 1,596 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 5,579 | 5,579 | 0,421 | 0,0032 | suelo sin vegetación | 0,269 | Bruma o nube fina sin detectar |
| 24 | SV-01 | 2023-07 | 8a6d74a9e0affff | 1,588 | S2B_T16PBA_20230718T163324_L2A | 18-07-2023 16:39 | 2,466 | 2,466 | 0,029 | 0,0028 | vegetación, suelo sin vegetación | 0,710 | Uno o dos puntos muy brillantes |
| 25 | SV-19 | 2023-04 | 8a6d66792287fff | 1,552 | S2B_T16PCV_20230416T161949_L2A | 16-04-2023 16:29 | 3,939 | 3,939 | 0,337 | 0,0112 | suelo sin vegetación | 0,358 | Bruma o nube fina sin detectar |

Azul y divisor son reflectancias de la imagen. «Sin esa imagen» es la media de los otros días del mes; una raya indica que fue la única imagen del mes.

## Otros 30 registros de 1,00 a 1,54 o por debajo de −0,2

No estaban en la cuenta anterior, porque el tablero solo apartaba los mayores de 1,54. Con el rango de la NASA también deben revisarse.

| N.º | Territorio | Mes | Celda H3 | EVI guardado | Imagen | Hora UTC | EVI en la imagen | Recalculado | Azul | Denominador menor | Clase de la escena | Sin esa imagen | Causa |
|---:|---|---|---|---:|---|---|---:|---:|---:|---:|---|---:|---|
| 26 | SV-06 | 2024-05 | 8a6d75844b57fff | 1,540 | S2B_T16PCV_20240520T162745_L2A | 20-05-2024 16:29 | 3,936 | 3,936 | 0,352 | 0,1496 | suelo sin vegetación | 0,536 | Bruma o nube fina sin detectar |
| 27 | SV-08 | 2024-05 | 8a6d75844b57fff | 1,540 | S2B_T16PCV_20240520T162745_L2A | 20-05-2024 16:29 | 3,936 | 3,936 | 0,352 | 0,1496 | suelo sin vegetación | 0,536 | Bruma o nube fina sin detectar |
| 28 | PA-ANCON-01 | 2020-07 | 8a66a504e9b7fff | 1,435 | S2B_T17PPL_20200728T154552_L2A | 28-07-2020 15:50 | 1,768 | 1,768 | 0,195 | 0,2245 | vegetación, suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 29 | SV-19 | 2023-04 | 8a6d667922b7fff | 1,353 | S2B_T16PCV_20230416T161949_L2A | 16-04-2023 16:29 | 2,252 | 2,252 | 0,311 | 0,2490 | vegetación, suelo sin vegetación | 0,903 | Bruma o nube fina sin detectar |
| 30 | SV-11 | 2020-05 | 8a6d75a24ac7fff | 1,211 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 2,525 | 2,525 | 0,357 | 0,0155 | suelo sin vegetación | 0,554 | Bruma o nube fina sin detectar |
| 31 | SV-11 | 2020-05 | 8a6d75a25d97fff | 1,206 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 2,836 | 2,836 | 0,357 | 0,0259 | suelo sin vegetación | 0,391 | Bruma o nube fina sin detectar |
| 32 | PA-ANCON-01 | 2025-06 | 8a66a50416cffff | 1,122 | S2B_T17PPK_20250602T154816_L2A | 02-06-2025 15:50 | 1,122 | 1,122 | 0,261 | 0,2043 | suelo sin vegetación | — | Bruma o nube fina sin detectar |
| 33 | PA-PNM-01 | 2020-05 | 8a66a50459b7fff | 1,094 | S2A_T17PPK_20200514T155043_L2A | 14-05-2020 15:51 | 1,095 | 1,095 | 0,140 | 0,7306 | vegetación, suelo sin vegetación | — | Bruma leve |
| 34 | PA-PNM-01 | 2020-05 | 8a66a5045c57fff | 1,081 | S2A_T17PPK_20200514T155043_L2A | 14-05-2020 15:51 | 1,081 | 1,081 | 0,118 | 1,1404 | vegetación | — | Bruma leve |
| 35 | PA-PNM-01 | 2025-11 | 8a66a50459a7fff | 1,079 | S2B_T17PPL_20251129T154541_L2A | 29-11-2025 15:50 | 1,079 | 1,079 | 0,135 | 0,4849 | vegetación, suelo sin vegetación | — | Uno o dos puntos muy brillantes |
| 36 | PA-ANCON-01 | 2020-04 | 8a66a50416effff | 1,056 | S2B_T17PPK_20200419T155015_L2A | 19-04-2020 15:50 | 1,056 | 1,056 | 0,129 | 0,9912 | vegetación, suelo sin vegetación | — | Bruma leve |
| 37 | PA-ANCON-01 | 2020-06 | 8a66a504e9b7fff | 1,052 | S2B_T17PPL_20200608T155000_L2A | 08-06-2020 15:50 | 1,057 | 1,057 | 0,088 | 1,0719 | vegetación | — | Bruma leve |
| 38 | SV-23 | 2022-05 | 8a6d75b49357fff | 1,052 | S2B_16PCV_20220531_0_L2A | 31-05-2022 16:29 | 1,052 | 1,052 | 0,101 | 1,1517 | vegetación | — | Bruma leve |
| 39 | PA-ANCON-01 | 2026-12 | 8a66a5041767fff | 1,044 | S2A_T17PPK_20261231T154654_L2A | 31-12-2026 15:50 | 2,665 | 2,665 | 0,584 | 0,0017 | suelo sin vegetación | 0,719 | Bruma o nube fina sin detectar |
| 40 | SV-04 | 2021-08 | 8a6d7406ec07fff | 1,044 | S2B_T15PZR_20210817T163341_L2A | 17-08-2021 16:39 | 1,044 | 1,044 | 0,077 | 0,0727 | vegetación, suelo sin vegetación | — | Uno o dos puntos muy brillantes |
| 41 | SV-11 | 2022-09 | 8a6d75b194c7fff | 1,043 | S2A_16PCV_20220903_0_L2A | 03-09-2022 16:30 | 1,043 | 1,043 | 0,081 | 0,7215 | vegetación, suelo sin vegetación | — | Bruma leve |
| 42 | SV-21 | 2022-09 | 8a6d75b194c7fff | 1,043 | S2A_16PCV_20220903_0_L2A | 03-09-2022 16:30 | 1,043 | 1,043 | 0,081 | 0,7215 | vegetación, suelo sin vegetación | — | Bruma leve |
| 43 | PA-ANCON-01 | 2020-04 | 8a66a5041657fff | 1,023 | S2B_T17PPK_20200419T155015_L2A | 19-04-2020 15:50 | 1,024 | 1,024 | 0,135 | 0,8988 | vegetación | — | Bruma leve |
| 44 | SV-08 | 2020-08 | 8a6d66493277fff | 1,019 | S2B_T16PCV_20200819T161755_L2A | 19-08-2020 16:29 | 1,019 | 1,019 | 0,037 | 1,5253 | vegetación | — | Vegetación densa, valor real |
| 45 | PA-ANCON-01 | 2020-06 | 8a66a504165ffff | 1,017 | S2B_T17PPK_20200608T155000_L2A | 08-06-2020 15:50 | 1,017 | 1,017 | 0,077 | 1,2314 | vegetación | — | Bruma leve |
| 46 | SV-16 | 2023-06 | 8a6d75166a4ffff | 1,011 | S2B_T16PCV_20230615T162740_L2A | 15-06-2023 16:30 | 1,012 | 1,012 | 0,038 | 1,4462 | vegetación | 1,011 | Vegetación densa, valor real |
| 47 | SV-14 | 2021-08 | 8a6d758dc777fff | 1,010 | S2B_T16PCV_20210824T161729_L2A | 24-08-2021 16:29 | 1,053 | 1,053 | 0,039 | 1,4965 | vegetación | 0,989 | Vegetación densa, valor real |
| 48 | PA-PNM-01 | 2020-05 | 8a66a5045d77fff | 1,007 | S2A_T17PPK_20200514T155043_L2A | 14-05-2020 15:51 | 1,007 | 1,007 | 0,098 | 1,0391 | vegetación, suelo sin vegetación | — | Bruma leve |
| 49 | SV-16 | 2023-06 | 8a6d75160daffff | 1,006 | S2B_T16PCV_20230615T162740_L2A | 15-06-2023 16:30 | 1,010 | 1,010 | 0,038 | 1,4838 | vegetación | 1,001 | Vegetación densa, valor real |
| 50 | SV-11 | 2020-05 | 8a6d75a24adffff | 1,005 | S2A_T16PCV_20200506T162606_L2A | 06-05-2020 16:29 | 2,732 | 2,732 | 0,381 | 0,0065 | suelo sin vegetación | 0,430 | Bruma o nube fina sin detectar |
| 51 | SV-23 | 2024-09 | 8a6d75a654d7fff | 1,004 | S2B_T16PCV_20240907T162538_L2A | 07-09-2024 16:29 | 1,062 | 1,062 | 0,051 | 1,5212 | vegetación | 0,947 | Vegetación densa, valor real |
| 52 | PA-PNM-01 | 2020-05 | 8a66a50636d7fff | 1,003 | S2A_T17PPK_20200514T155043_L2A | 14-05-2020 15:51 | 1,002 | 1,002 | 0,102 | 1,1514 | vegetación | — | Bruma leve |
| 53 | PA-PNM-01 | 2021-04 | 8a66a5045cf7fff | 1,003 | S2B_T17PPK_20210424T154544_L2A | 24-04-2021 15:50 | 1,003 | 1,003 | 0,120 | 0,9930 | vegetación, suelo sin vegetación | — | Bruma leve |
| 54 | SV-11 | 2023-04 | 8a6d75a2515ffff | 1,003 | S2B_T16PCV_20230426T161739_L2A | 26-04-2023 16:29 | 2,906 | 2,906 | 0,452 | 0,0174 | suelo sin vegetación | 0,179 | Bruma o nube fina sin detectar |
| 55 | PA-ANCON-01 | 2020-12 | 8a66a504e92ffff | -0,433 | S2B_T17PPL_20201225T154933_L2A | 25-12-2020 15:50 | -1,766 | -1,766 | 0,809 | 0,0064 | suelo sin vegetación | 0,223 | Nube sin detectar |

## Alcance completo

De 2.754.045 observaciones de EVI aceptadas por celda e imagen, 491 están fuera de −0,2 a 1:

| Causa | Observaciones |
|---|---:|
| Bruma leve | 240 |
| Bruma o nube fina sin detectar | 147 |
| Vegetación densa, valor real | 87 |
| Uno o dos puntos muy brillantes | 13 |
| Nube sin detectar | 4 |

Está cada una en `evi_observaciones_fuera_de_rango.csv`.

## Efecto en las cifras del tablero

**Media mensual de EVI del territorio.** Cambia más de 0,01 en 10 casos:

| Territorio | Mes | EVI original | Sin las imágenes no válidas |
|---|---|---:|---:|
| SV-07 | 2024-05 | 1,357 | 0,462 |
| SV-21 | 2020-05 | 0,896 | 0,371 |
| PA-BIOMUSEO-01 | 2023-09 | 1,005 | 0,556 |
| SV-11 | 2020-05 | 0,615 | 0,371 |
| PA-BIOMUSEO-01 | 2023-05 | 0,474 | 0,394 |
| SV-18 | 2024-05 | 0,441 | 0,403 |
| SV-11 | 2023-04 | 0,343 | 0,317 |
| PA-BIOMUSEO-01 | 2020-10 | 0,637 | 0,618 |
| SV-09 | 2020-05 | 0,602 | 0,586 |
| SV-23 | 2023-04 | 0,196 | 0,185 |

**Absorción bruta anual de CO₂.** El modelo usa el EVI. Cambia más de 0,5 % en 6 casos:

| Territorio | Año | Original, t/ha | Sin las imágenes no válidas, t/ha | Diferencia |
|---|---|---:|---:|---:|
| SV-07 | 2024 | 103,0 | 85,2 | −17,3 % |
| PA-BIOMUSEO-01 | 2023 | 105,4 | 91,6 | −13,0 % |
| SV-21 | 2020 | 86,4 | 77,0 | −10,9 % |
| SV-11 | 2020 | 88,1 | 84,1 | −4,6 % |
| SV-18 | 2024 | 71,2 | 70,5 | −1,0 % |
| SV-11 | 2023 | 89,2 | 88,8 | −0,5 % |

En 2025 y 2026 el efecto máximo es de 0,2 %.

**NDVI.** La misma bruma también lo altera, aunque quede dentro de rango. Cambia más de 0,01 en 6 casos; el mayor es PA-ANCON-01 en 2026-12, de 0,780 a 0,860.

Las columnas «sin las imágenes no válidas» son una comprobación. Quitan la imagen completa en la parcela que contiene la celda, no solo la celda.

## Qué se hizo y qué no

- Los datos originales siguen iguales en los archivos, en GitHub y en las descargas.
- El tablero muestra el valor original, lo rotula «No válido» y da la imagen, la fecha, la causa y el valor sin esa imagen. Esas celdas no entran en los colores del mapa, las medianas ni las comparaciones.
- El motor de DeltaX-MRV no se cambió.

## Corrección propuesta, sin aplicar

En `engine/sentinel_indices.py`, no aceptar un EVI cuando el divisor sea menor que 0,5 o el resultado quede fuera de −0,2 a 1, y marcar la imagen para revisión cuando el azul supere 0,15. Requiere autorización, porque cambia el motor y obliga a recalcular los meses afectados.
