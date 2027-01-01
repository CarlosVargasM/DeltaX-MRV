# Datos del tablero para los motores de DeltaX

`catalogo.json` es el catálogo único de los ocho repositorios: ruta fija y SHA-256 de cada archivo, variables, unidades, resolución, origen, condiciones de uso y motores que lo leen. `leer.py` descarga cada archivo, comprueba la huella y lo entrega en el formato del motor. Solo usa la biblioteca estándar de Python. Los datos no se copian a los motores.

```bash
python leer.py lista
```

```bash
python leer.py indice SV-07 NDVI
```

```bash
python leer.py serie SV-07 PRECTOTCORR
```

```bash
python leer.py rio SV-05 2026-06-01 2026-08-29
```

**Quién lo lee:** incluye programas preparados para leer cada archivo. De las 22 tablas de `datos/cientificos`, las aplicaciones solo leen hoy `indicadores_circulos.csv`, y el proceso mensual lee `circulos_por_imagen.csv.gz`. Las otras 20 tienen lectura comprobada, pero ninguna aplicación las pide por sí sola.

| Repositorio | Archivo | Variables | Cada cuánto | Tipo de dato | Condiciones | Quién lo lee |
|---|---|---|---|---|---|---|
| DeltaX-MRV | `consumo/indices_mensuales.csv` | NDVI, EVI, SAVI, NDRE, NDMI y NBR | mes, 2020-01 a 2026-12 | observación de satélite | Libre, con cita | DeltaX-AI integrations/series_sources.py y models/forecasting/run.py |
| DeltaX-MRV | `datos/cientificos/indicadores_circulos.csv` | Territorio completo de las 25 cooperativas: seis índices y % de vegetación, suelo sin vegetación y agua | mes, 2024-12 a 2026-12 | observación de satélite | Libre, con cita | DeltaX-MRV: territorio-completo.mjs; DeltaX-Satellite: territorio-completo.mjs; DeltaX-Territory3D: territorio-completo.mjs; DeltaX-NatureIntelligence: territorio-completo.mjs; DeltaX-NaturalResources: territorio-completo.mjs; DeltaX-ClimateIntelligence: territorio-completo.mjs; El tablero, lámina «Toda la Superficie y sus Parcelas»; `leer.py`, función ambitos |
| DeltaX-MRV | `datos/absorcion_diaria` | Absorción bruta de CO₂ | día, 2020 a 2026 | estimación de un modelo; no es un crédito certificado | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/celdas_historicas` | NDVI, EVI, SAVI, NDRE, NDMI y NBR | mes, 2020-01 a 2026-12 | observación de satélite | Libre, con cita | El tablero, con modelos/desde_github.py; Consulta directa |
| DeltaX-MRV | `datos/co2_cambios` | Absorción bruta de CO₂ antes y después del control del EVI | año | cálculo | Libre, con cita | Consulta y auditoría |
| DeltaX-MRV | `datos/co2_corregido` | Absorción bruta mensual, su ajuste con Copernicus GDMP y su proyección a 2027 | mes, 2020-01 a 2027-12 | estimación y proyección de un modelo; no es un crédito certificado | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/dosel` | Altura del dosel | una sola fecha, según la imagen | estimación de un modelo | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/` | Comprobaciones y notas | — | documentación | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/evi_` | EVI fuera de rango, causa y efecto | imagen y mes | revisión técnica | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/evi_cambios` | EVI mensual y absorción de CO₂, antes y después del control | mes y año | cálculo | Libre, con cita | Consulta y auditoría |
| DeltaX-MRV | `datos/gaez` | Aptitud y rendimiento posible de siete cultivos | período histórico y futuro | estimación de un modelo | Sin uso comercial; con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/imagenes_por_fecha` | Imágenes, nubes y píxeles válidos | cada imagen | inventario | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/pixeles_10m/` | NDVI, EVI, SAVI, NDRE, NDMI y NBR | imagen más clara de cada trimestre | observación de satélite | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/por_imagen/` | NDVI, EVI, SAVI, NDRE, NDMI y NBR y píxeles válidos | cada imagen | observación de satélite | Libre, con cita | Consulta directa por celda e imagen |
| DeltaX-MRV | `datos/relieve` | Altura y pendiente | fijo | observación de satélite | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `datos/suelo_parcelas` | Acidez, carbono, textura y otras propiedades del suelo | fijo | estimación de un modelo | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-EarthEngine | `datos/copas_pnm` | Especie, superficie y contorno de 208 copas | 2025 | identificación de un botánico, desde la grúa o con fotos cercanas | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-EarthEngine | `datos/hojas_pnm` | Posición de 582 copas en la foto | mayo de 2023 | observación aérea | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-EarthEngine | `datos/pnm_` | Foto aérea del Parque Natural Metropolitano | mayo de 2023 | observación aérea | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-EarthEngine | `datos/viento` | Velocidad y dirección del viento | ocho rumbos | simulación, no medición | Libre, con cita | DeltaX-AI integrations/series_sources.py; candidate_id une con el maestro; El tablero, con modelos/desde_github.py |
| DeltaX-Meteorology | `datos/clima_diario` | Lluvia, temperatura, humedad, viento, radiación y suelo: nueve variables | día, 2020-01-01 a 2026-12 | reanálisis y satélite | Libre, con cita | DeltaX-Meteorology timesfm_forecast.py, con leer.py serie; El tablero, con modelos/desde_github.py |
| DeltaX-Meteorology | `datos/clima_futuro` | Temperatura y lluvia proyectadas | períodos de 20 años hasta 2060 | proyección de un modelo | Sin uso comercial; con cita | El tablero, con modelos/desde_github.py |
| DeltaX-Meteorology | `datos/estacion_pnm` | Viento, lluvia, temperatura y humedad medidos | día, desde 2020; lluvia por mes desde 1995 | medición en el lugar | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-Meteorology | `datos/lluvia_gpm` | Lluvia | día, 2020-01-01 a 2026-12 | satélite | Libre, con cita | DeltaX-NaturalResources streamflow_qc.py, con leer.py rio; El tablero, con modelos/desde_github.py |
| DeltaX-NaturalResources | `datos/caudal` | Caudal diario | día, 2020-01-01 a 2026-12 | simulación, no aforo | Libre, con cita | DeltaX-NaturalResources streamflow_qc.py y trihydra_adapter.py, con leer.py rio; El tablero, con modelos/desde_github.py |
| DeltaX-NaturalResources | `datos/rio_tramos` | Tramo de río de cada territorio | fijo | inventario | Libre, con cita | leer.py rio; El tablero, con modelos/desde_github.py |
| DeltaX-SocialImpact | `consumo/conectividad_` | Celdas móviles, velocidad y demora | trimestre | registro y mediciones de usuarios | Sin uso comercial; con cita y la misma licencia | DeltaX-SocialImpact connectivity/engine.py: formato deltax.connectivity.v1 |
| DeltaX-SocialImpact | `datos/antenas` | Celdas móviles registradas | consulta de 2026-12 | registro colaborativo | Libre, con cita y la misma licencia | El tablero, con modelos/desde_github.py |
| DeltaX-SocialImpact | `datos/internet_ookla` | Velocidad y demora de internet | trimestre | mediciones de usuarios | Sin uso comercial; con cita y la misma licencia | El tablero, con modelos/desde_github.py |
| DeltaX-FinancialIntelligence | `consumo/precio_pesca` | Valor, peso y valor por kilo en aduana | año, 2020 a 2025 | estadística oficial | Hasta 100.000 registros; no como servicio de datos | DeltaX-FinancialIntelligence docs/terminal/csv.mjs |
| DeltaX-FinancialIntelligence | `datos/arancel` | Arancel del café en Estados Unidos | consulta de 2026-12-31 | documento oficial | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-FinancialIntelligence | `datos/flete` | Flete y seguro medios a Estados Unidos | año | cálculo sobre estadística oficial | Con cita; no como servicio de datos | El tablero, con modelos/desde_github.py |
| DeltaX-FinancialIntelligence | `datos/precio_pesca` | Valor por kilo en aduana | año, 2020 a 2025 | estadística oficial | Hasta 100.000 registros; no como servicio de datos | El tablero, con modelos/desde_github.py |
| DeltaX-FinancialIntelligence | `datos/precios_mercado` | Precio de alimentos por mercado | mes | registro oficial | Libre, con cita; sin usar su emblema | El tablero, con modelos/desde_github.py |
| DeltaX-AI | `datos/vigor_` | NDVI proyectado y su error | mes, seis meses | proyección de un modelo | Libre, con cita | El tablero, con modelos/desde_github.py |
| DeltaX-AI | `datos/vigor_moirai` | NDVI proyectado y su error | mes, seis meses | proyección de un modelo | Sin uso comercial; con cita | El tablero, con modelos/desde_github.py |
| DeltaX-NatureIntelligence | `consumo/especies` | Especies, registros y último año | 1900 a 2026 | registros públicos, no un censo | Según el conjunto; 23 sin uso comercial | DeltaX-NatureIntelligence modules/biodiversity/csv.mjs |
| DeltaX-NatureIntelligence | `datos/especies_gbif` | Especies, registros y último año | 1900 a 2026 | registros públicos, no un censo | Según el conjunto; 23 sin uso comercial | El tablero, con modelos/desde_github.py |
| DeltaX-NaturalResources | `datos/caudal_crecidas` | Caudal de crecida | períodos de retorno | simulación | Licencia por aclarar: sin uso comercial ni copia en main | El tablero, con modelos/desde_github.py |
| DeltaX-MRV | `data/history/` | NDVI, EVI, SAVI, NDRE, NDMI y NBR, por territorio, parcela y celda | mes, desde 2020-01; lo actualiza su propio motor | observación de satélite | Libre, con cita | DeltaX-MRV shared/history.mjs: loadHistory y monthSeries; DeltaX-CoffeeProbability central_archive.py: mismo formato que data/history |

