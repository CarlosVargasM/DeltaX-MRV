# Cero, faltante, no válido o sin observar

El tablero distingue cuatro situaciones. Ninguna se reemplaza por otra ni se rellena.

| Situación | Qué significa | Cómo se ve |
|---|---|---|
| Cero real | Se midió y el valor es cero | 0 |
| Dato faltante | Debía existir y no está completo | — o punto ausente |
| Dato no válido | Existe, pero la medición está fuera de rango | No válido |
| Sin observaciones | Nadie midió, o las nubes taparon todo | Sin vista clara, o un texto que lo dice |

## Conteo por serie

| Serie | Registros | Cero real | Faltante | No válido | Sin observaciones |
|---|---:|---|---|---|---|
| Imágenes de satélite por territorio | 16.125 | No aplica: un índice de 0,000 es una medida | 643 con vista parcial, menos de 70 % del terreno | 4 | 4.082 sin ningún píxel claro |
| NDVI por celda y mes | 461.997 | 3 | 0 | Excluidos por el motor de MRV | 89.987 celdas sin imagen aceptada ese mes |
| Seis índices por celda y mes | 1.941.741 | No aplica | Ver la fila anterior | 25 valores imposibles, todos de EVI: vacíos en pantalla y conservados en el CSV | Ver la fila anterior |
| Clima diario, nueve variables | 183.880 | 2.288 días con lluvia cero | 10 | 0 | 0 |
| Lluvia GPM diaria | 44.082 | 21.161 días sin lluvia | 0 | 0 | Desde el 15-09-2026 la fuente todavía no publica |
| Caudal diario simulado | 63.175 | 381 | 0 | 0 | 1 territorio sin río modelado: el Biomuseo |
| Absorción diaria de CO₂ | 70.336 | 0 | 1.122 días sin imagen clara cerca | 0 | 0 |
| Celdas móviles a 5 km | 28 | No se afirma | 0 | 0 | 2 territorios sin registros: no prueba falta de señal |
| Huellas láser de biomasa (GEDI) | 28 | 5 territorios con cero huellas en las pasadas consultadas | 0 | 221 huellas de 2019, fuera del período | Pasadas nuevas sin consultar (brecha 6) |
| Altura láser ICESat-2 | 28 | No se afirma | 28 territorios sin búsqueda anterior a diciembre de 2026 (brecha 8) | 0 | Cero muestras en las bases de EarthEngine |

## Resolución original y remuestreo

| Dato | Resolución original | En el tablero |
|---|---|---|
| Sentinel-2: NDVI, EVI, SAVI | 10 metros | Píxel de 10 metros en una fecha; media por celda o territorio en las demás |
| Sentinel-2: NDRE, NDMI, NBR | 20 metros | Media por celda o territorio. No se presentan a 10 metros |
| Clima NASA POWER | Unos 50 kilómetros; radiación, unos 100 | Valor regional, no de la finca |
| Lluvia GPM | Unos 10 kilómetros | Valor de la celda |
| SoilGrids | 250 metros | Valor original del cuadro, sin dividirlo |
| OpenLandMap | 30 metros | Valor original, al lado de SoilGrids |
| Altura de árboles CHMv2 | Cerca de 1 metro, modelo | Estimada, no medida con láser |
| Caudal GEOGLOWS | Tramo de río, modelo | Simulado |

Nada estimado se presenta como certificado.
