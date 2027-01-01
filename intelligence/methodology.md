# MRV — archivo histórico
Muestra los resultados publicados para cada territorio del maestro de DeltaX-MRV. Una serie solo aparece si se calculó con la geometría vigente (huella SHA-256).

- Serie mensual: `data/history/<territorio>.json`, producida por el flujo «Monthly spectral history of the master territories» con Sentinel-2 L2A. Un mes está completo cuando todas las escenas del catálogo se procesaron. Las medias de los meses incompletos no se muestran y ningún valor se imputa.
- Mapa H3: celdas del último mes completo. Cada celda conserva sus parcelas; no son observaciones independientes por hexágono.
- Biomasa: `data/esa-biomass/territories.json`, de [ESA CCI Biomass v7.0](https://doi.org/10.5285/6429d1aafe1e43b9b414e4a5a7f8b903), 2015–2024, ~100 m. Es una estimación publicada, no una medición del sitio. Son existencias almacenadas: no indican captura anual ni futura. La desviación se suma como totalmente correlacionada.
- Las parcelas de las cooperativas son el ámbito de trabajo aprobado del proyecto y no acreditan propiedad.
- [Estándares y fuentes de biomasa](../docs/estandares-fuentes-biomasa.md): referencias, no certificación.
