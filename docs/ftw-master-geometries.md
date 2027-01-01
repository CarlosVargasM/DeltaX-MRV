# FTW: selección geométrica común por superficie registrada
- Fuente: FTW segunda edición, año 2025; mismo método original de San Carlos Dos (SQL058 y select_parcels.py).
- SQL: engine/sql/023_ftw_selection.sql. 76 radios: 0,1–1 km cada 0,1 km; 1,25–5 km cada 0,25 km; 5,5–10 km cada 0,5 km; 11–50 km cada 1 km; 10.000 candidatos por consulta; tolerancia relativa 1 %. Parcelas completas por distancia, unión LAEA para área sin solapamientos internos. No se agrega un filtro de puntuación. Se conserva el prefijo de parcelas completas más próximo. Una vez incluida la parcela que cruza el objetivo en una consulta completa, aumentar el radio no puede mejorar ese prefijo; se registra la causa de término y no se fuerza el 1 %. Se conserva el mejor resultado de consulta completa frente a una consulta posterior truncada.
- Entrada exclusiva: engine/DeltaX-Master-Cooperatives.json. El objetivo individual es reported_area_ha; el origen es reference.lat/lon. Sin lista fija ni límite de 25. Las altas en el maestro disparan la ejecución.
- Salida: engine/DeltaX-Master-Geometries.json. Geometría candidata y control separado de tolerancia; no se acredita propiedad por similitud de área. Los duplicados entre cooperativas se reportan, no se reasignan.
- GitHub Actions: rebuild-master-geometries.yml, manual o al cambiar los parámetros o el motor. Los GeoJSON, la entrada y la base SQLite de la ejecución quedan en artefactos. Las versiones anteriores del maestro se consultan en el historial de Git; no se guardan copias en el repositorio.
- Si falta una geometría válida, el maestro previo se conserva y se entregan las evidencias de error. Una geometría válida fuera del 1 % queda explícitamente marcada. No se ajusta ni recorta para forzar la superficie. No se calculan biomasa, carbono o CO2.

## Optimización de combinaciones (v1.2)
- Conserva byte a byte las geometrías previas dentro del 1 % si coinciden año, coordenadas y superficie registrada. Para las restantes, evalúa combinaciones de campos completos en los 76 radios. Se conserva el mejor resultado previo si no mejora.
- Subset sum discreto determinista (4000 unidades por superficie objetivo, hasta 3 correcciones por solapamiento por conjunto); no constituye una búsqueda exhaustiva ni una prueba de óptimo global. Cada combinación se verifica con unión LAEA real, sin recortes. Se prioriza tolerancia, luego menos IDs compartidos con otras geometrías previas y proximidad; fuera de tolerancia se prioriza menor diferencia absoluta.
- Primero considera campos sin IDs de las demás cooperativas previas, luego todos los campos. La evaluación paralela no garantiza exclusividad entre nuevas propuestas; los solapamientos resultantes se reportan sin reasignar parcelas. No acredita pertenencia.

## Registro de coordenadas y validación v1.2 (12 diciembre 2026)
- Ejecución 49039917424: 25 geometrías válidas, 24 dentro del 1 % (antes 11). Mazatepeque permanece fuera de tolerancia: 0,05 frente a 0,517621 hectáreas. Persisten 16 pares con IDs compartidos. No se acredita propiedad ni exclusividad.
- Se añade exclusivamente una entrada FTW en el campo existente coordinate_references de cada cooperativa: punto interior calculado de la unión de las parcelas, no coordenada de sede ni ubicación legal. Las coordenadas reference originales y reported_area_ha permanecen intactas; la selección futura sigue usando reference. Ambos maestros están vinculados por ID y SHA-256; se conserva el hash del maestro empleado en la extracción.
- SQL ftw_coordinate_registry conserva ambas referencias, superficie objetivo y geométrica, tolerancia, SHA-256 y fuente. Se deriva de los maestros y se incorpora al registro compartido; no se rellenan los límites legales ni se sustituyen observaciones. La sincronización se repite después de cada consolidación geométrica.

