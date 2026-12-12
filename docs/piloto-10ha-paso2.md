# PILOT-10HA — Inicio paso 2
Fecha 2026-12-02. Paso 1 cerrado para cálculo de indicadores, respaldo código commit 41fae87d2c1f9140ebc616dc94b00e53c5344ec2 recuperado de GitHub, Drive y Biblioteca, SHA-256 del ZIP a0d13634cb0e0e5bd05fd453dab8fe96003d8cfcf53ecde8105e98355761c827; correo enviado ID 1a236d0d81deed83. No repetir paso 1.

Paso 2: se analizó el reporte original del piloto de 10 ha, ejecución 46883745362, sin nuevo cálculo de indicadores. Las tres escenas concilian 99961.52048011665 m2 (9.996152048 ha en UTM, 10 ha nominales geodésicas); residual de cierre cero. Clasificación actual no verificada: 100% indeterminado. La capa oficial MARN, FeatureServer 156, objeto 53053, cubre 100% del polígono con etiqueta Cafetal (estricta altura), sin fecha de referencia confirmada. Es contexto oficial, no prueba de cultivo actual. No inferir ausencia de infraestructura ni cobertura de sombra. Pendiente identificar fecha y evidencia independiente de cobertura actual y clasificar cultivo/no cultivo sin ampliar AOI.

Fuente: https://geoserver.ambiente.gob.sv/server/rest/services/Clasificacion_por_ecosistemas_y_tipos_de_cobertura/FeatureServer/156
Evidencia: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46883745362

## Contraste de fuentes oficiales (2 diciembre)
MARN SIMACC documenta mapas históricos y actualizaciones, pero no permite atribuir automáticamente una fecha al objeto 53053. https://simacc.ambiente.gob.sv/p/clasificacion-ecosistemas. Copernicus LCM-10 v2 (2020/2024) es referencia de cobertura física a 10 m, no de uso agrícola actual; una clase arbórea no distingue por sí misma cafetal de bosque. https://data.europa.eu/data/datasets/0d2cafc9-be0e-4146-a20e-55acfbc512c2?locale=en. Se ejecuta consulta de metadatos y servicios oficiales MARN sin recalcular el paso 1. Ninguna nueva superficie confirmada hasta obtener evidencia.
