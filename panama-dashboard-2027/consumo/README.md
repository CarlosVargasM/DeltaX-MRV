# Cómo leer estos datos

`catalogo.json` da la ruta fija de cada archivo de las ocho ramas, con su SHA-256. `leer.py` los descarga, comprueba la huella y los entrega en el formato de cada motor. Solo usa la biblioteca estándar de Python.

```
python leer.py lista
python leer.py indice SV-07 NDVI
python leer.py serie SV-07 PRECTOTCORR
python leer.py rio SV-05 2026-06-01 2026-08-29
```

Los motores leen la rama `main` de cada repositorio. Estos datos están en la rama `panama-historia-satelital-2020-2026`: un motor los recibe si se le da la ruta del catálogo. Para que una tarea programada los tome sola, la rama debe unirse a `main`.

| Archivo | Quién lo lee |
|---|---|
| `datos/absorcion_diaria.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/teselas_s2.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_revision.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_alcance.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_efecto.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_revision.csv` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_observaciones_fuera_de_rango.csv` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_revision_pixeles.csv` | El tablero, con modelos/desde_github.py del paquete |
| `datos/evi_revision.md` | El tablero, con modelos/desde_github.py del paquete |
| `datos/integridad_historica.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/integridad_fuente.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/integridad_historica_archivos.csv` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/PA-ANCON-01.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/PA-BIOMUSEO-01.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/PA-PNM-01.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-01.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-02.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-03.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-04.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-05.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-06.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-07.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-08.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-09.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-10.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-11.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-12.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-13.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-14.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-15.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-16.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-17.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-18.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-19.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-20.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-21.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-22.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-23.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-24.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/SV-25.npz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/pixeles_10m/indice.json` | El tablero, con modelos/desde_github.py del paquete |
| `datos/imagenes_por_fecha.csv` | El tablero, con modelos/desde_github.py del paquete |
| `datos/celdas_historicas.csv.gz` | El tablero, con modelos/desde_github.py del paquete |
| `datos/estados_de_dato.md` | El tablero, con modelos/desde_github.py del paquete |
| `consumo/indices_mensuales.csv` | DeltaX-AI integrations/series_sources.py y models/forecasting/run.py |
| `consumo/history/<territorio>.json` | DeltaX-MRV shared/history.mjs, loadHistory y monthSeries |
| `datos/por_imagen/*.csv.gz` | Consulta directa por celda e imagen |
