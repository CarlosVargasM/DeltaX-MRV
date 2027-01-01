# Tablas científicas

**`copernicus_decenal.csv`** Copernicus cada diez días, 22 variables y 251 fechas por territorio.

- Tipo: medición por satélite. 7028 filas.
- Período: 2020-01-01 a 2026-12-11.
- Fuente: Copernicus Land Monitoring Service, 300 m, versión 2; DeltaX-MRV, clms.794b70b45333.
- Calidad: Calidad y número de observaciones por fecha; RT6 es la versión definitiva.
- Licencia: Copernicus, libre con cita.
- Actualización: Cada diez días; las versiones provisionales se reemplazan por la definitiva.

**`co2_ponderado.csv`** Estudio de la absorción bruta de CO₂ con cuatro formas de ajuste. No reemplaza la cifra oficial.

- Tipo: estimación. 28 filas.
- Período: 2023 a 2026.
- Fuente: Copernicus GDMP 300 m, Sentinel-2 y DeltaX-MRV; modelos/co2_ponderado.py.
- Calidad: Probada escondiendo bloques de 1 km; no reemplaza la cifra oficial.
- Licencia: Copernicus, libre con cita.
- Actualización: Una vez, para decidir el método.

**`cinco_reservas.csv`** Cinco reservas de carbono por hectárea, en las parcelas de monitoreo.

- Tipo: estimación. 28 filas.
- Período: Mapa de madera de 2024.
- Fuente: ESA CCI 2024, SoilGrids, IPCC 2019 y AR-TOOL12.
- Calidad: Margen de cada mapa y rango del factor de raíz; sin medición en terreno.
- Licencia: Fuentes abiertas con cita; cálculo de DeltaX.
- Actualización: Anual.

**`indicadores_circulos.csv`** Círculos de las 25 cooperativas: indicadores por mes. Ámbito: territorio completo.

- Tipo: observación de satélite. 5625 filas al 1 de enero de 2027.
- Período: desde 2024-12.
- Fuente: Sentinel-2 L2A, Copernicus; informes de la Tarea 7.
- Calidad: Promedio de las imágenes del mes con al menos 70 % del círculo despejado, ponderado por píxeles.
- Notas: Sin CO2. Incluye las 179 imágenes de Marías 93 y El Sunza recuperadas el 1 de enero de 2027.
- Licencia: Libre, con cita de Copernicus.
- Actualización: Mensual, desde el día 6 del mes siguiente y después de publicar las parcelas, con el proceso `monthly-history.yml`. El último mes terminado está en `cerrado_hasta`, en `metadatos.json`; uno posterior está incompleto.

**`circulos_por_imagen.csv.gz`** Círculos de las 25 cooperativas: indicadores por imagen. Ámbito: territorio completo.

- Tipo: observación de satélite. 11740 filas al 1 de enero de 2027.
- Período: desde 2024-12.
- Fuente: Sentinel-2 L2A, Copernicus; informes de la Tarea 7.
- Calidad: Valores originales de la Tarea 7, imagen por imagen, sin filtrar.
- Notas: Sin CO2. Incluye las 179 imágenes de Marías 93 y El Sunza recuperadas el 1 de enero de 2027.
- Licencia: Libre, con cita de Copernicus.
- Actualización: Mensual, desde el día 6 del mes siguiente y después de publicar las parcelas, con el proceso `monthly-history.yml`. El último mes terminado está en `cerrado_hasta`, en `metadatos.json`; uno posterior está incompleto.

## Cómo se usan

`consumo/leer.py tabla NOMBRE` lee cualquiera de las 22 tablas desde cualquier repositorio y comprueba su SHA-256.

## Dos ámbitos separados

| | Parcelas | Territorio completo |
|---|---|---|
| Tablas | `consumo/indices_mensuales.csv` y las demás | `indicadores_circulos.csv` y `circulos_por_imagen.csv.gz` |
| Qué describe | Campos asignados por el maestro | Círculo con toda la superficie declarada |
| Uso | Indicador agrícola | Contexto territorial |
| Píxeles de los índices | Vegetación y suelo desnudo | Solo vegetación |

No se restan, no se suman y ninguno reemplaza al otro. `ambitos('SV-05')`, en `consumo/leer.py`, los entrega por separado.

## Alcance territorial de las parcelas

Cada fila describe las parcelas candidatas que el maestro asigna al territorio, no la finca ni su límite legal. Los bosques y demás usos del suelo se registran aparte, en los círculos de la Tarea 7.

Cada tabla está una sola vez en GitHub. `metadatos.json` trae las unidades de cada columna. Ninguna es una medición certificada en terreno.

## Historial del aviso

Esta sección es histórica. No describe la situación actual de ninguna cooperativa.

- **Cambio:** el 1 de enero de 2027 se reemplazó el aviso y se retiró la clasificación «en revisión».
- **Motivo:** la distancia, la altitud y las parcelas compartidas ya están declaradas en el maestro y no demuestran un error.
- **Aviso anterior:** «Cada fila describe las parcelas que el maestro asigna al territorio, no un límite confirmado de la cooperativa. En los territorios en revisión hay señales de que esas parcelas no corresponden a su finca: no use sus filas como dato de la cooperativa.»
- **Cooperativas que tenían esa clasificación:** SV-02, SV-04, SV-05, SV-06, SV-07, SV-08, SV-10, SV-17, SV-18, SV-20, SV-21, SV-23, SV-25.
- **Registro completo:** `consumo/alcance_territorial.json`, campo `rectificacion`.
