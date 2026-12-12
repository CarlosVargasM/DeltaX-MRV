# FTW / DeltaX — registro de evaluación tecnológica
Actualizado: 2026-12-12. No confundir concordancia con FTW publicado con exactitud de campo.
## Pruebas locales
| Tecnología | Resultado | Decisión |
|---|---|---|
| FTW-Q, mosaicos trimestrales Sentinel-2 | 10/10; IoU 97,8624% contra catálogo; tres ejecuciones independientes idénticas | Referencia operativa |
| DeltaX experimental ExtraTrees/RF, índices y textura | Iteración inicial: IoU 37,53% en diez parcelas de validación distintas; iteración 2 mejorada 53,54% en esas diez y 37,91% en diez nuevas | No adoptar restricciones experimentales; no comparar directamente con la muestra de paridad |
| PRUE CC-BY B3 | 0/10; IoU 0% | Primera adaptación no válida para juzgar arquitectura |
| PRUE CC-BY B5 | 0/10; IoU 0% | Igual |
| PRUE CC-BY B7 | 1/10; IoU 2,4511% | Igual |
| PRUE segunda prueba | Pendiente | Evaluar factor 2 de entrada según CLI, mosaicos y escenas reales separadamente; extracción local común |
## Evidencia
- Paridad: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/48913001868
- Aprendizaje iteración 2: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/48911567306
- PRUE primera adaptación: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/48963668204
- Especificación pesos PRUE: https://huggingface.co/fieldsoftheworld/ftw-prue-ccby
- Código oficial: https://github.com/fieldsoftheworld/ftw-baselines
## Fuentes
Sentinel-2: acceso numérico confirmado. PlanetScope, RapidEye, Planet NICFI: acceso numérico local no confirmado. No simular resolución nativa mediante interpolación. FTP posee pesos CC-BY-NC; no aprobar uso comercial con esa licencia.
## Criterios
Conservar diez referencias originales y ejecución de paridad; comparar IoU continuo, áreas y omisiones sin umbrales de aceptación arbitrarios. No inferir mejora real sin referencia independiente. No GEDI. No extrapolar a las 600 ha ni atribuir propiedad cooperativa a las referencias externas. La evolución histórica territorial sigue pendiente según el plan existente.
