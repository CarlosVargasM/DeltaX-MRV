# Control de calidad del EVI

El EVI usa la banda azul para corregir la atmósfera. Con bruma, nube fina o superficies muy brillantes esa corrección falla: el divisor se acerca a cero y el valor se dispara. La clasificación de escena (SCL) no siempre marca esos píxeles como nube.

## Qué se conserva

- Ningún valor original se cambia, se recorta ni se elimina. `mean`, `valid_pixels` y los rásteres de cada observación quedan igual que antes.
- Cada observación de EVI suma el bloque `evi_quality`: píxeles válidos, píxeles por marca, media con control y estado.
- Cada valor mensual de EVI guarda al lado `original`, con la media y los días anteriores al control.

## Criterios

Están en `engine/sql/026_evi_quality.sql` y los aplica `engine/evi_quality.py`.

| Código | Marca | Regla | Efecto |
|---|---|---|---|
| EVQ-01 y EVQ-02 | `haze_or_bright` | azul − 0,5 × rojo > 0,08 | No entra en los indicadores derivados |
| EVQ-03 | `unstable_divisor` | NIR + 6 × rojo − 7,5 × azul + 1 < 0,5 | No entra en los indicadores derivados |
| EVQ-04 y EVQ-05 | `outside_reference` | EVI fuera de −0,2 a 1 | Solo revisión. El píxel se usa |

Un EVI mayor que 1 no basta para descartar: la vegetación densa y sana también lo supera (NDVI medio 0,83 y azul bajo). Por eso esa marca es solo de revisión.

La probabilidad de nube del producto no se usa: después de la SCL casi no quedan píxeles con 20 % o más.

## Qué cambia

- **Día elegido:** si hay dos imágenes del mismo día, para EVI se prefiere la que tiene más píxeles válidos después del control.
- **Mes:** la media usa solo días que pasan la cobertura mínima con píxeles válidos.
- **Absorción de CO₂:** `daily_gpp.py`, `observation_carbon.py` y la incertidumbre mensual leen el EVI con control.
- **Otros índices:** NDVI, SAVI, NDRE, NDMI y NBR no cambian.
- **Archivos anteriores:** sin `evi_quality`, se leen como antes.

## Qué no cambia

- Los índices de una sola imagen (`parcel_indices.run`, `hexagon_indices.partition`) informan la calidad, pero su ráster y su orden son los originales.
- Los demás índices tampoco se corrigen por bruma. Un día con bruma también puede bajar el NDVI.
- Son criterios técnicos propios, apoyados en la literatura que cita el SQL. No son una certificación.

## Resultado sobre el historial, de enero de 2020 a diciembre de 2026

- 2.352 medias mensuales en 28 territorios: 1.368 cambian y 84 cambian más de 0,01.
- El control marca como no válido el 0,66 % de los píxeles: 1.118.006 de 170.216.918.
- Después del control, ninguna media mensual queda fuera de −0,2 a 1. Antes había dos.
- Un mes queda sin dato válido: PA-ANCON-01 en abril de 2024. Su valor original se conserva.
- Mayor cambio mensual: SV-07 en mayo de 2024, de 1,357 a 0,462.

`data/history` empieza ahora en enero de 2020. En los meses que ya estaban publicados solo cambia el EVI. En marzo de 2022 los tres parques tenían dos imágenes o menos por territorio; se completó el mes y lo anterior quedó en `replaced`. De enero a noviembre de 2022 las imágenes vienen de `sentinel-2-l2a`, indicado en `collection`. Su NDVI es 0,0065 menor que el de la colección actual.

## Recalcular

```bash
python engine/monthly_h3.py --help
```

Los meses publicados antes de esta versión conservan su valor en `original` cuando se recalculan. `tests/test_evi_quality.py` comprueba los originales, las marcas, el mes y el historial publicado.
