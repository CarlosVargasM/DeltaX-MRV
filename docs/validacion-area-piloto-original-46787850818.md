# Validación del área piloto original (ejecución 46787850818)
Fecha: 2026-12-01 (Chile). Alcance sin ampliación: tres escenas existentes, AOI exploratoria original. No incluye la ampliación a 247 parcelas.
- 18 archivos NPZ recuperados y cotejados mediante SHA-256.
- 134.774 mediciones válidas; cero discrepancias en la reconstrucción de reflectancia desde los DN almacenados y escala/offset STAC a tolerancia 0,000001.
- Archivo ZIP SHA-256: bfb7d94797a1fc2379be9ade51d8303bc42af868d0cb816195aac22451a267a5.
- 35 observaciones negativas: NDMI 33, NBR 2; 18 pares únicos de ubicación e indicador. SCL 4: 34, SCL 5: 1. 14 observaciones tienen al menos una fecha alternativa no negativa de las mismas tres escenas; 21 mantienen signo negativo en todas las otras fechas. Esto no identifica su causa física ni prueba ausencia de vegetación.
- Paso 2: 119,5968035 ha conciliadas aritméticamente; 100 % indeterminado en los grupos cultivo/no cultivo. Los candidatos de cobertura arbórea no distinguen plantación de vegetación natural.
- Paso 3: en la cuadrícula de 10 m, MARN indica 78 centros de cultivos anuales, 11 de tejido edificado discontinuo, 2 de bosque latifoliado secundario y 11.914 sin etiqueta. Referencia sin fecha ni escala confirmadas; no es validación actual.
- Paso 4: no hay centros de café identificados en el contraste del área; no prueba ausencia de café ni habilita clasificación de sombra.
- Paso 5: 11 centros de tejido edificado discontinuo como contexto, no geometría de infraestructura; no inferir techos, caminos o superficies verificadas.
- Pendiente: contraste directo de rasters fuente; causa territorial de negativos; fechas históricas equivalentes; evidencia independiente de clases, régimen de sombra e infraestructura. Ningún paso está integralmente cerrado.
- Evidencia de ejecución: https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/46787850818
- Archivo original respaldado en Google Drive (1RASe-BZy8CJxDASA12GRb8M7aFt_TRZw) y Biblioteca de ChatGPT. El respaldo de todos los desarrollos y la recuperación de la biblioteca aún deben verificarse.
