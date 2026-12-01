# Accesos a fuentes de datos — pendientes
Fecha: 2026-12-01. Complementario a prioridades previas; no altera requisitos ni valida biomasa.

| Prioridad de acceso | Fuente | Estado | Acción |
|---|---|---|---|
| 1 | NASA Earthdata | Autenticación y descarga verificadas | Ampliar cobertura histórica y validar mediciones. Renovar token antes del 30-01-2027. |
| 2 | MARN cartografía específica de cafetales | Pendiente | Solicitar permiso al administrador de la capa. |
| 3 | MARN Inventario Nacional de Bosques | Pendiente | Obtener observaciones de campo georreferenciadas y condiciones de uso. |

Earth Engine: conexión y acceso al catálogo de café comprobados en ejecución 46652660965; lectura de píxeles pendiente. Exclusivamente investigación no comercial autorizada. No incluir claves ni tokens en archivos de respaldo.
Registro SQL: engine/sql/015_source_access_register.sql.

## Pruebas de NASA — 2026-12-01
Primera ejecución 46656285571: autenticación por token exitosa, lector GEDI V3 incompatible con campo de calidad antiguo; ATL08 sin candidatos en la ventana 01–15 abril 2025. Segunda ejecución 46656672755: dos HDF5 GEDI V3 (262833871 y 267157155 bytes) procesados sin huellas calificadas dentro de las parcelas; dos HDF5 ATL08 V7 (41943040 y 58720256 bytes) procesados, dos segmentos preliminares dentro de una parcela. Búsqueda GEDI 01–15 abril 2025, ATL08 01 enero 2024–30 noviembre 2026; límite de dos granules por producto, no exhaustiva. Parámetros y eventos SQL 015–017. Fuente de calidad V3: https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html. Las descargas originales HDF5 son temporales; respaldar JSON de mediciones, metadatos, código y pruebas, nunca token. No hay modelo validado.

## Decisión de fuentes — 2026-12-01
ETH Zürich excluido expresamente por el usuario. La propuesta SQL 020 se conserva por trazabilidad, pero la migración 021 retira los parámetros ETH del registro activo y registra la exclusión. No se ha descargado ni procesado su mapa de altura. Continuar con NASA, Copernicus y autoridades nacionales, sujetos a verificación y permisos; MARN solicitado, pendiente de respuesta.