## Limpieza del maestro de cooperativas (12 diciembre 2026, Chile)
Eliminado exclusivamente el campo map (dibujos SVG antiguos) de los 25 registros. Las dos interfaces de monitoreo por cooperativa en las ramas terminal-bloomberg-territorial y mrv-superficies-territoriales leen y verifican GeoJSON del maestro geométrico por ID y SHA-256; renderizan directamente con Leaflet. Se conservan los polígonos, áreas, referencias y demás campos. Auditoría 49043711321 (21 repositorios, 84 ramas), validación 49043824728 (50 mapas, ambas interfaces). SQL sincronizado por ID y hash del maestro. No se ejecuta FTW ni se consulta un proveedor satelital.

## Separación de investigación y control interno (12 diciembre 2026, Chile)
Los bloques research_backup (25 cooperativas) y control_interno (21 cooperativas) se trasladan íntegramente a engine/DeltaX-Cooperatives-Research.json y engine/DeltaX-Cooperatives-Internal-Control.json, respectivamente, como objetos indexados por el ID original. Los registros ausentes permanecen ausentes; no se inventan datos. El maestro conserva todos los demás campos. Auditoría 49044603095: 21 repositorios y 84 ramas, sin lectores directos detectados de estos campos. Se verifica reconstrucción íntegra del maestro v04 a partir de los tres archivos, se conserva cada geometría FTW y se actualizan hashes y SQL.

## Separación final del maestro (12 diciembre 2026, Chile)
El maestro de cooperativas conserva únicamente los campos de identificación y operación en un arreglo JSON de 25 líneas. Todos los lectores unen por ID las referencias del maestro geométrico. Los campos históricos se consultan en DeltaX-Cooperatives-Research.json (incluidas cinco referencias alternativas históricas); localidades y fundamentos en sus maestros independientes. Las geometrías y sus hashes de procedencia no se reescriben. El registro SQL comprueba que cada territorio conserve identificador, superficie registrada y referencia en ambos maestros; no utiliza coordenadas históricas como operativas. Las extracciones FTW quedan bajo ejecución manual explícita, no al modificar el padrón.

## Ámbito de trabajo aprobado (26 diciembre 2026)
El propietario del proyecto aprobó los polígonos de las 25 cooperativas como ámbito de trabajo, igual que el perímetro del BioMuseo. No son límites legales ni acreditan propiedad: siguen siendo parcelas candidatas FTW y las páginas conservan sus avisos.
- `DeltaX-Master-Cooperatives.json`: `territory_status` pasa de `boundary_pending` a `user_approved_monitoring_scope_not_legal_boundary`. No cambia ningún otro campo.
- `DeltaX-Master-Geometries.json`: cada cooperativa lleva `scope_approval` con la fecha y el SHA-256 del polígono aprobado. Si el polígono cambia, la aprobación deja de valer y hay que renovarla. Las geometrías y sus huellas no se reescriben.
- Parcelas compartidas: los totales territoriales cuentan cada parcela una sola vez (`area_without_shared_parcels_ha`), no la suma de las cooperativas.
- SQL: `engine/sql/069_territorial_scope_approval.sql`, cargado por `ftw_coordinate_registry.populate`. Pruebas: `tests/test_scope_approval.py`.

## Consumo de los maestros
- Ningún programa ni página fija un territorio, una coordenada o una superficie: `engine/master_aoi.py` entrega el área a las comprobaciones y `shared/master-geometry.mjs` a las páginas, con verificación de la huella SHA-256.
- `shared/cooperative-context.mjs` es la única versión del selector territorial. Los demás repositorios guardan una copia idéntica; `shared/sync_adapter.py` la actualiza y la comprueba.
- La serie mensual de biomasa y CO₂ almacenado la calcula DeltaX-EarthEngine (`site/territorial-stock/`). Si la geometría del maestro cambia, las páginas la muestran como pendiente de recalcular.
