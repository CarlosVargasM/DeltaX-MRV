# ESA y FAO: cotejo directo de fuentes institucionales

02-12-2026. Las seis ecuaciones ESA existentes se contrastaron con el texto del ATBD v3 indexado en el portal ESA. Se solicitó captura de las páginas y no fue accesible; no se afirma cotejo visual ni equivalencia con v7. No se cambia la metodología DeltaX.

## ESA-3-5

`CD=1-exp(-q*h)`

CD fracción de cobertura de dosel; h=RH100 GLAS en m; q en m^-1, estimado por regresión de huellas GLAS por ecorregión WWF y cuadrícula 1 grado; rango observado 0.019–0.153, no constante universal.

Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf#page=73; sección 3.16.1.

## ESA-3-6

`AGB=p1*H^p2`

H=RH100 ICESat GLAS en m; AGB Mg/ha; p1 y p2 estimados por mínimos cuadrados no lineales, tablas 3-6 y 3-7 p.78 por zona y mínimo de huellas. Calibración sobre agregados 0.25 grados; no usar como coeficiente universal de parcela.

Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf#page=76; sección 3.16.2.

## ESA-4-1

`sigma_f=(1-eta)*sigma_g+eta*sigma_g*T+eta*sigma_v*(1-T)`

eta fracción de área cubierta; T transmisividad de ida y vuelta, exp(-alpha*h), alpha atenuación de dos vías por metro en escala natural, h espesor de capa atenuante; sigma en escala lineal, no dB.

Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf#page=87; sección 4.3.

## ESA-4-2

`sigma_f=sigma_g*exp(-beta*V)+sigma_v*(1-exp(-beta*V))`

V volumen de fuste GSV m3/ha; beta empírico ha/m3; sigma suelo y vegetación estimados por entrenamiento de radar. Ecuación histórica de volumen, no densidad directa de biomasa.

Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf#page=87; sección 4.3.

## ESA-4-5

`V=-ln((sigma_m-sigma_v)/(sigma_g-sigma_v))/beta`

V GSV m3/ha; beta ha/m3; sigma lineal. Inversión exige beta y denominador no nulos, argumento log positivo. Saturación: límite superior 1.2 Vdf; banda de tolerancia 3 veces incertidumbre de retrodispersión; fuera de banda no recuperar GSV. No introducir estos límites en motor DeltaX.

Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf#page=94; sección 4.3.1.5.

## ESA-4-16

`h=-ln(1-eta)/q`

eta fracción de cobertura, 0<=eta<1; q de ecuación 3-5, positivo, unidad m^-1; h en m. No extrapolar eta=1.

Fuente: https://climate.esa.int/media/documents/D2_2_Algorithm_Theoretical_Basis_Document_ATBD_V3.0_20210614_hkrml_SQ_MS.pdf#page=111; sección 4.4.2.

## Coeficientes históricos de altura

Tablas 3-6 y 3-7, p.78; umbral estricto de huellas por píxel de 0.25 grados. Los valores ausentes no se imputan. No se asignan a PILOT-10HA.

| Zona | Huellas > | p1 | p2 |
|---|---:|---:|---:|
| Tropical húmedo | 0 | 2.7544 | 1.3914 |
| Tropical húmedo | 100 | 2.2233 | 1.488 |
| Tropical húmedo | 200 | 1.9446 | 1.5296 |
| Tropical húmedo | 300 | 1.5801 | 1.6063 |
| Tropical húmedo | 400 | 1.4957 | 1.6222 |
| Tropical húmedo | 500 | 1.6651 | 1.5761 |
| Tropical seco | 0 | 6.9638 | 0.8524 |
| Tropical seco | 100 | 10.509 | 0.745 |
| Tropical seco | 200 | 22.6443 | 0.4364 |
| Tropical seco | 300 | 30.3126 | 0.3463 |
| Tropical seco | 400 | 36.8574 | 0.2686 |
| Tropical seco | 500 | 63.9148 | 0.0325 |
| Templado húmedo | 0 | 8.4097 | 0.9015 |
| Templado húmedo | 100 | 11.9814 | 0.7998 |
| Templado húmedo | 200 | 15.5787 | 0.7169 |
| Templado húmedo | 300 | 32.202 | 0.4621 |
| Templado húmedo | 400 | 8.5486 | 1.0482 |
| Templado seco | 0 | 2.801 | 1.174 |
| Templado seco | 100 | 3.4957 | 1.1963 |
| Templado seco | 200 | 5.89 | 1.0412 |
| Boreal | 0 | 7.4667 | 0.8956 |
| Boreal | 100 | 6.5502 | 1.0107 |
| Boreal | 200 | 6.5873 | 1.0226 |
| Boreal | 300 | 7.1631 | 0.9937 |
| Boreal | 400 | 15.0861 | 0.7072 |
| Boreal | 500 | 101.9097 | -0.014 |

## Información directamente en HTML

ESA: https://climate.esa.int/en/projects/biomass/news-and-events/news/algorithm-theoretical-basis-document-atbd-highlights-key-algorithm-improvements-year-2/

FAO: https://www.fao.org/land-water/land/land-governance-and-planning/land-resources-planning-toolbox/detail/ex-ante-carbon-balance-tool-(ex-act)/en

La FAO confirma los módulos y el balance con/sin proyecto; no se encontraron todas las ecuaciones del manual de 2026 en HTML. Las ecuaciones de EX-ACT v7 de 2016 previamente registradas conservan su referencia histórica.
