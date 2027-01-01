"""Seis índices por celda H3 y mes, en un solo CSV para el paquete: meses recuperados más los 13 que ya trae el tablero. Uso: python3 modelos/celdas_csv.py"""
import csv,gzip,io,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]; J=lambda p:json.loads(p.read_text()); C=json.loads(gzip.decompress((R/'fuentes/celdas_hist.json.gz').read_bytes())); M=J(R/'fuentes/celdas_meses.json'); D=J(R/'fuentes/datos_publico.json'); X=J(R/'fuentes/x.json'); K=C['indices']; assert K==M['indices']; n=0; s=io.StringIO(); w=csv.writer(s,lineterminator='\n'); w.writerow(['territorio','celda_h3','mes',*K])
for t,c in C['celdas'].items():
    F={m:[[None if v[k][i] is None else v[k][i]/1000 for k in range(6)] for i in range(len(c))] for m,v in C['t'][t].items()}|M['t'][t]; q=D['panal'][t]; e=X['hist'][t]['c']; F[q['mes']]=[[z[1][0],y[0],y[1],z[3][0],z[2][0],y[2]] for z,y in zip(q['celdas'],e)]
    for m in sorted(F):
        for i,h in enumerate(c): w.writerow([t,h,m,*('' if v is None else round(v,3) for v in F[m][i][:6])]); n+=1
(R.parent/'salida/celdas_historicas.csv.gz').write_bytes(gzip.compress(s.getvalue().encode(),9,mtime=0)); print(n,'filas',(R.parent/'salida/celdas_historicas.csv.gz').stat().st_size)
