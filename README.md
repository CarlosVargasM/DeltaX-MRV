# Respaldo permanente de las bases SQL recuperadas

Copia las dos bases de la [recuperación de Marías 93 y El Sunza](https://github.com/CarlosVargasM/DeltaX-MRV/actions/runs/53206091671) desde los artefactos, que vencen el 1 de abril de 2027, a la versión `mrv-circulos-recuperacion-2027-01`, que no vence.

No cambia ninguna base, motor, maestro ni versión anterior. Esta rama no se fusiona. Para restaurar, desde `main`:

`python deploy/restore_recovered_sql.py --tag mrv-circulos-recuperacion-2027-01 --dest <carpeta>`
