# Integración geoespacial DeltaX — ejecución aislada, 27-12-2026

## Alcance y controles
Bases auditadas antes de editar: MRV `44c33a375427385ad2b4e5c91b867d37a57d4a48`, EarthEngine `02ef64d432fefc418aec1e788b04ae986503146a`. Se comprobaron archivos existentes, versiones, política de fuentes, crosswalk SQL y maestro de MRV. El maestro actual contiene 28 territorios (25 SV, 3 PA) con polígonos válidos y huellas verificadas. SHA-256 del archivo de geometrías: `4ababda66fdf24a30bcc7120ebb757b8d44ec41f825361de0143165f1947de1d`. Perú y República Dominicana no tienen territorios aprobados en este maestro; no se inventaron. La selección es dinámica, sin países ni cantidades fijos en el adaptador. Período temporal desde 2020-01-01 hasta ayer inclusive (Chile); las referencias estáticas no se limitan por fecha.

**Bloqueo productivo:** los dos archivos/particiones centrales completos y autorizados no estaban montados ni accesibles en esta sesión. La búsqueda de respaldos y los informes de ejecución no sustituyen las bases. No se realizó adquisición productiva, escritura SQL, deduplicación real entre archivos ni cambio de flujos diarios, cuotas, permisos o credenciales. Cero observaciones incorporadas. `geospatial_sql_preflight.py` abre únicamente bases existentes en modo read-only/query_only y rechaza ausencia, particiones solapadas o esquema/integridad incorrectos. No puede probar por sí solo que las particiones proporcionadas formen el archivo completo. La propuesta `geospatial-source-register.proposed.sql` no se ejecutó y está fuera del directorio de migraciones.

## Prioridades (orden solicitado)
| Etapa | Estado de la implementación aislada | Límite y siguiente control |
|---|---|---|
| 1 Earth Search Sentinel-2 | Reutilizado el descubrimiento/escala del MRV; puente EE, catálogo y lectura real | Conciliar ID SAFE, baseline, banda, grilla, máscaras, AOI y celdas antes de persistir. |
| 2 MPC Landsat C2 L2 | STAC paginado, firma anónima efímera, COG real en memoria | SR y ST por separado; QA independiente; confirmar MTL original, equivalencia por versión, calidad y unidades. |
| 3 Copernicus GLO-30 | STAC estático, transformación de URL pública conocida, COG real | DSM en m, datum vertical EGM2008; no DTM ni sustitución automática de GEE, conservar atribución y versión/tesela. |
| 4 GEDI L2A/L2B | CMR explícito 003, MRV JS default en rama 003, 002 sigue seleccionable; lector HDF5 y pruebas sintéticas | Autorización Earthdata preexistente para HDF reales; no reemplazar versión 002 ni afirmar equivalencia. |
| 5 ICESat-2 ATL03/ATL08 | CMR 007, catálogo y lectores HDF5 con campos nativos y pruebas sintéticas | Fotones ATL03 no son altura vegetación; ATL08 segmentos y QA; validar con originales autorizados y no duplicar descargas. |
| 6 ASF GRD y OPERA RTC | Selectores distintos y resultados de catálogo reales; OPERA CMR concepto C2777436413-ASF; GRD no se convierte a dB | Calibración/noise LUT SAFE GRD pendiente, gamma0 lineal RTC y máscara layover/shadow independientes; extracción numérica real no realizada. |
| 7 NISAR GCOV | CMR concepto C3622241360-ASF v1; lector HDF5 y pruebas sintéticas, preserva bandas de frecuencia y covarianzas complejas | Colección provisional: no declararla científicamente homologada. Verificar HDF real, QA, grid, polarización y derivados antes de uso. |
| 8 Copernicus Data Space | Registro STAC S2/S1 y metadatos reales de ambos; ya existía ruta en MRV | Acceso original con autorización vigente, comprobar condiciones/licencia de cada colección. |
| 9 USGS M2M | Registro STAC SR/ST con resultados reales de ambos, separado de M2M | M2M requiere token existente; ni token ni descarga M2M comprobados. |
| 10 JAXA AW3D30 | Evaluación de versión 4.1 (teselas de versiones mixtas) vs anteriores; GEE JAXA/ALOS/AW3D30/V4_1 | No sustitución GLO-30 ni enmascarados por defecto. Verificar licencia, versión de tesela, acceso y cobertura por maestro. |
| 11 OpenTopography | Evaluación; portal para DEM/LiDAR, no sensor adicional | Verificar cobertura real, licencia individual y condiciones de API gratuita según finalidad; no registrar clave ni pagar. |
| 12 INPE | Evaluación regional CBERS/Amazonia-1, explícitamente no automática | Perú/Panamá: validar escena y nivel de producto/registro; cobertura local no demostrada por catálogo nacional gráfico. |
| 13 GEBCO / NOAA ETOPO | Evaluación referencias costeras: GEBCO 2026, ETOPO 2022, 15 arcsec | Usos costeros, no sustituir mosaicos agrícolas de 30 m, no navegación, no descarga global. Evaluar TID de GEBCO y surface/bedrock/geoid de ETOPO. |
| Excluido TOPODATA | Brasil; no incorporado | Fuera del alcance territorial actual. |

