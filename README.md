# DeltaX-MRV

Motor de monitoreo ambiental en desarrollo. No certifica créditos de carbono.

## Código
- `engine/mrv.js`: geometría WGS84, área esférica aproximada, adaptadores de catálogos Copernicus STAC y NASA CMR (GEDI L2A/L2B), NDVI sobre bandas numéricas, conversión de biomasa a stock de carbono.
- `engine/sentinel_ndvi.py`: consulta Earth Search, lectura de COG Sentinel-2, corrección radiométrica según metadatos STAC, alineación de bandas, máscara SCL y polígono, estadísticas NDVI por escena.
- `engine/gedi_l4a.py`: lectura de HDF5 GEDI L4A, filtro de calidad y degradación, selección espacial de huellas, biomasa y error de predicción por huella. No extrapola a todo el predio.
- `tests/`: pruebas con datos sintéticos identificados como tales.
- `.github/workflows/mrv.yml`: pruebas y consulta de píxeles reales mediante una zona exploratoria, no un polígono catastral.

## Ejecución
```sh
pip install -r requirements.txt
node tests/mrv.test.cjs
python -m unittest discover -s tests -p 'test_*.py' -v
python engine/sentinel_ndvi.py --aoi predio.geojson --start 2026-04-01 --end 2026-04-30 --out ndvi-report.json
python engine/gedi_l4a.py --aoi predio.geojson --h5 archivo_gedi_l4a.h5 --out gedi-report.json
```

El AOI debe ser GeoJSON WGS84. No publicar polígonos privados ni credenciales en este repositorio público. El procesamiento GEDI requiere previamente obtener el archivo HDF5 autorizado por NASA Earthdata.

## Requisitos metodológicos
- [Requisitos técnicos de Verra VM0047 para el Stocking Index](docs/requisitos-verra-vm0047.md)

## Fuentes oficiales y técnicas
- https://documentation.dataspace.copernicus.eu/APIs/STAC.html
- https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html
- https://github.com/Element84/earth-search/blob/main/docs/collections/sentinel-2-l2a.md
- https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html

## Límites
La página GitHub Pages es una interfaz estática; todavía no ejecuta los módulos Python. La consulta Sentinel-2 sigue los enlaces `next` del catálogo STAC, elimina identificadores duplicados y exporta el número de páginas consultadas. Si falla una página, cambia el total informado o se alcanza el límite de seguridad, no se presenta una consulta incompleta como exitosa. La ausencia de un enlace siguiente no prueba disponibilidad de píxeles útiles; validar la respuesta del catálogo real. Esta mejora afecta metadatos, no descarga imágenes completas. El NDVI es un indicador de vegetación y no determina carbono por sí solo. Las huellas GEDI no demuestran representatividad espacial. Falta validar las consultas reales, integrar procesamiento con la interfaz, implementar metodología de cuantificación de cambio de carbono y requisitos específicos de Verra/Gold Standard.

### Consultar un territorio propio

La pantalla inicial puede tomar un `Polygon` o una entidad GeoJSON WGS84 con un polígono simple. La importación reutiliza el validador geográfico de MRV, muestra el área de búsqueda y carga los límites del rectángulo para la consulta Sentinel-2. También puedes introducir las coordenadas directamente o retomar el piloto de San Carlos Dos.
