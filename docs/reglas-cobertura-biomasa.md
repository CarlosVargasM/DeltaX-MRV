# Reglas de cobertura y biomasa aérea viva — DeltaX MRV
Versión 1.0. La ausencia confirmada de vegetación aérea viva es diferente de la ausencia de una observación válida.

- Agua sin vegetación y suelo desnudo: biomasa aérea viva cero únicamente con evidencia independiente, medición válida y confirmación de ausencia en toda la unidad espacial. SCL 5 o 6, un índice negativo o una máscara por sí solos no acreditan esa ausencia. No se infiere carbono de suelo, raíces, vegetación sumergida ni madera muerta.
- Vegetación, vegetación seca, quemada y cobertura mixta: estimar biomasa viva mediante referencia o modelo validado aplicable. No sustituir por cero por signo del índice.
- Nubes, sombra contaminante, NoData y cobertura desconocida: biomasa no disponible, no cero.
- Conservar valores originales y clases en el historial; comparar existencias solo para fechas y soporte espacial comparables. Cambio de existencias no equivale automáticamente a remoción neta ni créditos.
- SQL 007_biomass_cover.sql registra nueve reglas de cobertura y cuatro transiciones. biomass_cover.py implementa evaluación y comparación con confirmaciones explícitas; aún no clasifica imágenes ni está integrado en los modelos derivados ni en la persistencia histórica. No se modifican mediciones históricas.
