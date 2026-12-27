# Copernicus: ruta alternativa de validación para MRV

**Estado:** implementado en código de validación y pruebas unitarias; pendiente de autenticar y comparar resultados reales. No cambia el motor Element84, los maestros, las bases canónicas, ni el flujo mensual. No es todavía una capacidad de gemelo certificada.

| Ruta | Función | Estado |
|---|---|---|
| Element84 | escenas Collection 1 L2A, COG, píxeles nativos y H3 | motor MRV existente, intacto |
| Sentinel Hub Statistical | 34 índices numéricos diarios (6 predeterminados; ampliación explícita), sin guardar imágenes | adaptador prioritario de validación |
| Sentinel Hub Process | 34 índices configurables, raster temporal en memoria, resumen numérico | respaldo ante error temporal SH, no ante 429/401/403 |
| openEO | NDVI con filtro SCL por parcela | prueba explícita, sin conteos nativos; no conmutación automática |
| Copernicus OData | catálogo independiente de productos Sentinel-2 L2A | inventario, no medición |
| Copernicus S3 | identifica objetos del producto SAFE por S3Path de OData | comprobación explícita; lectura radiométrica nativa queda pendiente |

Los métodos SH conservan los seis índices del registro MRV por defecto. El catálogo ampliado permite 34 fórmulas versionadas, con reflectancia no recortada, máscaras SCL por dominio y políticas de denominador explícitas. No confundir una máscara de vegetación SCL 4/5 con las de agua o nieve. Su grilla UTM, mosaico, versión de producto y filtros adicionales **no** equivalen automáticamente a la selección por escena y píxel del motor nativo. No se presentan sampleCount como cobertura nativa, y los intervalos sin datos no se convierten a cero. openEO conserva valores numéricos separados, sin declarar equivalencia radiométrica.

## Validación, presupuesto y persistencia

Acción manual [Copernicus numerical candidate validation](../.github/workflows/copernicus-validation.yml). Por defecto no llama a ningún proveedor. Seleccionar ID de maestro, período (final exclusivo), indicador opcional (uno de los 34, o all de forma explícita) y presupuesto de solicitudes explícito. Marcar live únicamente para una prueba acotada con cuenta gratuita existente, no contratar servicios. Los meses nativos completos con la misma huella de geometría se saltan salvo comparación autorizada; las observaciones candidatas medidas se conservan sin volver a pedirlas. Una geometría nueva genera una identidad nueva. El workflow intenta recuperar la última base candidata disponible como artefacto y no modifica el archivo histórico; los artefactos tienen retención limitada y no sustituyen almacenamiento SQL persistente de producción.

Ejemplo de validación local, primero sin red:

```bash
python engine/copernicus_candidates.py --territory ID_MAESTRO --start 2026-12-01 --end 2026-12-02 --indicator NDVI --max-requests 5
```

Agregar `--live` para ejecutar; `--compare` solo para comparar un mes nativo ya completo. `--provider statistical|process|odata|auto`. El presupuesto limita intentos HTTP, no supone que un intento equivale a una PU. Se registran los estados HTTP y las PU solo si el servicio las devuelve; el saldo mensual de la cuenta queda desconocido y debe consultarse en el [panel real](https://shapps.dataspace.copernicus.eu/dashboard/). Ambas API SH comparten cuota; una respuesta 429 detiene las solicitudes, no intenta consumir la misma cuota por otro endpoint.

Credenciales únicamente como GitHub Actions secrets o variables de entorno, nunca en código/artefactos:
- `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`: OAuth de Sentinel Hub.
- `CDSE_OPENEO_CLIENT_ID`, `CDSE_OPENEO_CLIENT_SECRET`: cliente openEO autorizado por el backend (experimental).
- `CDSE_S3_ACCESS_KEY`, `CDSE_S3_SECRET_KEY`: claves S3 de Copernicus.

S3 (tras consulta OData, requiere boto3): `python engine/copernicus_secondary.py s3 --inventory validation/copernicus_report.json --product-id ID --max-pages 5 --report validation/s3_report.json --live`. Solo lista objetos, no descarga imágenes. openEO (requiere SDK openeo) se valida con una parcela explícita, `openeo --territory ID --parcel ID_PARCELA --start FECHA --end FECHA --report validation/openeo_report.json --live`. No habilitar automáticamente hasta verificar cuota y semántica.

## Catálogo espectral compartido

[Catálogo de fórmulas](../engine/spectral_catalog.json): 34 índices, 6 originales y 28 adicionales. Incluye vegetación, pigmentos/clorofila, senescencia, humedad, incendios, suelo, agua superficial, nieve y áreas construidas. Usa resolución limitante de 10/20 m y máscaras por dominio. 
- El valor por defecto sigue siendo el conjunto de seis índices históricos; no se amplían las descargas automáticas ni se alteran las bases canónicas.
- `--indicator all` habilita la ampliación expresamente, con presupuesto. Esto puede necesitar más solicitudes: cada fórmula no derivada tiene su propia máscara y resultado.
- NDII es alias de NDMI; NDTI usa la misma fórmula y máscara que NBR2. GCI/CIRE admiten alias explícitos. NDBI es el inverso de NDMI y reutiliza su resultado, intercambiando min/max y signo de la media.
- Los índices adicionales de SH siguen siendo candidatos. `spectral_catalog.evaluate()` es una evaluación escalar sin red para cualquier motor que aporte reflectancias físicas alineadas, SCL y máscara de validez.
- El catálogo de Copernicus/Sentinel Hub es más amplio (https://custom-scripts.sentinel-hub.com/sentinel-2/indexdb/). Esta selección revisada es extensible, no una afirmación de cubrir todos los scripts. Variables biofísicas como LAI, FAPAR, FVC y clorofila de modelos se gestionarán como productos/modelos separados, no como ratios equivalentes.

## Reconciliación MRV / EarthEngine

La base candidata `copernicus_candidates.sqlite` es independiente. No se inserta ninguna fila en SQL nativo. Usar el [crosswalk existente](earthengine-mrv-sql-crosswalk.md): fuente/producto/versión, variable, período, geometría, CRS, escala/offset, máscara y soportes espaciales deben coincidir antes de copiar; un agregado nunca sustituye una observación individual. Las bases reales montadas no han sido inspeccionadas en esta validación. Próxima prueba: una parcela y los mismos días en Element84/SH/openEO, comparar cobertura, recuentos, precisión y resultados; implementar lectura S3 nativa conservando la radiometría SAFE, después validar discrepancias y solo entonces decidir promoción y automatización.

## Referencias

- [Statistical API](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Statistical.html)
- [Process API](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Process.html)
- [Sentinel-2 L2A radiometría](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html)
- [Rate limits](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Overview/RateLimiting.html)
- [openEO NDVI](https://documentation.dataspace.copernicus.eu/notebook-samples/openeo/NDVI_Timeseries.html)
- [S3](https://documentation.dataspace.copernicus.eu/APIs/S3.html)
