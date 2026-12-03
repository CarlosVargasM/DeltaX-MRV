# Registro de fórmulas DeltaX — 02-12-2026

Catálogo documental. No adopta algoritmos institucionales como método operativo ni sustituye la fórmula original. Las referencias sin ecuación extraída permanecen identificadas como tales.

| Código | Grupo | Fórmula | Finalidad | Fuente | Alcance |
|---|---|---|---|---|---|
| NDVI | indicador | (B08-B04)/(B08+B04) | Vigor y densidad relativa de vegetación | https://www.usgs.gov/landsat-missions/landsat-normalized-difference-vegetation-index | 10 m; bandas https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html |
| EVI | indicador | 2.5*(B08-B04)/(B08+6*B04-7.5*B02+1) | Vegetación densa y corrección atmosférica | https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index | 10 m |
| SAVI | indicador | 1.5*(B08-B04)/(B08+B04+0.5) | Reducir efecto del suelo | https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index | 10 m |
| NDRE | indicador | (B08-B05)/(B08+B05) | Clorofila y vegetación | https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/indexdb/ | 20 m |
| NDMI | indicador | (B08-B11)/(B08+B11) | Humedad de vegetación | https://www.usgs.gov/landsat-missions/normalized-difference-moisture-index | 20 m |
| NBR | indicador | (B08-B12)/(B08+B12) | Incendios y perturbaciones | https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio | 20 m |
| DELTA-NDVI | variacion | NDVI_t-NDVI_0 | Cambio temporal del mismo píxel: NDVI | https://science.data.nasa.gov/disasters/data-gallery/planet-ndvi-change | Regla de comparación DeltaX, no conversión a masa |
| DELTA-EVI | variacion | EVI_t-EVI_0 | Cambio temporal del mismo píxel: EVI | https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py | Regla de comparación DeltaX, no conversión a masa |
| DELTA-SAVI | variacion | SAVI_t-SAVI_0 | Cambio temporal del mismo píxel: SAVI | https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py | Regla de comparación DeltaX, no conversión a masa |
| DELTA-NDRE | variacion | NDRE_t-NDRE_0 | Cambio temporal del mismo píxel: NDRE | https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py | Regla de comparación DeltaX, no conversión a masa |
| DELTA-NDMI | variacion | NDMI_t-NDMI_0 | Cambio temporal del mismo píxel: NDMI | https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py | Regla de comparación DeltaX, no conversión a masa |
| DELTA-NBR | variacion | NBR_t-NBR_0 | Cambio temporal del mismo píxel: NBR | https://github.com/CarlosVargasM/DeltaX-MRV/blob/mrv-superficies-territoriales/engine/pixel_carbon.py | Regla de comparación DeltaX, no conversión a masa |
| AREA | general | ancho_m*largo_m/10000 | Superficie de píxel en ha | https://www.bipm.org/en/publications/si-brochure | ha |
| BIOMASA | general | AGBD*area_ha | Masa seca aérea de píxel | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | t; conversión dimensional |
| TOTAL | general | SUM(B_i) | Biomasa total | Derivación matemática | t; sin doble conteo |
| DELTA-B | general | B_t-B_0 | Cambio de masa | https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf | t; diferencia de stocks |
| CARBONO | general | B*0.47 | Carbono almacenado | https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf | Tabla 4.3; factor DeltaX, no universal |
| CO2 | general | C*44/12 | CO2 equivalente | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf | Sección 3.10; tCO2 |
| CO2-DIRECTO | general | B*0.47*44/12 | Conversión directa | Derivación de CARBONO y CO2 | tCO2; 1.723333... |
| DELTA-CO2 | general | (B_t-B_0)*0.47*44/12 | Cambio de stock expresado en CO2 | Derivación de DELTA-B y CO2-DIRECTO | tCO2; no créditos certificados |
| AGBD-ORIGINAL | pendiente | Pendiente | Relación original DeltaX entre indicadores y densidad de biomasa | Pendiente | No recuperada; no autoriza sustitución |
| GEDI-01 | GEDI | x=RH+predictor_offset | Preparar altura relativa | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | L4A V3 FAQ |
| GEDI-02 | GEDI | x'=sqrt(x) | Transformación de predictor | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | Si x_transform=sqrt |
| GEDI-03 | GEDI | x'=ln(x) | Transformación de predictor | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | Si x_transform=log |
| GEDI-04 | GEDI | yhat=p0+SUM(p_j*z_j) | Predicción en escala de ajuste; z_j incluye interacciones | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | par, rh_index, predictor_id |
| GEDI-05 | GEDI | AGBD=yhat^2*k | Transformación inversa Snowdon | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | k=bias_correction_value |
| GEDI-06 | GEDI | AGBD=exp(yhat+k) | Transformación inversa Baskerville | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | k=bias_correction_value |
| GEDI-07 | GEDI | PI=yhat +/- t(1-alpha/2,dof)*SE | Intervalo de predicción | https://daac.ornl.gov/GEDI/guides/GEDI_L4A_AGB_Density_V3.html | agbd_t_se; escala transformada |
| IPCC-25 | IPCC | (C_t2-C_t1)/(t2-t1) | Cambio anual de stock | https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf | Ecuación 2.5 |
| IPCC-27 | IPCC | delta_CG-delta_CL | Ganancias menos pérdidas | https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf | Ecuación 2.7 |
| IPCC-28B | IPCC | SUM(A*V*BCEF*(1+R)*CF) | Carbono aéreo y subterráneo | https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_14_An2_SumEqua.pdf | Ecuación 2.8b |
| FAO-01 | FAO | VOB*WD | Biomasa de volumen inventariado | https://www.fao.org/4/W4095E/w4095e06.htm | t/ha |
| FAO-02 | FAO | VOB*WD*BEF | Densidad de biomasa forestal | https://www.fao.org/4/W4095E/w4095e06.htm | Sección 3.1.1 |
| FAO-03 | FAO | AGBD/BV | Factor de expansión | https://www.fao.org/4/W4095E/w4095e06.htm | Adimensional |
| USGS-MSAVI | USGS | (2*NIR+1-sqrt((2*NIR+1)^2-8*(NIR-R)))/2 | Reducir efecto de suelo | https://www.usgs.gov/landsat-missions/landsat-modified-soil-adjusted-vegetation-index | Referencia |
| USGS-NBR2 | USGS | (SWIR1-SWIR2)/(SWIR1+SWIR2) | Humedad y recuperación de incendios | https://www.usgs.gov/landsat-missions/landsat-normalized-burn-ratio-2 | Referencia |
| CLMS-GDMP | Copernicus | R*ec*fAPAR*eLUEc*eT*eCO2*eRES | Productividad bruta materia seca | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file | Eq. 5; eRES opcional; kgDM/ha/día |
| CLMS-DMP | Copernicus | GDMP*CUE | Productividad neta materia seca | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file | Eq. 6; CUE=0.5 |
| CLMS-NPP | Copernicus | DMP*0.5*0.1 | Productividad primaria neta de carbono | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file | Eq. 8; gC/m2/día |
| CLMS-GPP | Copernicus | GDMP*0.5*0.1 | Productividad primaria bruta de carbono | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file | Eq. 8; gC/m2/día |
| GS-01 | Gold Standard | B*CF*44/12 | CO2 de biomasa seca | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf | 3.9-3.10; CF árbol 0.475, no árbol 0.4 |
| GS-02 | Gold Standard | V_stem*BEF*WD*CF*44/12 | CO2 de biomasa arbórea aérea | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf | 3.9.4 |
| GS-03 | Gold Standard | AGB_CO2*R | CO2 de biomasa subterránea | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf | 3.9.4 |
| ESA-CCI | referencia_documental | Pendiente | Recuperación radar de biomasa y mapas 100 m | https://climate.esa.int/en/projects/biomass/ | ATBD v7; ecuaciones específicas aún no extraídas; no sustituir |
| VERRA-VM0047 | referencia_documental | Pendiente | Correlación de índice de existencias con biomasa aérea y comparación de desempeño | https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/ | Sección 3.4; no ecuación universal de conversión |

