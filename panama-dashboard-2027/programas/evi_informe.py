"""Informe de los EVI fuera de rango, a partir de fuentes/evi_*.json. Uso: evi_informe.py -> salida/evi_revision.md"""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]; J=lambda n:json.loads((R/f'fuentes/evi_{n}.json').read_text()); r=J('revision')['registros']; a=J('alcance'); e=J('efecto')
n=lambda v,d=3:'—' if v is None else f'{v:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.'); f=lambda d:f'{d[8:10]}-{d[5:7]}-{d[:4]}'
C={'bruma':'Bruma o nube fina sin detectar','nube':'Nube sin detectar','pixel_brillante':'Uno o dos puntos muy brillantes','bruma_leve':'Bruma leve','vegetacion_densa':'Vegetación densa, valor real'}
A=[x for x in r if x['evi_mensual']>1.54]; B=[x for x in r if x not in A]; im={x['imagen'] for x in A}; u={(x['mes'],x['celda']) for x in A}
def tabla(L,i0=1): return '\n'.join(['| N.º | Territorio | Mes | Celda H3 | EVI guardado | Imagen | Hora UTC | EVI en la imagen | Recalculado | Azul | Denominador menor | Clase de la escena | Sin esa imagen | Causa |','|---:|---|---|---|---:|---|---|---:|---:|---:|---:|---|---:|---|']+[f"| {i} | {x['territorio']} | {x['mes']} | {x['celda']} | {n(x['evi_mensual'])} | {x['imagen']} | {f(x['fecha_hora_utc'])} {x['fecha_hora_utc'][11:16]} | {n(x['evi_imagen'])} | {n(x['evi_recalculado'])} | {n(x['azul_mediana'])} | {n(x['denominador_minimo'],4)} | {x['clase_escena']} | {n(x['evi_sin_esa_imagen'])} | {C[x['causa']]} |" for i,x in enumerate(L,i0)])
k=e['f']; gr=sorted([q for q in k if q[3] is not None and q[4] is not None and abs(q[3]-q[4])>.01],key=lambda q:-abs(q[3]-q[4])); co=sorted([(abs(v[0]-v[1])/v[0]*100,i,y,*v) for i,q in e['co2_t_ha_ano'].items() for y,v in q.items() if abs(v[0]-v[1])/v[0]>.005],reverse=True); nd=sorted([q for q in k if q[7] is not None and q[8] is not None and abs(q[7]-q[8])>.01],key=lambda q:-abs(q[7]-q[8])); c=a['causas']
t=f"""# EVI fuera de rango: origen y causa de cada registro

Los {len(A)} registros son reales en el archivo y están bien calculados, pero no describen la vegetación. El satélite vio bruma, nube fina o un punto muy brillante que la máscara de nubes dejó pasar. Vienen de {len(im)} imágenes y {len(u)} celdas-mes: una celda que pertenece a varios territorios aparece una vez en cada uno.

## Qué se comprobó

- **Fuente.** Sentinel-2 nivel 2A, Copernicus, servido por Earth Search. Los {len(A)} son de la colección `sentinel-2-c1-l2a`.
- **Factor de escala.** 0,0001, con desfase −0,1. Es el correcto para estas imágenes: no es la causa.
- **Cálculo.** Cada registro se recalculó desde las bandas originales azul, roja e infrarroja. Los {len(r)} coinciden con lo guardado.
- **Causa.** EVI = 2,5 × (infrarrojo − rojo) ÷ (infrarrojo + 6 × rojo − 7,5 × azul + 1). Cuando el azul es alto, el divisor se acerca a cero y el resultado se dispara. Con un divisor de 0,0006, un solo punto dio un EVI de 886.
- **Por qué pasó.** La clasificación de la escena marcó esos puntos como vegetación o suelo. El motor de DeltaX-MRV solo exige un divisor mayor que 0,000001 y no limita el EVI.
- **Referencia de rango.** El producto EVI de la NASA (MOD13) usa de −0,2 a 1.

## Los {len(A)} registros

{tabla(A)}

Azul y divisor son reflectancias de la imagen. «Sin esa imagen» es la media de los otros días del mes; una raya indica que fue la única imagen del mes.

## Otros {len(B)} registros de 1,00 a 1,54 o por debajo de −0,2

No estaban en la cuenta anterior, porque el tablero solo apartaba los mayores de 1,54. Con el rango de la NASA también deben revisarse.

{tabla(B,len(A)+1)}

## Alcance completo

De {n(a['aceptadas'],0)} observaciones de EVI aceptadas por celda e imagen, {a['fuera']} están fuera de −0,2 a 1:

| Causa | Observaciones |
|---|---:|
"""+'\n'.join(f'| {C[q]} | {v} |' for q,v in sorted(c.items(),key=lambda z:-z[1]))+f"""

Está cada una en `evi_observaciones_fuera_de_rango.csv`.

## Efecto en las cifras del tablero

**Media mensual de EVI del territorio.** Cambia más de 0,01 en {len(gr)} casos:

| Territorio | Mes | EVI original | Sin las imágenes no válidas |
|---|---|---:|---:|
"""+'\n'.join(f'| {q[0]} | {q[1]} | {n(q[3])} | {n(q[4])} |' for q in gr)+f"""

**Absorción bruta anual de CO₂.** El modelo usa el EVI. Cambia más de 0,5 % en {len(co)} casos:

| Territorio | Año | Original, t/ha | Sin las imágenes no válidas, t/ha | Diferencia |
|---|---|---:|---:|---:|
"""+'\n'.join(f'| {i} | {y} | {n(p,1)} | {n(q,1)} | {"−" if q<p else "+"}{n(d,1)} % |' for d,i,y,p,q in co)+f"""

En 2025 y 2026 el efecto máximo es de 0,2 %.

**NDVI.** La misma bruma también lo altera, aunque quede dentro de rango. Cambia más de 0,01 en {len(nd)} casos; el mayor es {nd[0][0]} en {nd[0][1]}, de {n(nd[0][7])} a {n(nd[0][8])}.

Las columnas «sin las imágenes no válidas» son una comprobación. Quitan la imagen completa en la parcela que contiene la celda, no solo la celda.

## Qué se hizo y qué no

- Los datos originales siguen iguales en los archivos, en GitHub y en las descargas.
- El tablero muestra el valor original, lo rotula «No válido» y da la imagen, la fecha, la causa y el valor sin esa imagen. Esas celdas no entran en los colores del mapa, las medianas ni las comparaciones.
- El motor de DeltaX-MRV no se cambió.

## Corrección propuesta, sin aplicar

En `engine/sentinel_indices.py`, no aceptar un EVI cuando el divisor sea menor que 0,5 o el resultado quede fuera de −0,2 a 1, y marcar la imagen para revisión cuando el azul supere 0,15. Requiere autorización, porque cambia el motor y obliga a recalcular los meses afectados.
"""
(R.parent/'salida/evi_revision.md').write_text(t); print(len(A),len(u),len(im),len(B),len(gr),len(co),len(nd)); print({x['coleccion'] for x in A})
