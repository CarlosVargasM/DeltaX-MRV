# DeltaX-MRV | Informe de control de cuotas de Copernicus / Sentinel

**Fecha de referencia:** 27 de diciembre de 2026 (Chile).  
**Estado:** límites públicos verificados; saldos de la cuenta DeltaX pendientes de lectura autenticada.

## Panel oficial

- [Cuotas y créditos de procesamiento — Copernicus Sentinel Hub Dashboard](https://shapps.dataspace.copernicus.eu/dashboard/)
- [Estadísticas de consumo — Usage](https://shapps.dataspace.copernicus.eu/dashboard/#/statistics)
- [Documentación oficial de cuotas y limitaciones](https://documentation.dataspace.copernicus.eu/Quotas.html)
- [Preguntas frecuentes y ampliación de cuotas](https://documentation.dataspace.copernicus.eu/FAQ.html)
- [Presentación técnica oficial de cuotas (octubre de 2026, pp. 5, 8 y 9)](https://dataspace.copernicus.eu/sites/default/files/media/files/2026-10/1715_disentangling_the_cdse_quota.pdf)

El panel Sentinel Hub documentado por Copernicus muestra, para las unidades de procesamiento y solicitudes, la asignación configurada, el consumo del período y el saldo. La cuenta activa puede tener una asignación diferente de los límites públicos generales: registrar el valor mostrado por el panel, no asumirlo. La presentación oficial de octubre de 2026 indica que no hay un panel de cuota para S3/OData; no equiparar las estadísticas de Sentinel Hub con la totalidad de las descargas.

## Matriz de control

| Servicio / recurso | Referencia general publicada | Renovación o ventana | Asignado a DeltaX | Consumido | Disponible |
|---|---:|---|---|---|---|
| Sentinel Hub: unidades de procesamiento | 10.000 PU | Mensual, primer día | Pendiente | Pendiente | Pendiente |
| Sentinel Hub: solicitudes | 10.000 | Mensual, primer día | Pendiente | Pendiente | Pendiente |
| Sentinel Hub: solicitudes por minuto | 300 | Por minuto | Pendiente | No es saldo mensual | No es saldo mensual |
| Sentinel Hub: PU por minuto | 300 | Por minuto | Pendiente | No es saldo mensual | No es saldo mensual |
| openEO: créditos | 10.000 (incremento temporal según guía) | Mensual, primer día | Pendiente | Pendiente | Pendiente |
| S3/OData: transferencia de datos disponibles inmediatamente | 12 TB | 30 días móviles | Pendiente | No verificado | No verificado |
| S3/OData: conexiones concurrentes de datos disponibles inmediatamente | 4 | Continuo | Pendiente | No es saldo mensual | No es saldo mensual |
| S3: solicitudes por minuto | 2.000 | Por minuto | Pendiente | No es saldo mensual | No es saldo mensual |
| Acceso HTTP directo a COG | 50.000 solicitudes | Mensual, primer día | Pendiente | Pendiente | Pendiente |

La guía indica que, al superar el umbral de transferencia de 12 TB en la ventana móvil, el servicio de datos disponibles inmediatamente reduce su velocidad a 1 MB/s y una conexión concurrente hasta que disminuya el volumen de los últimos 30 días. No equivale a un bloqueo total.

## Formato para el informe de seguimiento

Para cada consulta de cuota registrar: fecha y hora de Chile, servicio, tipo de cuenta, unidad, período, cuota configurada, consumo, saldo, renovación, fuente y estado de verificación. No almacenar credenciales, identificadores de sesión ni capturas de cuenta privada en este repositorio público.

- **Verificado:** valor observado mediante el mecanismo oficial autenticado de la cuenta.
- **Referencia pública:** valor de la documentación; no representa necesariamente el saldo de DeltaX.
- **No disponible / no verificado:** informar explícitamente; no sustituir por cero o por cuota ilimitada.
- **Consumo propio:** medir los bytes y solicitudes de DeltaX-MRV por proveedor en su propio registro de ejecución, sin confundirlos con el consumo total de la cuenta de Copernicus.
- **Suficiencia:** comparar demanda real incremental, recuperación histórica y reprocesamientos con los recursos disponibles de cada servicio; no sumar unidades incompatibles (PU, solicitudes, créditos y TB).

## Finalidad para DeltaX

Usar esta información para evaluar la continuidad de DeltaX-MRV y DeltaX-EarthEngine como motores independientes con datos comunes equivalentes, preservando fuentes específicas y evitando duplicados. Mantener los SQL independientes. Identificar qué catálogo y API utiliza realmente cada flujo; no atribuir a Copernicus una solicitud cursada a un proveedor diferente. La existencia de una cuota no confirma que los motores sean gemelos ni que se haya completado la descarga.

**Alcance de este informe:** referencia y enlace al panel oficial, no integración automática ni consulta autenticada de la cuenta. No modifica los motores, los flujos programados, las cuotas, la configuración de acceso ni los datos existentes.
