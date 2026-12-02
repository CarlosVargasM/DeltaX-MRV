# Instrucción permanente de desarrollo, control y respaldo de DeltaX

Todo desarrollo, modificación, investigación, procedimiento, control, filtro, parámetro, fórmula, modelo o cálculo de DeltaX deberá cumplir obligatoriamente las siguientes condiciones:

1. Autonomía técnica: identificar e incorporar todos los requisitos, controles y validaciones necesarios para el correcto funcionamiento de la plataforma, aunque no hayan sido solicitados expresamente por el usuario.

2. Registro SQL: incorporar todos los parámetros, estándares, fórmulas, rangos, umbrales, filtros, criterios de aceptación y exclusión, fuentes de información y procedimientos técnicos en la base de datos SQL, evitando parámetros dispersos o incorporados directamente en el código.

3. Implementación efectiva: no limitarse a documentar los procedimientos. Incorporarlos al motor de procesamiento y comprobar su funcionamiento.

4. Controles obligatorios: establecer controles bloqueantes cuando la ausencia de información, evidencia o validación pueda generar resultados incorrectos.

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
