# Copernicus: ruta alternativa de validación para MRV

**Estado:** lectura S3 y comparación real con Element84 verificadas para 34 índices en una parcela y un producto. No se ha certificado equivalencia integral entre motores; la ruta estadística y openEO requieren comprobación independiente. No cambia el motor Element84, los maestros, las bases canónicas, ni el flujo mensual. No es todavía una capacidad de gemelo certificada.

| Ruta | Función | Estado |
|---|---|---|
| Element84 | escenas Collection 1 L2A, COG, píxeles nativos y H3 | motor MRV existente, intacto |
| Sentinel Hub Statistical | 34 índices numéricos diarios (6 predeterminados; ampliación explícita), sin guardar imágenes | adaptador prioritario de validación |
| Sentinel Hub Process | 34 índices configurables, raster temporal en memoria, resumen numérico | respaldo ante error temporal SH, no ante 429/401/403 |
| openEO | NDVI con filtro SCL por parcela | prueba explícita, sin conteos nativos; no conmutación automática |
| Copernicus OData | catálogo independiente de productos Sentinel-2 L2A | inventario, no medición |
| Copernicus S3 | lee bandas originales SAFE por rangos S3, extrae reflectancia y calcula índices/H3 | adaptador nativo autenticado; comparación real 34/34 en una parcela |

Los métodos SH conservan los seis índices del registro MRV por defecto. El catálogo ampliado permite 34 fórmulas versionadas, con reflectancia no recortada, máscaras SCL por dominio y políticas de denominador explícitas. No confundir una máscara de vegetación SCL 4/5 con las de agua o nieve. Su grilla UTM, mosaico, versión de producto y filtros adicionales **no** equivalen automáticamente a la selección por escena y píxel del motor nativo. No se presentan sampleCount como cobertura nativa, y los intervalos sin datos no se convierten a cero. openEO conserva valores numéricos separados, sin declarar equivalencia radiométrica.

## Validación, presupuesto y persistencia

Acción manual [Copernicus numerical candidate validation](../.github/workflows/copernicus-validation.yml). Por defecto no llama a ningún proveedor. Seleccionar ID de maestro, período (final exclusivo), indicador opcional (uno de los 34, o all de forma explícita) y presupuesto de solicitudes explícito. Marcar live únicamente para una prueba acotada con cuenta gratuita existente, no contratar servicios. Los meses nativos completos con la misma huella de geometría se saltan salvo comparación autorizada; las observaciones candidatas medidas se conservan sin volver a pedirlas. Una geometría nueva genera una identidad nueva. El workflow intenta recuperar la última base candidata disponible como artefacto y no modifica el archivo histórico; los artefactos tienen retención limitada y no sustituyen almacenamiento SQL persistente de producción.

Ejemplo de validación local, primero sin red:

```bash
python engine/copernicus_candidates.py --territory ID_MAESTRO --start 2026-12-01 --end 2026-12-02 --indicator NDVI --max-requests 5
```