## Constantes

| Código | Valor | Organismo | Finalidad | Fuente |
|---|---:|---|---|---|
| EVI-G | 2.5 | USGS | Ganancia EVI | https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index |
| EVI-C1 | 6 | USGS | Corrección roja | https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index |
| EVI-C2 | 7.5 | USGS | Corrección azul | https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index |
| EVI-L | 1 | USGS | Ajuste fondo | https://www.usgs.gov/landsat-missions/landsat-enhanced-vegetation-index |
| SAVI-L | 0.5 | USGS | Ajuste suelo | https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index |
| DELTAX-CF | 0.47 | DeltaX | Fracción carbono seleccionada | https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/4_Volume4/V4_04_Ch4_Forest_Land.pdf |
| CO2-M | 44 | Gold Standard | Numerador molecular | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf |
| C-M | 12 | Gold Standard | Denominador atómico | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf |
| HA-M2 | 10000 | SI | m2 por ha | https://www.bipm.org/en/publications/si-brochure |
| CLMS-EC | 0.48 | Copernicus | Fracción PAR | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file |
| CLMS-CUE | 0.5 | Copernicus | Eficiencia uso carbono | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file |
| CLMS-CF | 0.5 | Copernicus | Conversión materia seca a C propia del producto | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file |
| CLMS-ERES | 1 | Copernicus | Fracción retenida por efectos omitidos | https://land.copernicus.eu/en/technical-library/algorithm-theoretical-basis-document-net-primary-production-300m-version-2/@@download/file |
| GS-CF-TREE | 0.475 | Gold Standard | Fracción carbono árbol | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf |
| GS-CF-NONTREE | 0.4 | Gold Standard | Fracción carbono no árbol | https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf |


## Búsqueda focalizada de coeficientes SQL056 — 2026-12-03
Solo sitios institucionales ya registrados. No se modifica SQL ni se activa calibración. Los valores siguientes son publicados por estudios, no coeficientes universales institucionalmente aprobados.
- FAO, Conducting national feed assessments, capítulo 11, p.110 figura 11.9a: https://www.fao.org/4/i3043e/i3043e05.pdf#page=27. Y=208+7735*NDVI kg/ha, equivalente a 0.208+7.735*NDVI t/ha. n=25, R²=0.61, p<0.01, NOAA-AVHRR, pastizal/estepa/sabana Etosha, Namibia, 1995–1996, NDVI observado -0.023 a 0.215. Compatible en forma con SQL056, no transferible automáticamente al piloto de café Sentinel-2. Tabla 11.3 y figura 11.9 recuperadas en texto; captura PDF no disponible. No usar valores negativos de indicadores en DeltaX.
- USGS, Utilizing Landsat and Sentinel-2 to Remotely Monitor and Evaluate Cover Crops, 2020, p.127 tabla 2 y ec.2, https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/co/nli_pecora/pecora_21/manuscript_proceedings/Utilizing_Landsat_and_Sentinel-2_To_Remotely_Monitor_and_Evaluate.pdf#page=3. ln(B)=3.2022+5.3740*NDVI (invierno, R²=.562); ln(B)=4.7794+3.7453*NDVI (primavera, R²=.403). Transformación B=exp(ln(B)+MSE/2); no equivale a SQL056. Tabla y ecuación verificadas visualmente. Cultivos de cobertura Maryland.
- NASA MODIS, estudio Xizang: https://modis.gsfc.nasa.gov/sci_team/pubs/abstract.php?id=19743. AGB=-10.80+139.13*MSAVI en g/m²; soporte 250 m; MSAVI no es SAVI ni uno de los seis predictores SQL056. No usar.
- FAO AGRIS, estudio de café agroforestal Perú: https://agris.fao.org/search/en/records/6a0c15912210501f0000abd7. Ridge con múltiples sensores, R²=.601, RMSE 15.505 Mg/ha; registro bibliográfico sin coeficientes numéricos, no extraídos. FAO AGRIS es índice, no aprobación institucional del modelo.
- ESA https://eo-4-africa-symposium-2024.esa.int/iframe-agenda/index.html?v=20241021: estudio FATIMA, regresión para calidad forrajera; no aporta coeficientes de AGBD universal.
- NASA https://modis.gsfc.nasa.gov/sci_team/pubs/abstract_new.php?id=31619: biomasa NDVI/LAI en India, resumen sin coeficientes publicados.
Resultado parcial: no se identificó un conjunto universal transferible al piloto; no se ejecutó estimación ni se asignaron beta0/beta_NDVI. Búsqueda restringida a sitios institucionales existentes, no exhaustiva.


