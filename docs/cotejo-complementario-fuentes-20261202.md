# Cotejo complementario de fuentes — 02-12-2026

No modifica ecuaciones operativas. No se exige confirmación por otro organismo. Se comprueba la fuente primaria y la versión identificada. Las versiones históricas se conservan como tales.

- NASA HLS v2 tabla 2 p.6: https://lpdaac.usgs.gov/documents/2088/HLS_VI_User_Guide_V2.pdf
- Copernicus Sentinel-2 L2A: https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html
- FAO EX-ACT v7: https://www.fao.org/fileadmin/templates/ex_act/pdf/Technical_guidelines/EX-ACT_technicaldescription_EN_v7.pdf
- ESA ATBD v3 y v7: el portal oficial confirma las versiones; los documentos completos no pudieron recuperarse en este intento.
- FAO EX-ACT 2026: el portal oficial confirma publicación 17-07-2026; el DOI y repositorio no permitieron obtener el texto completo.

| Código | Cotejo |
|---|---|
| NDVI | USGS confirma (NIR-R)/(NIR+R); B08/B04 en Sentinel-2 nativo. HLS S30 usa B8A, no B08. Fórmula y bandas cotejadas. |
| EVI | USGS confirma ganancia 2.5, C1=6, C2=7.5, L=1 y reflectancias NIR, R, B; DeltaX adapta bandas Sentinel-2 nativas. HLS S30 usa B8A. |
| SAVI | NASA HLS v2 tabla 2 p.6 confirma forma general; L30 usa L=0.5, S30 usa L=0.428 y B8A. DeltaX usa B08 y L=0.5; no atribuir parámetros DeltaX a HLS S30. |
| NDMI | USGS confirma relación NIR/SWIR1; HLS tabla 2 p.6 usa B8A/B11, DeltaX B08/B11. |
| NDRE | Sentinel Hub código público built_up_classifier_mask define NDVI_RE1=(B08-B05)/(B08+B05); denominación NDRE en DeltaX. No es conversión a masa. |
| NBR | USGS confirma relación NIR/SWIR2; HLS tabla 2 p.6 usa B8A/B12, DeltaX B08/B12. |
| USGS-MSAVI | USGS confirma expresión y significado de bandas. |
| USGS-NBR2 | USGS confirma expresión SWIR1/SWIR2 y finalidad. |
| FAO-01 | Derivación del volumen inventariado por densidad básica; FAO sección 3.1.1. |
| FAO-02 | FAO sección 3.1.1, ecuación 3.1.1 cotejada; inventario completo de árboles desde 10 cm DAP, volumen por hectárea y densidad seca/volumen verde. |
| FAO-03 | Definición de BEF confirmada por FAO ecuación 3.1.1; relación de masas secas. |
| WAPOR-PAR | Documentación oficial pyWaPOR par(ra_24): radiación diaria media W/m2, multiplicador 0.48. |
| AQUACROP-TR | FAO Calculation scheme, paso 2: condiciones sin estrés hídrico, KcTr multiplicado por ETo. |
| AQUACROP-Y | FAO Calculation scheme, paso 4: Y=B*HI ajustado por estrés. |
| EXACT-V7-04 | FAO v7 p.33, ecuación 4, cambio acumulado 20 años; cotejo textual, captura no disponible. |
| EXACT-V7-05 | FAO v7 p.34, ecuación 5, C:N=15 en conversiones indicadas; cotejo textual, captura no disponible. |
| EXACT-V7-06 | FAO v7 p.51, ecuación 6 cotejada visualmente; kg N2O-N/año; EF1=0.01 histórico. |
| EXACT-V7-08 | FAO v7 p.55, ecuación 8 cotejada en texto oficial; kg CH4/ha/año. |
| EXACT-V7-09 | FAO v7 pp.55–56, ecuación 9 y tabla RM-1 cotejadas en texto oficial; captura no disponible. |
| EXACT-V7-10 | FAO v7 p.57, ecuación 10 y tabla RM-2 cotejadas en texto oficial; captura no disponible. |
| EXACT-V7-RICE-FIRE | FAO v7 p.58, expresión no numerada y ejemplo numérico cotejados en texto oficial; captura no disponible. |

Factores históricos de arroz: EXACT-V7-BEFORE-NF-LT180=1 (No inundado previo <180 días); EXACT-V7-BEFORE-NF-GT180=0.68 (No inundado previo >180 días); EXACT-V7-BEFORE-FLOOD-GT30=1.9 (Inundación previa >30 días); EXACT-V7-DURING-CONT=1 (Inundación continua); EXACT-V7-DURING-INTER=0.56 (Inundación intermitente); EXACT-V7-DURING-RAIN-DEEP=0.27 (Secano inundado y aguas profundas); EXACT-V7-CFOA-BURN=0 (Paja quemada); EXACT-V7-CFOA-EXPORT=0 (Paja exportada); EXACT-V7-CFOA-SHORT=1 (Paja incorporada <30 días); EXACT-V7-CFOA-LONG=0.29 (Paja incorporada >30 días); EXACT-V7-CFOA-COMPOST=0.05 (Compost); EXACT-V7-CFOA-MANURE=0.14 (Estiércol); EXACT-V7-CFOA-GREEN=0.5 (Abono verde)
