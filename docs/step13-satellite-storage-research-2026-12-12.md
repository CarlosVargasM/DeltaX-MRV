# DeltaX — Paso 13: investigación y diseño de almacenamiento histórico
Fecha de autorización: 12 de diciembre de 2026 (Chile). Diseño técnico aprobado por Carlos Vargas. La aprobación no autoriza contratar infraestructura, modificar maestros JSON ni alterar modelos de cálculo.

## Alcance congelado
El Salvador, 25 geometrías existentes, 2015-06-01 inclusive a 2025-06-01 exclusive. Único maestro espacial: engine/DeltaX-Master-Geometries.json; no leer el maestro de cooperativas para adquirir observaciones. Perú, República Dominicana y Panamá fuera de esta ejecución. No cambiar coordenadas, regenerar FTW, usar OpenStreetMap, extrapolar, homologar sensores, consolidar por parcela/mes/año ni generar datos artificiales. Cada adquisición, píxel, huella, segmento o unidad original conserva su identidad y resolución. Geometrías FTW de 2025 son candidatas, no límites de propiedad históricos acreditados.

## Inventario de investigación (parcial, no catálogo definitivo)
| Plataforma | Productos/capas contabilizados en la investigación previa |
|---|---|
| Sentinel-2A | 24 |
| Sentinel-2B | 24 |
| Sentinel-2C | 24 |
| Sentinel-1A | 5 |
| Sentinel-1B | 5 |
| Sentinel-1C | 5 |
| Landsat 7 | 19 + 8 índices oficiales |
| Landsat 8 | 19 + 8 índices oficiales |
| Landsat 9 | 19 + 8 índices oficiales |
| Terra MODIS | 24 |
| Aqua MODIS | 24 |
| Suomi NPP VIIRS | 23 |
| NOAA-20 VIIRS | 30 |
| NOAA-21 VIIRS | 23 |
| ICESat-2 ATLAS | ATL08: dos vectores de 18 percentiles; inventario completo no verificado |
| Sentinel-5P TROPOMI | 70 |
| SMAP | 14 |
| GPM | IMERG 9, producto multisatélite |
| GRACE-FO 1 | 2, producto conjunto con GRACE-FO 2 |
| GRACE-FO 2 | mismo producto conjunto, no duplicar |
| OCO-2 | inventario completo no verificado |
| ISS | GEDI L1B 97, L2A V003 417, L2B V003 209, L4A V003 67; ECOSTRESS L2G 8 y L2 17; OCO-3 sin recuento completo |

Son 21 satélites y una estación con tres instrumentos. Se descarta la cifra anterior de 30. Los recuentos previos mezclan capas de catálogos, definiciones oficiales, índices y variables por haz; no son columnas SQL ni un censo completo de archivos. La suma aritmética de las entradas numéricas de esta tabla es 1.202 (no 1.178), contando GRACE-FO una sola vez e incluyendo 24 índices Landsat; no representa variables únicas ni disponibilidad efectiva. Cada cuenta previa salvo comprobaciones citadas requiere validación directa del producto y versión. No se incorporan plataformas adicionales sin autorización.

### Productos identificados
MOD13Q1 12, MOD11A1 12, MYD13Q1 12, MYD11A1 12, MCD12Q1 13 (producto conjunto, no incluido en subtotal de plataformas); VNP13A1 16, VNP21A1D 7, VJ113A1 16, VJ121A1D 7, VJ121A1N 7, VJ213A1 16, VJ221A1D 7; SPL3SMP_E.006 14; IMERG V07 9; GRACE/GRACE-FO MASCON RL06.3Mv04 2. Sentinel-5P: NO2 12, SO2 10, O3 7, CH4 8, HCHO 8, CO 8, aerosoles 6, nubes 11 (70). Los recuentos de catálogos no sustituyen los diccionarios originales. Copernicus DEM y FIRMS son productos, no satélites adicionales; no ampliar alcance sin autorización.