### Continuación de búsqueda en dominios institucionales registrados — 2026-12-03
- NASA NTRS documento 20010022792, pp. impresas 28 y 30, figuras 3.5 y 3.7: https://ntrs.nasa.gov/api/citations/20010022792/downloads/20010022792.pdf#page=42 y #page=44. Arroz, Texas, NDVI acumulado (intervalos de 10 días), biomasa aérea en g/m². Global del estudio: B=427.637*N-371.547, r=.920. Beaumont: B=507.690*N-525.890, r=.976. El Campo: B=359.033*N-377.072, r=.983. Conversión de unidades a t/ha (multiplicar por .01): (-3.71547,4.27637); (-5.25890,5.07690); (-3.77072,3.59033), orden intercepto,pendiente. No son coeficientes para NDVI instantáneo SQL056. Extracción textual de figuras; captura no disponible.
- NASA Applied Sciences, Evaluating Ecosystem Services with Remote Sensing, agosto 2022, respuesta 4: https://appliedsciences.nasa.gov/sites/default/files/2022-08/EcoServices_Q%26A_Part2.pdf#page=2. Describe modelos empíricos NDVI–biomasa leñosa y necesidad de inventario regional. NASA CMS: https://carbon.nasa.gov/pdfs/Feature_May_DBFG16_CMS.pdf#page=1. Formula AGB(s)=beta0(s)+beta1(s)*NDVI(s)+error(s); 114371 subparcelas FIA, MODIS; coeficientes varían espacialmente, no valores universales publicados. Extracción textual, capturas no disponibles.
- FAO, Unasylva 238 (2011), p.43 fig.3, https://www.fao.org/4/i2560e/i2560e07.pdf#page=5. México; 16842 parcelas; MODIS 250 m, NDVI escalado 0–256 de estación seca. Cuatro ecuaciones potenciales B=a*x^p en Mg/ha: (4e-11,5.6919,R²=.8334) promedio arbóreo primario/secundario; (4e-8,4.3318,.6384) vegetación primaria; (2e-10,5.347,.7741) árbol/arbusto primario/secundario; (3e-8,4.2473,.4882) herbácea primaria/secundaria. No compatibles con modelo lineal SQL056. Extracción textual de figura, captura no disponible.
- FAO AGRIS, https://agris.fao.org/search/es/records/6a0c15912210501f0000abd7, café agroforestal Perú: confirma comparación de regresión lineal, Ridge, Lasso, RF, XGBoost; registro indexado sin coeficientes, apertura directa fallida. No estimar coeficientes desde R².
- Resultado: sin nuevo par transferible a NDVI instantáneo del piloto café. No se ejecutó modelo, no se cambió SQL056, no se hizo regresión. Solo búsqueda en dominios previamente registrados FAO, NASA, USGS, ESA y Copernicus; no exhaustiva. 

### Consulta restringida a los siete sitios y SQL056 — 2026-12-03
- FAO: https://www.fao.org/4/i3043e/i3043e05.pdf#page=27, figura 11.9a, p.110, confirma 208+7735*NDVI kg/ha; 0.208+7.735*NDVI t/ha, R²=.61, n=25. Ya registrado. El estudio advierte sobre transferibilidad entre tipos de pastizal. Captura no disponible.
- NASA: https://ntrs.nasa.gov/api/citations/20140012784/downloads/20140012784.pdf, NASA/CR–2014-218525, ec.3, p.6, B=-102.106+0.022*V+2.062*L Mg/ha, V=NDVI y L=LAI, R²=.50, MODIS 1 km, Angola. Escalado de predictores no confirmado; requiere LAI, fuera de SQL056; no activar. Captura no disponible.
- USGS: https://www.usgs.gov/publications/impacts-cover-crop-biomass-satellite-based-detectability-cover-crops-maryland, estudio de cultivos de cobertura Maryland: modelo lineal instantáneo R²=.53, integrado R²=.66; coeficientes no recuperados. No confundir correlación con pendiente.
- ESA: https://lps16.esa.int/posterfiles/paper2361/Richter%20et%20al%20JBB%20-%20printed%20version.pdf, Richter et al. 2016, tabla 3, p.260, rendimiento cosechado Miscanthus Mg/ha=a*NDVI-b. Pares (intercepto,pendiente,R²): suelo ligero (-16.75,33.03,.556), medio (-34.64,53.53,.584), pesado (-24.63,41.54,.111), todos (-20.45,36.64,.324). Rendimiento de cosecha, no stock aéreo total; no activar. Captura no disponible.
- Copernicus: https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/clms/bio-geophysical-parameters/vegetation/vegetation-indices/ndvi_global_300m_10daily_v1.html ; NDVI como verdor, sin coeficientes SQL056 identificados en consulta.
- Verra: https://verra.org/methodologies-main/application-for-listed-data-service-providers-under-vm0047/ sec.3.4 requiere evidencia de correlación por tipo forestal/ecorregión; no proporciona coeficientes universales.
- Gold Standard: https://globalgoals.goldstandard.org/standards/403_V2.1_LUF_AR-Methodology-GHGs-emission-reduction-and-Sequestration-Methodology.pdf#page=14, sec.3.10.1, p.14, comprobada visualmente: CF árboles .475, no árboles .4, CO2/C 44/12. Factores previamente registrados; no sustituyen el .47 de SQL056 sin autorización.
Resultado: sin coeficientes nuevos directamente aplicables al piloto de café y SQL056 actual. No se modifica motor ni SQL, no se hace regresión propia. Consulta no exhaustiva.