Registro de fuente, procedencia, unidades y condiciones: `engine/geospatial_sources.json`. Los endpoints de catálogo no equivalen a autorización de acceso a activos ni a observaciones numéricas. Los proveedores de acceso alternativo no cuentan automáticamente como un sensor nuevo.

## Evidencia en vivo y pruebas
- `geospatial-evidence/catalogue_probe.json`: consultas a dos territorios seleccionados del maestro, una muestra por país vigente; ventanas distintas por periodicidad, bbox de búsqueda; no constituye censo de todos los territorios/días. Primer intento OPERA erró selector de dataset. La corrección está en `opera-correction.json`: ambos territorios dieron resultados reales ASF y CMR; la consulta USGS/CDSE secundaria se conserva aparte en `secondary-probes.json` (6/6 positivos). Las 22 consultas principales fueron positivas tras corregir OPERA (20/22 inicialmente). 
- `geospatial-evidence/live_pixels_result.json`: extracción aislada por HTTP Range de datos nativos en PA-BIOMUSEO-01 (sin almacenar imágenes, ni escritura SQL). Se leyeron 2076 valores válidos según la máscara de origen, de cinco activos y tres fuentes, no 2076 observaciones nuevas ni 2076 celdas espaciales únicas. Sentinel red: 1232 (DN 1186–15922, reflectancia 0.0186–1.4922; incluye valores sin control científico completo), SCL 344 (códigos 4–9); Landsat red 170 (reflectancia 0.008835–0.31216), QA_PIXEL 170 (código 21824); GLO-30 160 (0–24.8121356964 m). Conserva digest de la secuencia y de la grilla; no almacena una nueva copia de observaciones productivas. Sample completada tras solucionar TLS de GDAL con lector HTTPS que verifica certificado y exige HTTP 206; no deshabilita TLS. Se añadió después control de nodata STAC y retención del DN finito; cubierto por regresión sintética, no se repitió la misma extracción.
- `geospatial-evidence/mrv-tests.log`: 14 tests Python OK; 19 aserciones JS preexistentes y 5 del test de versión, OK. HDF5 GEDI/ATL/NISAR: fixtures sintéticos, no originales del proveedor. 
- `geospatial-evidence/asf-sdk-check.log`: prueba de SDK oficial en PA-BIOMUSEO-01 con geometría maestra: 8 candidatos GRD-HD y 8 candidatos OPERA RTC entre 2026-11-01 y 2026-12-26; solo metadatos. Error HTTP 431 por polígono largo corregido con búsqueda por envolvente y filtro de intersección exacta. 
- El puente EE valida SHA-256 de todos los módulos compartidos y ejecuta la misma lógica de MRV; la prueba viva del puente solo consultó metadatos, sin descargar segunda vez el ráster de Sentinel. No se fusionaron repositorios, motores ni SQL.

## Uso aislado
Instalar dependencias de `requirements-geospatial.txt` en entorno virtual ya autorizado. No modifica dependencias de flujos existentes:
```sh
python engine/geospatial_adapters.py --master-root /ruta/MRV --territory all --source s2_earthsearch --catalog-only
python engine/geospatial_sql_preflight.py --mrv-db /ruta/central/mrv.sqlite --earthengine-db /ruta/central/ee.sqlite
python -m unittest discover -s tests -p test_geospatial_adapters.py -v
node tests/mrv.test.cjs
node tests/test_gedi_version.cjs
```
El SQL preflight admite varios argumentos repetidos por motor. Ejecutar solo sobre la totalidad de archivos autorizados, no sobre muestras. La numeración por etapas no activa el motor productivo.

## Para activar posteriormente
1. Confirmar ambas rutas centrales completas, integridad, inventario real y maestro vigente. Efectuar reconciliación exacta y por versión (producto, tramo nativo, variable, grilla, fecha, AOI), no asumir alias ni dar por duplicado el dato por fecha sola.
2. Confirmar autorización y descarga de una muestra de originales de GEDI/ATL/ASF/NISAR sin copiar observaciones existentes; comprobar campos/QA, escalas y unidades contra documentación oficial. GRD: implementar y validar calibración y ruido; OPERA: gamma0 lineal con QA.
3. Aprobar inserción del registro de fuentes SQL y desarrollo/validación de los escritores propios de cada motor con transacciones, idempotencia y consumo por repositorios especializados. El preflight de esta rama es inventario, no escritor ni reconciliador por celdas.
4. Revisar diferencias de rama con main antes de cualquier integración activa. Ningún cambio de las tareas Descarga MRV o Descarga Earth Engine.
