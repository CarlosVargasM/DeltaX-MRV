# Piloto de cobertura obligatoria y radar RTC — San Carlos
Fecha de referencia: 30-11-2026 (UTC del proceso: 01-12-2026).
## Control obligatorio
- engine/sql/009_coverage_gate.sql incorpora 12 clases preliminares SCL, 10 parámetros de bloqueo, fuentes de referencia y seis nuevas reglas de cobertura (15 reglas totales).
- engine/coverage_gate.py, parcel_indices.py y sentinel_indices.py aplican la clasificación preliminar a cada píxel de la grilla, antes de procesar indicadores y sin condicionar al signo. Mantener clases SCL 20 m; su contexto en una grilla de 10 m no equivale a clasificación independiente de 10 m.
- No hay modelo aprobado ni cobertura independiente confirmada. El resultado de biomasa verificada permanece nulo (no cero). Agua, suelo desnudo, infraestructura y otras superficies solamente reciben cero de biomasa viva aérea tras confirmación de calidad y ausencia en toda la unidad. No se infieren otros reservorios.
- observation_carbon.py y daily_gpp.py requieren opt-in explícito --experimental para investigación no verificada. monitor_cycle.py registra estado de bloqueo. El producto ESA CCI histórico de 100 m sigue siendo referencia, no producto verificado a 30 m.
- Se preservan índices originales, clases, estado y ausencia de evidencia. Falta integrar evidencia independiente de cobertura, fracciones de píxeles mixtos y el modelo aprobado en un flujo de producción.
## Pruebas de cobertura
- Escena S2B_T16PCA_20260311T162633_L2A, parcela 81ac2574-8243-5728-a0e6-c058a07573b8 y entorno de 1.800 m. 34.782 registros en grilla 20 m, 139.128 en grilla 10 m (no sumar como observaciones independientes).
- Grilla de 20 m: 32.799 vegetación candidata, 1.447 superficie no vegetada o rala candidata, 72 superficies oscuras/sombras topográficas, 429 sombras de nube, 12 sin clasificar, 23 nubes de probabilidad media. La parcela tiene 18 registros de 20 m, todos SCL 5. No prueba ausencia de vegetación.
- WorldCover 2021: 937 registros de referencia de 10 m clase construcciones en el entorno; son etiquetas históricas, no confirmación actual.
- Primera consulta OSM rechazada HTTP 406; segunda prueba encontró un defecto de nombre de variable del fallback, corregido. El fallo se registra como fuente no disponible, nunca como ausencia de construcciones. Los accesos alternativos se prueban nuevamente.
- Pruebas automáticas: 17 satisfactorias. Evidencia inicial: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46550801006 ; segunda: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46550983170 . Corrección y nueva prueba: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46551214592 .
## Radar RTC
- Sentinel-1 RTC de Planetary Computer, adquisición 25-11-2026 00:05:01 UTC; escena S1C_IW_GRDH_1SDV_20261125T000447_20261125T000516_010486_014F59_rtc. 74 centros de píxel en parcela, 74 pares VV/VH finitos positivos, espaciado 10 m, no resolución efectiva de 10 m. Promedios de retrodispersión lineal 0,1015008725 VV y 0,0226625645 VH. No equivalen a biomasa.
- OPERA RTC-S1 V1 (NASA/JPL, 30 m de espaciado): 3 candidatos de catálogo en el período 31-10 al 30-11-2026, no mediciones extraídas. Fuente: https://www.jpl.nasa.gov/go/opera/products/rtc-product/ .
- 010_radar_sources.sql registra parámetros de radar y fuentes de infraestructura; el código del piloto consume sus parámetros. Pendiente: validación de geometría, ruido y máscara de sombras radar, emparejamiento temporal con óptica/GEDI y calibración independiente.
- Evidencia real: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46550892329 ; artefacto 15440274676.
## Estado
El bloqueo está implementado y probado; la clasificación final integral, el modelo biomasa, el CO2 validado y el reprocesamiento de las 247 parcelas no están completos. Los parámetros piloto no se presentan como exigencias de Verra/Gold Standard.
