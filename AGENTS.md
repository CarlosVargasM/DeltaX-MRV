# Instrucción permanente de desarrollo, control y respaldo de DeltaX

Todo desarrollo, modificación, investigación, procedimiento, control, filtro, parámetro, fórmula, modelo o cálculo de DeltaX deberá cumplir obligatoriamente las siguientes condiciones:

1. Autonomía técnica: resolver las necesidades técnicas dentro del alcance autorizado; no imponer nuevas restricciones metodológicas ni bloqueos sin autorización expresa.

2. Registro SQL: incorporar todos los parámetros, estándares, fórmulas, rangos, umbrales, filtros, criterios de aceptación y exclusión, fuentes de información y procedimientos técnicos en la base de datos SQL, evitando parámetros dispersos o incorporados directamente en el código.

3. Implementación efectiva: no limitarse a documentar los procedimientos. Incorporarlos al motor de procesamiento y comprobar su funcionamiento.

4. Controles obligatorios: distinguir errores y falta de validación de ausencia de datos válidos comprobada. Esta última no bloquea el procesamiento ni el cierre de una etapa. Mantener los controles que impiden resultados incorrectos o afirmaciones no verificadas.

5. Validación: ejecutar pruebas con datos reales, comprobar los resultados individualmente y documentar las diferencias, errores y limitaciones.

6. Respaldo obligatorio: guardar todos los desarrollos, códigos, documentos, parámetros SQL, mediciones individuales, resultados de pruebas y evidencias en los tres repositorios:

   - GitHub.
   - Google Drive.
   - Biblioteca de ChatGPT.

7. Trazabilidad: mantener identificación de versiones, fechas, fuentes originales, modificaciones y resultados históricos, sin eliminar las evidencias anteriores.

8. Verificación de respaldos: comprobar que los archivos fueron efectivamente guardados y que pueden recuperarse.

9. Continuidad del desarrollo: identificar y resolver las dependencias técnicas sin esperar instrucciones adicionales del usuario, salvo cuando se requieran decisiones estratégicas, metodológicas o autorizaciones específicas.

10. Criterio de finalización: ninguna actividad podrá declararse terminada mientras no esté implementada, probada, documentada, registrada en SQL cuando corresponda y respaldada en los tres repositorios.

## Vigencia y coexistencia

Esta instrucción es complementaria. No deroga, reemplaza ni modifica los requisitos, parámetros, estándares, procedimientos ni decisiones previamente aprobados. Cualquier modificación de estos requiere trazabilidad y, cuando corresponda, aprobación expresa del usuario.

## Fuentes oficiales (decisión del usuario, 2026-12-01)
No utilizar ETH Zürich. Para nuevas fuentes, exigir origen oficial de autoridad competente, organismo intergubernamental o agencia espacial pública, y autorización de uso. Bloquear las propuestas no oficiales o de origen no comprobado hasta autorización expresa; conservar evidencia histórica separada. Una licencia abierta o alojamiento en un portal oficial no sustituye la procedencia oficial. No usar Earth Engine no comercial para la demostración empresarial. Esta regla complementa las anteriores.

## Excepción autorizada: OpenStreetMap (2026-12-01)
El usuario autoriza OSM únicamente como fuente complementaria de contraste. Mantener capa separada, atribución ODbL y fecha de actualización. No reemplazar fuentes oficiales, ni excluir cultivo o asignar biomasa cero automáticamente. No inferir ancho vial de ejes ni usar datos actuales como prueba histórica. Consultar únicamente áreas públicas explícitamente autorizadas. Validar con datos reales antes de producción.

