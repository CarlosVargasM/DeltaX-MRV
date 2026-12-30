# DeltaX Panamá Dashboard · demostración 2027

Abrir `DeltaX_Panama_Dashboard.html` en Chrome, Edge o Firefox actualizado. HTML autónomo: fuentes tipográficas, GIF original del kit de identidad y snapshot numérico incrustados; no requiere conexión, librerías, claves ni servidor. El modo presentación es una secuencia automatizada de 191 s con navegación, pausa y salida. ES/EN.

## Alcance
- Primera versión de exhibición no comercial; no es plataforma transaccional ni servicio productivo.
- Tres niveles de navegación: global, cooperativa/territorio y pasaporte institucional público de demostración. Sin información personal, autenticación, scoring, aprobación de crédito o transacciones.
- 28 territorios del maestro (25 cooperativas SV, 3 sitios PA). 1.293 socios reportados en 21/25; 2.989,81 ha reportadas SV. **No son hectáreas cultivadas verificadas.**
- 1.344 registros mensuales de 2023–2026 (1.292 calculados, 52 sin dato, diciembre parcial). NDVI y stock exploratorio; no créditos, remociones ni garantías. Las 28 series coinciden con el hash de la geometría del maestro consultado.
- 32 pruebas de inferencia nacionales 2027 (4 países × 4 cultivos × 2 modelos); cálculo de referencia por superficie hipotética ingresada. No es pronóstico de una cooperativa ni intervalo de confianza. Valor y margen usan precio y costos variables **introducidos por el visitante**, sin inventar ventas. No se presenta una cosecha agrícola para los parques.
- 230 campos de 47 estaciones de cuatro países, y 13 tasas de lluvia de NOAA para cada parque (observadas/estimadas, no pronóstico). Sin lluvia local SV ni previsión semanal publicada para estos territorios en esta instantánea.
- 18 repositorios representados por fichas con vínculos y evidencia. 7 presentan evidencia numérica/documental, 3 cálculos o prototipos y 8 tienen integración específica pendiente. No equivalen a 18 motores ejecutándose en vivo. Translator, CO2 (sensor) y Expert independientes.
- Geometría numérica simplificada para visualización. Las referencias de parcelas candidatas FTW no son propiedad, límite legal ni identificación de cultivo. No se reproducen imágenes satelitales, no se crean geometrías ficticias ni se duplican bases.
- El corte del archivo integrado es 30-12-2026, con las fechas de origen intactas. No se descargan nuevas adquisiciones ni se modifican datos, motores, maestros, workflows o ramas de producción.

## Fuentes canónicas consultadas
- MRV: `engine/DeltaX-Master-Cooperatives.json`, `engine/DeltaX-Master-Geometries.json`.
- EarthEngine: `site/territorial-stock/{id}.json` de los 28 territorios; rama `shared-satellite-archive`, `data/meteorology/precipitation.json`.
- AI: `validation/automatic_production_forecast_20261226.json`.
- Meteorology: `data/meteorology.json`.
- CoffeeProbability: `data/coffee.json`, `data/coffee-tree-analysis.json` (registro vacío; no inventar conteos).
- ImpactModels: `impact-models/native-execution-20261220.json`.
- Los 18 README están referenciados en los detalles del dashboard. Fuentes, Blob SHA y límites en "Fuentes y alcance"; exportación JSON de pasaporte con procedencia.

## Pruebas de interfaz
Pruebas en navegador sobre la versión final: cifras de inicio; selección de San Carlos Dos; zoom de parcela candidata y reinicio; escenarios de 500 ha (Chronos 134,67 t / TimesFM 133,00 t); cálculo con precio y costo supuestos; vista pasaporte, 18 fichas, consulta local Chat; selección de Cerro Ancón, comparación de tres sitios de Panamá, tasa estimada NOAA; alternancia ES/EN; apertura, siguiente escena, pausa y salida de la presentación. Revisión visual de contraste en escritorio. El HTML usa sólo recursos incrustados; prueba local Playwright automatizada no pudo arrancar Chromium por binario ausente, la validación se realizó con el navegador de previsualización. Se conserva interfaz responsive; no se afirma una prueba en dispositivo físico.

## Próximas fases
Validar superficie cultivada por cultivo, última cosecha y rendimiento histórico; agregar precio productor, ventas y costos autorizados; conectar pronósticos locales aprobados; incorporar inventarios de plantas/árboles y resultados territoriales de los motores pendientes. Validar el pasaporte real con permisos persistentes, almacenamiento seguro y auditoría antes de manejar información privada.
