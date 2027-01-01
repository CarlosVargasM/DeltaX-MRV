# Integridad del historial satelital, 2020 a 2026

Es una comprobación técnica propia. No es una certificación de un tercero.

## Resultado

| Qué se comprobó | Resultado |
|---|---|
| Archivos mensuales | 2.352 de 2.352: 28 territorios por 84 meses |
| Observaciones | 12.264.834 |
| Parcelas | 2.340; todas están en cada archivo de su territorio |
| Observaciones repetidas | 0 |
| Archivos con contenido idéntico | 0 |
| Meses sin observaciones | 0 |
| Imágenes distintas | 4.395; 0 fuera del catálogo |
| Imágenes que siguen disponibles en la fuente | 4.395 de 4.395 |
| Celdas calculadas de nuevo desde las bandas originales | 115 de 115 iguales, elegidas al azar |
| Archivos que acepta el consolidador de DeltaX-MRV, sin cambios | Los 84 meses de los 28 territorios |

## Corrección

Informé 12.264.864 observaciones. Son 12.264.834. Conté 30 de más: son de marzo de 2022 en los tres parques, de una colección que la serie no usa. Ninguna cifra del tablero sale de ellas.

## Calidad de las observaciones

- 6.599.671 cumplen la cobertura mínima y entran en los índices.
- 5.661.471 no la cumplen, casi siempre por nubes. Se conservan y no entran.
- 3.692 piden revisar la radiometría.
- 470 medias de EVI salen de −1 a 1. Se conservan con su valor; ver evi_revision.md.

## Comparación con lo que DeltaX-MRV ya publicaba

- 8.082 medias comparadas: 6.580 son iguales.
- El contorno de cada territorio es el mismo en todos los casos.
- Marzo de 2022 en los tres parques cambia: lo publicado usaba 2 imágenes y ahora son 14.
- En SV-20 hay diferencias de hasta 0,005: lo publicado no tenía valor en una parcela de 0,175 hectáreas.

## Observaciones por año

| Año | Observaciones |
|---|---|
| 2020 | 1.686.570 |
| 2021 | 1.638.324 |
| 2022 | 1.644.432 |
| 2023 | 1.642.002 |
| 2024 | 1.675.494 |
| 2025 | 1.985.166 |
| 2026 | 1.992.846 |

## Por territorio

| Territorio | Parcelas | Imágenes | Meses | Observaciones |
|---|---|---|---|---|
| PA-ANCON-01 | 1 | 1.082 | 84 | 6.492 |
| PA-BIOMUSEO-01 | 1 | 541 | 84 | 3.246 |
| PA-PNM-01 | 1 | 1.082 | 84 | 6.492 |
| SV-01 | 139 | 1.094 | 84 | 912.396 |
| SV-02 | 150 | 1.090 | 84 | 816.834 |
| SV-03 | 173 | 1.100 | 84 | 1.138.200 |
| SV-04 | 223 | 1.094 | 84 | 1.462.752 |
| SV-05 | 645 | 1.646 | 84 | 3.060.606 |
| SV-06 | 143 | 1.097 | 84 | 803.892 |
| SV-07 | 4 | 1.093 | 84 | 26.232 |
| SV-08 | 306 | 1.103 | 84 | 1.653.672 |
| SV-09 | 80 | 549 | 84 | 263.520 |
| SV-10 | 28 | 549 | 84 | 92.142 |
| SV-11 | 51 | 549 | 84 | 167.814 |
| SV-12 | 20 | 548 | 84 | 65.760 |
| SV-13 | 2 | 549 | 84 | 6.588 |
| SV-14 | 32 | 547 | 84 | 104.880 |
| SV-15 | 133 | 1.100 | 84 | 876.834 |
| SV-16 | 11 | 549 | 84 | 36.234 |
| SV-17 | 36 | 1.088 | 84 | 234.192 |
| SV-18 | 111 | 546 | 84 | 361.902 |
| SV-19 | 12 | 547 | 84 | 39.312 |
| SV-20 | 5 | 542 | 84 | 16.236 |
| SV-21 | 5 | 549 | 84 | 16.470 |
| SV-22 | 3 | 547 | 84 | 9.846 |
| SV-23 | 21 | 551 | 84 | 69.144 |
| SV-24 | 3 | 549 | 84 | 9.882 |
| SV-25 | 1 | 544 | 84 | 3.264 |

## Cómo seguir un dato hasta su origen

Cada observación guarda territorio, parcela, fecha y nombre de la imagen Sentinel-2. Con ese nombre se abre la imagen en la copia pública de Copernicus en AWS.

- SHA-256 de cada archivo: integridad_historica_archivos.csv
- Lista de imágenes: integridad_imagenes.json
- Muestra recalculada: integridad_fuente.json