## Fuentes técnicas
- Copernicus Sentinel-2: https://sentiwiki.copernicus.eu/web/s2-products (B02 MSI 10 m; conservar DN, BOA_ADD_OFFSET y QUANTIFICATION_VALUE efectivos).
- USGS Landsat: https://www.usgs.gov/landsat-missions/landsat-collection-2-level-2-science-products (SR uint16; escala 0.0000275, offset -0.2; QA y fill originales). B2/ SR_B2 OLI 30 m es independiente de B02.
- GEDI: https://gedi.umd.edu/data/products/ ; https://data.nasa.gov/dataset/gedi-l2a-elevation-and-height-metrics-data-global-footprint-level-v003 (417 variables por haz, ocho haces); https://ornldaac.github.io/gedi_tutorials/docs/datasets/ ; https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html
- HDF5: https://portal.hdfgroup.org/documentation/hdf5/latest/_f_m_t1.html (tipos compuestos, bitfields, referencias, secuencias de longitud variable).
- NetCDF: https://docs.unidata.ucar.edu/netcdf-c/current/file_format_specifications.html
- Catálogos para comprobar producto original: https://search.earthdata.nasa.gov/ ; https://dataspace.copernicus.eu/ ; https://earthexplorer.usgs.gov/ ; https://developers.google.com/earth-engine/datasets/catalog (solo referencia documental, no autorización de fuente de descarga).
- SQLite: https://www.sqlite.org/whentouse.html ; https://www.sqlite.org/datatype3.html ; PostgreSQL: https://www.postgresql.org/docs/current/ddl-partitioning.html ; PostGIS: https://postgis.net/docs/ ; límites GitHub: https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github

## Diagnóstico y escala
SQL vigente: territories 6 columnas, sources 7, cuatro tablas operativas 15 columnas cada una. historical_registry.py solo admite número finito o nulo. No guarda de forma íntegra UINT64, vectores, matrices, formas de onda, tipos complejos y atributos. Maestro de geometrías: 25 registros, suma de áreas 2991.396733 ha (no unión única), 2337 ocurrencias de parcelas, 16 pares con parcelas compartidas. Cuatro bandas de 10 m: ~1.196.559 valores/adquisición como aproximación por superficie, no recuento real. 500 adquisiciones hipotéticas ~598 millones. La propuesta previa reportó pruebas sintéticas; no se conserva aquí evidencia reproducible de esas ejecuciones previas: repetir pruebas antes de aceptar rendimiento.

## Diseño aprobado
Conservar intactas territories, sources, meteorological_observations, institutional_observations, deltax_results. Ampliar satellite_observations de 15 a 31 columnas y crear once tablas (17 principales, excluyendo auxiliares preexistentes). No consolidar las cuatro tablas. Catálogo de variables por producto, versión, ruta/código nativo y sensor/plataforma; para productos conjuntos conservar participantes documentados. B02 y B2 separados. Los bloques son almacenamiento sin pérdida, no agregación estadística.

