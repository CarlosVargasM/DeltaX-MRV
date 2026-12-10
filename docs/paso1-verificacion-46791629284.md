# Paso 1: verificación independiente de la evidencia de ejecución 46791629284
Fecha: 2026-12-02. Área piloto original, sin ampliación.

Se descargó el artefacto mrv-spectral-territorial-pilot (15560503826), se comprobaron los 18 SHA-256 de los NPZ contra el reporte y se recalcularon los seis índices en float64 a partir de la reflectancia guardada. Se comprobó que el vector operativo es igual al original con negativos convertidos a NaN, sin alterar los originales. Cero discrepancias de fórmula a tolerancia 1e-6 y cero discrepancias de exclusión. Máxima diferencia absoluta 5.643031e-8. No hubo violaciones de rango en los cuatro índices de diferencia normalizada.

| Fecha escena | Índice | Válidos antes de exclusión | Negativos | % | Operativos |
|---|---|---:|---:|---:|---:|
| 2026-02-04 | NDVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-02-04 | EVI | 12004 | 0 | 0.000000 | 12004 |
| 2026-02-04 | SAVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-02-04 | NDRE | 2970 | 0 | 0.000000 | 2970 |
| 2026-02-04 | NDMI | 2970 | 7 | 0.235690 | 2963 |
| 2026-02-04 | NBR | 2970 | 0 | 0.000000 | 2970 |
| 2026-02-14 | NDVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-02-14 | EVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-02-14 | SAVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-02-14 | NDRE | 2970 | 0 | 0.000000 | 2970 |
| 2026-02-14 | NDMI | 2970 | 10 | 0.336700 | 2960 |
| 2026-02-14 | NBR | 2970 | 0 | 0.000000 | 2970 |
| 2026-03-01 | NDVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-03-01 | EVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-03-01 | SAVI | 12005 | 0 | 0.000000 | 12005 |
| 2026-03-01 | NDRE | 2970 | 0 | 0.000000 | 2970 |
| 2026-03-01 | NDMI | 2970 | 16 | 0.538721 | 2954 |
| 2026-03-01 | NBR | 2970 | 2 | 0.067340 | 2968 |

Total: 134774 válidos, 35 negativos, 134739 operativos; 0.025969 % global; máximo por índice y escena 0.538721 %. No corresponde alerta ni investigación individual por signo. Umbral no bloqueante.

Contraste directo de rásteres fuente ejecutado y aprobado en GitHub Actions 46876103287: 57 comparaciones banda/indicador/escena, 440340 comparaciones de celdas dentro del AOI (incluye bandas reutilizadas), cero diferencias de DN. Se releyeron los rásteres fuente mediante ventanas e índices de píxel independientes del WarpedVRT de producción. Pendiente verificar respaldo recuperable de todos los desarrollos y cualquier criterio de cierre restante. La máscara independiente de nubosidad no está disponible en este artefacto; SCL sí se aplicó. No se declara cerrado el paso 1.

Contraste directo: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46876103287

Evidencia: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46791629284