Agregar `--live` para ejecutar; `--compare` solo para comparar un mes nativo ya completo. `--provider statistical|process|odata|auto`. El presupuesto limita intentos HTTP, no supone que un intento equivale a una PU. Se registran los estados HTTP y las PU solo si el servicio las devuelve; el saldo mensual de la cuenta queda desconocido y debe consultarse en el [panel real](https://shapps.dataspace.copernicus.eu/dashboard/). Ambas API SH comparten cuota; una respuesta 429 detiene las solicitudes, no intenta consumir la misma cuota por otro endpoint.

[Comprobación de acceso sin procesamiento](../.github/workflows/copernicus-auth-check.yml): verifica el catálogo público y, cuando estén configuradas las parejas de secretos, OAuth de Sentinel Hub/openEO y listado S3 de un objeto. No procesa imágenes, no obtiene rásteres ni declara saldo de cuenta. Solo informa estados; no muestra credenciales.

Credenciales únicamente como GitHub Actions secrets o variables de entorno, nunca en código/artefactos:
- `COPERNICUS_CLIENT_ID`, `COPERNICUS_CLIENT_SECRET`: pareja ya usada por el motor MRV en `pixel_measurements.py`; es prioritaria, sin crear secretos duplicados. `CDSE_CLIENT_ID` y `CDSE_CLIENT_SECRET` son alternativa si existe la pareja completa.
- `CDSE_OPENEO_CLIENT_ID`, `CDSE_OPENEO_CLIENT_SECRET`: pareja dedicada opcional para openEO; si no existe, se reutiliza la pareja completa de Sentinel Hub para autenticación. El saldo de la cuenta de servicio es independiente; no se supone que los créditos personales estén vinculados.
- `CDSE_S3_ACCESS_KEY`, `CDSE_S3_SECRET_KEY`: claves S3 de Copernicus.

S3 (tras consulta OData, requiere boto3): `python engine/copernicus_secondary.py s3 --inventory validation/copernicus_report.json --product-id ID --max-pages 5 --report validation/s3_report.json --live`. Solo lista objetos, no descarga imágenes. openEO (requiere SDK openeo) se valida con una parcela explícita, `openeo --territory ID --parcel ID_PARCELA --start FECHA --end FECHA --report validation/openeo_report.json --live`. No habilitar automáticamente hasta verificar cuota y semántica.

## Catálogo espectral compartido

[Catálogo de fórmulas](../engine/spectral_catalog.json): 34 índices, 6 originales y 28 adicionales. Incluye vegetación, pigmentos/clorofila, senescencia, humedad, incendios, suelo, agua superficial, nieve y áreas construidas. Usa resolución limitante de 10/20 m y máscaras por dominio. 
- El valor por defecto sigue siendo el conjunto de seis índices históricos; no se amplían las descargas automáticas ni se alteran las bases canónicas.
- `--indicator all` habilita la ampliación expresamente, con presupuesto. El planificador agrupa fórmulas de igual resolución y mismos intervalos pendientes; cada salida conserva una máscara independiente. Para una parcela y un período continuo sin observaciones previas, 33 solicitudes estadísticas separadas se convierten en 2 (10 y 20 m), con NDBI derivado. El ahorro de PU no es necesariamente igual al ahorro de solicitudes; se verifica con la cuenta real.
- NDII es alias de NDMI; NDTI usa la misma fórmula y máscara que NBR2. GCI/CIRE admiten alias explícitos. NDBI es el inverso de NDMI y reutiliza su resultado, intercambiando min/max y signo de la media.
- Los índices adicionales de SH siguen siendo candidatos. `spectral_catalog.evaluate()` es una evaluación escalar sin red para cualquier motor que aporte reflectancias físicas alineadas, SCL y máscara de validez.
- El catálogo de Copernicus/Sentinel Hub es más amplio (https://custom-scripts.sentinel-hub.com/sentinel-2/indexdb/). Esta selección revisada es extensible, no una afirmación de cubrir todos los scripts. Variables biofísicas como LAI, FAPAR, FVC y clorofila de modelos se gestionarán como productos/modelos separados, no como ratios equivalentes.

## Lectura nativa S3 y comparación exacta

[Acción manual independiente](../.github/workflows/copernicus-s3-native.yml). Un producto Sentinel-2 identificado por UUID de OData y una parcela del maestro. Se comprueba el nombre SAFE contra su metadata, baseline, cuantificación, offsets por banda, NoData y georreferencia. Se leen los JP2 mediante solicitudes S3 Range con ETag y presupuesto explícito de solicitudes y bytes. Solo se conserva el resumen numérico por parcela/H3 y huella SHA-256 de los píxeles y máscaras; no se guarda ninguna imagen. Resoluciones limitantes 10 y 20 m, remuestreo nearest declarado. El operador fija también un presupuesto explícito de píxeles por ventana.

La opción compare_element84 exige un producto **exactamente idéntico** por metadata, no aproxima por día/tile. Compara huellas de malla, máscara y valores para los seis índices nativos y, en modo ampliado, los otros 28 con lectura COG independiente y evaluación escalar del catálogo. La [prueba real ampliada](https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/52176098429) obtuvo 34/34 coincidencias exactas no vacías (SV-01, 26-12-2026; 23 píxeles válidos a 10 m y 3 a 20 m), con 68 solicitudes S3 y 17.355.385 bytes. El contraste usa SCL y fórmulas; no certifica equivalencia de filtros de nubosidad adicionales, otros dominios de superficie, agregación mensual ni cobertura histórica. Si la URI exacta no aparece, se declara no comprobada. Los errores no provocan escritura canónica. No activado en producción; las credenciales S3 y este ensayo real están verificados.

## Reconciliación MRV / EarthEngine

La base candidata `copernicus_candidates.sqlite` es independiente. No se inserta ninguna fila en SQL nativo. Usar el [crosswalk existente](earthengine-mrv-sql-crosswalk.md): fuente/producto/versión, variable, período, geometría, CRS, escala/offset, máscara y soportes espaciales deben coincidir antes de copiar; un agregado nunca sustituye una observación individual. Las bases reales montadas no han sido inspeccionadas en esta validación. Próxima prueba: una parcela y los mismos días en Element84/SH/openEO, comparar cobertura, recuentos, precisión y resultados; validar lectura S3 nativa y discrepancias y solo entonces decidir promoción y automatización.

## Referencias

- [Statistical API](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Statistical.html)
- [Process API](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Process.html)
- [Sentinel-2 L2A radiometría](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html)
- [Rate limits](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Overview/RateLimiting.html)
- [openEO NDVI](https://documentation.dataspace.copernicus.eu/notebook-samples/openeo/NDVI_Timeseries.html)
- [S3](https://documentation.dataspace.copernicus.eu/APIs/S3.html)