### Campos de las 11 tablas
- platforms (10): id, official_name, mission, platform_type, operator, launch_date, operational_start, operational_end, official_url, metadata_json.
- sensors (9): id, platform_id, official_code, official_name, technology, operational_start, operational_end, official_url, metadata_json.
- product_versions (13): id, source_id, official_code, version, processing_level, format, description, coverage_start, coverage_end, temporal_resolution, documentation_url, catalog_url, license, metadata_json. **Corrección aritmética: 14 campos.**
- product_sensors (3): product_version_id, sensor_id, sensor_role.
- product_variables (21): id, product_version_id, native_code, native_path, official_name, description, variable_role, native_dtype, dimensions_json, unit, wavelength_min, wavelength_max, wavelength_center, nominal_resolution, scale_factor, add_offset, fill_value_json, valid_range_json, flag_definitions_json, attributes_json, documentation_url.
- acquisitions (12): id, product_version_id, provider_product_id, observed_start, observed_end, published_at, retrieved_at, orbit_number, processing_baseline, footprint_geojson, original_uri, metadata_json.
- acquisition_sensors (3): acquisition_id, sensor_id, role.
- acquisition_assets (11): id, acquisition_id, original_filename, original_uri, format, asset_role, byte_count, source_checksum, metadata_uri, attributes_json, manifest_json.
- spatial_supports (12): id, acquisition_id, support_type, native_grid_id, crs, transform_json, dimensions_json, resolution_x, resolution_y, geometry_geojson, coordinate_reference_json, native_index_json.
- satellite_observation_territories (5): observation_id, territory_id, geometry_hash, selection_json, intersection_method.
- ingestion_runs (9): id, started_at, finished_at, software_version, configuration_hash, status, expected_manifest_uri, actual_manifest_uri, metrics_json, error_log_uri. **Corrección aritmética: 10 campos.**

### Tabla satelital
Conservar 15 columnas originales; agregar variable_id, acquisition_id, asset_id, support_id, storage_kind, native_dtype, shape_json, source_selection_json, data_uri, data_path, payload_blob, payload_sha256, element_count, byte_count, encoding_json, ingestion_run_id. Permitir territorio múltiple por tabla puente; mantener compatibilidad de lectura de registros previos. Validar pertenencia de variable y adquisición al mismo producto, asset/support a la adquisición; usar identidad natural y hashes para detectar duplicaciones/conflictos; preservar datos existentes. Los factores/offset efectivos de cada adquisición se conservan en encoding_json, no se asume constante el catálogo. Un REAL es solo una proyección de consulta, nunca sustituto del valor digital exacto. Conservar metadatos, dimensiones, tipo, endian, fill, máscaras QA, coordenadas, índices fuente y relaciones entre variables; no almacenar rutinariamente imágenes completas fuera de las geometrías. No afirmar equivalencia exacta hasta probar round-trip contra archivos originales, incluidos atributos jerárquicos, referencias HDF5, vectores ragged y matrices.

## Implementación y puertas de control
1. Respaldo consistente SQLite mediante API backup, hash y comparación de filas; migración transaccional aislada, no activar en producción sin validación.
2. Crear 11 tablas y ampliar la satelital sin modificar las otras cinco, maestros o modelos.
3. Sembrar 22 plataformas; catálogo por producto/versión a partir de documentación oficial y muestras.
4. Lectores de archivos nativos con desactivación de conversiones automáticas cuando corresponda. Comparación de todos los campos, dimensiones, tipos, atributos, máscaras y valores; conservar referencias y muestras individuales.
5. Probar duplicación, relaciones, UINT64, valores especiales, matrices, ondas, recuperación exacta y datos faltantes; estimar almacenamiento y tiempos con muestras reales.
6. Adaptar historical_registry y consumidores tras verificar compatibilidad; no duplicar registros históricos.
7. Ejecutar paso 13 solo cuando el esquema y los lectores acrediten integridad. SQLite para pruebas; PostgreSQL/PostGIS y almacenamiento científico externo son candidatos, no infraestructura contratada ni migración autorizada.
8. Almacenamiento SQL/BLOB o HDF5, NetCDF-4, Zarr, GeoTIFF sin pérdida, Parquet cuando conserve todos los tipos. GitHub para código y manifiestos, no archivo científico masivo. Probar reconstrucción antes de descartar temporales. No reducir precisión ni consolidar observaciones.

## Estado al guardar
Propuesta aprobada. Inventario de productos parcial, cobertura de 25 geometrías no confirmada con descargas reales. No hay carga histórica ni certificación de integridad para todas las plataformas. Mantener las cinco tablas protegidas y los maestros intactos. Cualquier modificación adicional al diseño requiere revisión y autorización.