## Quién puede usarlos fuera del tablero

| Repositorio | Aplicación | Módulo | Datos | Estado |
|---|---|---|---|---|
| DeltaX-MRV | Visor territorial | `shared/history.mjs` | data/history | Ya los lee de main |
| DeltaX-CoffeeProbability | Modelo de probabilidad de café | `central_archive.py` | data/history | Ya los lee de main |
| DeltaX-AI | Modelos predictivos: Chronos, TimesFM y estacional | `integrations/territorial_forecast.py` y `models/forecasting/run.py` | índices mensuales, clima y viento | Probado con leer.py |
| DeltaX-Meteorology | Pronóstico de clima | `timesfm_forecast.py` | clima diario | Probado con leer.py |
| DeltaX-NaturalResources | Control de caudal y datos para TriHydra | `streamflow_qc.py` y `trihydra_adapter.py` | caudal y lluvia | Probado con leer.py |
| DeltaX-SocialImpact | Motor de conectividad | `connectivity/engine.py` | conectividad | Probado con leer.py |
| DeltaX-FinancialIntelligence | Terminal económica | `docs/terminal/csv.mjs` | precio en aduana | Probado con leer.py |
| DeltaX-NatureIntelligence | Biodiversidad | `modules/biodiversity/csv.mjs` | especies | Probado con leer.py |
| DeltaX-ClimateIntelligence | Evaluación de riesgo | `docs/hazard-screening.mjs` | caudal, lluvia y clima | Tiene el módulo; falta enlazarlo |
| DeltaX-PeopleOps | Gemelo digital | `docs/peopleops/spatial-environment.mjs` | índices por celda e imagen | Tiene el módulo; falta enlazarlo |
| DeltaX-Territory3D | Gemelo digital del terreno y viento | `cfd-archive.mjs` y `terminal.mjs` | viento simulado | Tiene el módulo; falta enlazarlo |
| DeltaX-TreeIntelligence | Contexto de especies | `species/context.py` | especies | Tiene el módulo; falta enlazarlo |
| DeltaX-ImpactModels | Calculadora de influencia | `territorial_influence.py` | conectividad, caudal y especies | Tiene el módulo; falta enlazarlo |
| DeltaX-Chat | Asistente | `knowledge-engine.mjs` | resúmenes por territorio | Tiene el módulo; falta enlazarlo |
| DeltaX-Satellite | Terminal satelital | `terminal.mjs` | imágenes por fecha | Tiene el módulo; falta enlazarlo |
| DeltaX-EarthEngine | Archivo satelital independiente | — | Ninguno: su base no se mezcla con la de DeltaX-MRV | No se conecta, por diseño |
| DeltaX-CO2, DeltaX-GenomeIntelligence, DeltaX-InvisibleUniverse, DeltaX-Translator y DeltaX-Expert | Sensor de aire, genomas, sonido espacial, traducción y consultas | — | Ninguno de estos datos corresponde a su función | No aplica |