## Regla permanente: valores negativos de indicadores (2026-12-01)
Decisión expresa del usuario. Después de aplicar los filtros existentes, excluir todo valor negativo de cualquier indicador satelital de los cálculos operativos, promedios, comparaciones históricas y resultados derivados. Conservar el valor original y su trazabilidad únicamente como evidencia; nunca sustituir por cero. Si no quedan observaciones elegibles, el resultado es nulo/no disponible, no cero. Registrar el porcentaje de negativos respecto de las mediciones válidas después de los filtros y antes de excluir los negativos. Si supera el 1 %, informar el porcentaje por correo a carlos.p.vargas.m@gmail.com; si es igual o inferior al 1 %, no enviar alerta por este concepto. El umbral es exclusivamente informativo: no detiene el procesamiento ni exige investigación individual por el signo. Los controles de calidad independientes siguen vigentes. Parámetros SQL NEG-06 y NEG-07. Mantener el área piloto original sin ampliación no autorizada.

## Reducción autorizada del piloto (2026-12-02)
Los cinco pasos se ejecutarán consecutivamente exclusivamente sobre PILOT-10HA (10 ha, polígono interno del área anterior, SQL 026). El área de 119,60 ha y sus resultados quedan como archivo histórico: no reutilizar sus resultados para calcular o validar el nuevo piloto, no ejecutar pruebas nuevas sobre ella. Mantener filtros, fórmulas, umbral no bloqueante, fuentes oficiales, respaldos y avisos. Paso 1 primero; no iniciar pasos 2–5 antes de su cierre. La selección central de 10 ha es técnica y provisional respecto de representatividad de las clases; no presumir presencia de café ni infraestructura. No ampliar ni sustituir el polígono sin autorización.

## Regla aprobada de cultivo (2026-12-02)
SQL 027; el paso 2 utiliza exclusivamente la inferencia satelital de engine/cultivation_satellite.py. Los mapas oficiales son contraste separado, no entrada, requisito ni veto. Ausencia de registro no implica no cultivo; registrar discrepancias sin alterar la inferencia. Ausencia comprobada de mediciones válidas: Sin datos (SQL 035), no bloqueante. Falta de modelo o error: informar separadamente. Cuadratura del 100%. Las antiguas clases candidatas dependientes de referencia quedan como contexto y no constituyen resultados operativos del paso 2. No afirmar capacidad agronómica sin calibración y validación independiente.

## Regla permanente: ausencia comprobada de datos (2026-12-02)
SQL 035, MD-01 a MD-08, aprobadas expresamente por el usuario para toda DeltaX. Registrar Sin datos; no imputar ni reclasificar; no repetir cálculos ni investigar nuevamente ausencia comprobada; no bloquear procesamiento o cierre por esa ausencia; cuadrar 100% de la superficie y reportar hectáreas y porcentajes. Los errores del motor y de integridad deben mantenerse separados y corregirse. Conserva filtros de paso 1 y controles de verificación de biomasa: cerrar procesamiento no equivale a certificar valores inexistentes. La regla es transversal; los módulos futuros deberán utilizar engine/missing_data.py. No reabrir pasos cerrados ni reprocesar resultados históricos por aplicar esta regla.

## Contexto territorial general (SQL 039, 2026-12-02)
Incorporar covariables geográficas y ambientales oficiales como características complementarias para todas las categorías relevantes. No filtros particulares de manglar, ni exclusiones automáticas por altitud o distancia. Mantener la línea base y evaluar con datos reales antes de activar. No imputar datos auxiliares faltantes ni reabrir pasos 1/2.

## Continuidad de modelos y estimaciones — SQL 041 (2026-12-02)
- MOD-01: Reconocer modelos DeltaX ya desarrollados y sus pruebas, calibraciones y correcciones; registrar resultados por modelo sin confundir cobertura con biomasa.
- MOD-02: Utilizar las versiones vigentes corregidas y sus parámetros trazables; conservar resultados históricos.
- MOD-03: No repetir etapas terminadas sin causa técnica concreta.
- MOD-04: No exigir modelo validado por terceros como condición para estimar biomasa, carbono o CO2.
- MOD-05: No condicionar estimaciones a certificación externa; no presentarlas como créditos certificados.
- MOD-06: Fuentes complementarias ausentes no bloquean otras estimaciones; no imputar mediciones inexistentes.
- MOD-07: Mostrar estimaciones calculadas, identificando modelo, versión, fecha, unidades, parámetros, cobertura y limitaciones conocidas.
- MOD-08: No imponer nuevas restricciones de alcance o metodológicas sin autorización expresa; conservar controles de integridad y calidad aprobados.
- MOD-09: Distinguir existencias estimadas, cambios de existencias y créditos certificados.
Esta decisión sustituye las restricciones contradictorias sobre estimaciones no certificadas. Los modelos ya desarrollados de clasificación se conservan; no se declara validado un modelo de biomasa que no tenga evidencia correspondiente. No reutilizar datos del área histórica. No modificar los cinco pasos cerrados.

