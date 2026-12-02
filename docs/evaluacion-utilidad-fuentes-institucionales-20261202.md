# Evaluación de utilidad de fuentes institucionales — 2026-12-02
Alcance: diez países. Consultas bajo demanda, sin descargar bases nacionales, sin trámites innecesarios. Un geovisor o catálogo no constituye fuente operativa. Separar campos documentados, datos efectivamente leídos, credenciales y licencia.
| País / recurso | Campos o datos | Credenciales y prueba | Aplicación y decisión |
|---|---|---|---|
| SV MARN ecosistemas | objectid, cobertura, clasifecosistema, clasifunesco, geometría | No en ejecuciones anteriores; evidencia paso 2, 31 referencias entrenamiento; consulta actual no comprobada | Útil, ya integrada como referencia histórica; no repetir |
| SV SIMACC API | Datos adicionales no demostrados | Cuenta/token obtenidos; 403; solicitud 1 dic | Excluir del contador operativo; no esperar respuesta |
| SV MARN IFN / CENTA | No se comprobaron registros georreferenciados de campo ni capa agrícola adicional | Portal público; no se justifica solicitar cuenta | No integrar sin datos concretos |
| GT INAB inventario | nombrecientifico_arbol, tipo_medicion; otro servicio h_total_m, diam_copa_m, ab_p | Metadatos públicos; conteo previo tabla 8 = 0; segundo servicio sin registros comprobados | Biomasa/copa potencial; no afirmar disponibilidad de observaciones |
| GT MAGA cobertura 2020 | 96 clases documentadas, escala 1:50000 | Servicio indexado, apertura actual Invalid URL, consulta count falló | Clasificación histórica; excluir enlace inválido hasta contar con servicio funcional |
| HN ICF | Café 2020, referencia pública de 11 MB | Enlace de datos no comprobado; no descargar masivamente | Calibración histórica de café, no sombra; no integrar aún |
| NI INETER | 17 clases históricas, cultivos anuales/perennes, palma, cacao, café 2020 documentados | WMS publicado; no se comprobó GetFeatureInfo o servicio numérico efectivo | Comparación temporal potencial; no contar geovisor |
| CR SINAC SIREFOR | Variables dasométricas, biomasa y carbono documentadas | Publicación pública, microdatos no probados | No integrar publicaciones como datos de campo; SNIT/ICAFE restringido comercialmente, no solicitar sin demostrar utilidad adicional |
| PA MiAmbiente | Classvalue, Class_name, Count, OID, RGB; raster 2021 | Metadatos JSON leídos sin credenciales, identify puntual no respondió; SHP/TIF verificados antes | Cobertura histórica útil; no repetir descargas, buscar consulta puntual |
| BZ BNSDI / Forest Department | No se comprobaron campos ni datos específicos consultables | Portal público, sin prueba de datos | No integrar ni contar portal/geovisor |
| MX CONAFOR | Altura, diámetro, densidad, área basal, cobertura copa, biomasa aérea, carbono; inventario 2015–2020 CSV publicado | Catálogo de datos abiertos identificado; lectura de muestra no lograda | Calibración forestal potencial, no afirmar acceso operativo |
| MX INEGI | Uso del suelo y vegetación | Error TLS previo; sin muestra actual | No integrar aún |
| CO IDEAM bosque 2025 | Raster 1 bosque, 2 no bosque, 3 sin información; 30.717 x 30.262 m | Acceso sin credenciales y lectura raster previos; sin nueva descarga | Contraste cobertura forestal, no biomasa; buscar consulta puntual |
| CO IDEAM IFN / IGAC | Sin registros de campo ni capas adicionales comprobados | Portal público | No integrar sin datos específicos |
| BR SFB IFN | Especies y DAP >=5 / >=10 cm; CSV por estado | Catálogo y enlaces públicos; muestra no leída; portal indica licencia no suministrada para DAP10 | Calibración forestal potencial; licencia y muestra pendientes antes de integrar |
| BR INPE TerraBrasilis | WFS oficial PRODES/DETER, supresión de vegetación nativa | URL WFS documentada; GetCapabilities no respondió en navegación | Contraste pérdida forestal; campos de capa no confirmados |
| BR IBGE/SIDRA | Estadística agregada; no geometría predial | Consulta SIDRA intentada sin respuesta | Excluir del objetivo de identificación predial; cobertura IBGE no evaluada a nivel de campos |
Fuentes específicas:
- SV https://geoserver.ambiente.gob.sv/server/rest/services/Clasificacion_por_ecosistemas_y_tipos_de_cobertura/FeatureServer/156
- GT https://sig.inab.gob.gt/server/rest/services/Hosted/service_5e159101c31b4702b664de122eb3b7c4/FeatureServer/layers ; https://sig.inab.gob.gt/server/rest/services/Hosted/service_cf2c47f81ab14f2ba49b4b57a1158480/FeatureServer/layers
- GT MAGA https://services7.arcgis.com/GiRdElkaR63DBUFH/arcgis/rest/services/COB_FORES_20_Clip/FeatureServer/0
- HN https://sigmof.icf.gob.hn/mapa-de-cafe/
- NI https://www.ineter.gob.ni/ide-ineter/geoservicios/
- CR https://www.sirefor.go.cr/Sirefor/publicaciones_tabla?nombre=INF
- PA https://geoportal.miambiente.gob.pa/server/rest/services/Nodo_Suelos/MapServer/1?f=pjson
- MX https://www.datos.gob.mx/dataset/inventario_nacional_forestal_suelos_ciclo_2015_2020
- BR https://dados.florestal.gov.br/pt_BR/dataset/dap-10-por-uf-ifn ; https://dados.florestal.gov.br/pt_BR/dataset/dap-5-por-uf-ifn ; https://terrabrasilis.dpi.inpe.br/geoserver/ows
Resultado parcial: no se obtuvieron nuevas observaciones numéricas de campo en esta revisión. No se afirma que los recursos no comprobados sean inútiles; solamente que no están demostrados para integración. No incluir SIMACC ni geovisores como pendientes operativos. No se alteran modelos ni se reabren pasos del piloto.

## Continuidad aprobada por el usuario — 2026-12-02
Conservar esta evaluación como línea base. Revisar después un sitio institucional por vez, país por país, sin ampliar el alcance. Para cada recurso: identificar campos disponibles, probar consulta puntual sin descarga nacional, registrar credenciales obligatorias o acceso público, y determinar el proceso específico de DeltaX que mejora. Descartar recursos sin utilidad y excluirlos del contador. API SIMACC no es dependencia operativa; no esperar su habilitación. No iniciar otra investigación hasta la siguiente instrucción del usuario.