## Procedencia obligatoria — SQL 042 (2026-12-02)
- MOD-10: Las estimaciones propias de biomasa, carbono y CO2 se calculan exclusivamente con el modelo DeltaX vigente y los datos procesados por DeltaX del periodo y poligono solicitados. Los productos de biomasa o carbono ya estimados por terceros solo sirven de referencia o contraste o calibracion, nunca sustituyen el calculo propio. Prohibido copiarlos, recortarlos, convertirlos o extrapolarlos y presentarlos como resultados propios. Prohibido sustituir el periodo solicitado por uno anterior. Conservar evidencia externa separada y no contabilizarla como avance del calculo propio.
El cálculo ESA 2023/2024 se excluye del resultado operativo y del contador. El piloto no se reabre.

## Triple restricción SQL 043
PROV-01: SQL rechaza origen externo y alcance incorrecto. PROV-02: el motor exige código e insumos registrados con huellas y reproduce el cálculo. PROV-03: la publicación exige coincidencia con la reproducción, no basta una etiqueta. Los resultados externos quedan en evidencia; la ausencia de estimación propia no bloquea otros módulos. No supone certificación externa ni reapertura de pasos cerrados. No se registra un modelo o insumo ficticio para satisfacer el control.

## Instrucción aprobada: representación visual de parcelas FTW (2026-12-05)
Para el visor 2D DeltaX, utilizar directamente los polígonos de parcelas agrícolas existentes de Fields of the World (FTW), conservando sus contornos irregulares, dimensiones y separación. Sobre fondo oscuro y neutro, el círculo móvil y redimensionable funciona como ventana dinámica: revela y colorea individualmente las parcelas dentro de su perímetro según el indicador seleccionado; fuera del círculo no se resaltan las parcelas. Al mover o redimensionar el círculo, actualizar la selección y los resultados. El panal de abejas es una capa independiente que respeta los límites individuales de las parcelas. No utilizar OpenStreetMap ni imágenes Sentinel-1, Sentinel-2 u otras imágenes satelitales como fondo o sustituto de esta representación visual. Sentinel sigue siendo fuente de cálculo de indicadores y OSM conserva su uso complementario de contraste autorizado; esta instrucción no modifica los motores ni las fuentes de procesamiento. Respetar el diseño visual, colores, tipografía, tamaños y proporciones aprobados. No sustituir las parcelas existentes ni exigir nuevas adquisiciones o vértices para esta representación. No guardar ni publicar una nueva versión del visor sin aprobación expresa del resultado.

## Autorización vinculante Tarea 7 (2026-12-08; SQL064)
Aplicar los diez pasos de docs/task7-autorizacion-20261208.md y las reglas SQL064. Círculos con coordenada y hectáreas del registro conciliado; no buscar polígonos ni repetir investigaciones. Fuente satelital única CDSE Sentinel-2 L2A. Prohibidos Earth Search, Planetary Computer, otras fuentes, fallback y reutilización de mediciones anteriores. No cambiar fórmulas, filtros, áreas, períodos ni fuentes sin autorización expresa del usuario y migración versionada. Respaldar código, SQL, reglas y evidencias en GitHub, Drive y biblioteca ChatGPT. No confundir preparación o consulta de catálogo con extracción completa. Las rutas heredadas incompatibles no pueden ejecutarse para adquirir datos; el transporte autorizado está en engine/task7_policy.py.
