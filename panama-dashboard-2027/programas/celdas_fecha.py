"""Registro nativo para el paquete: seis índices por celda H3 y por imagen, sin agregar por mes. Uso: celdas_fecha.py <caché de observaciones_s2.py> <carpeta de salida>
Cada fila es una celda en una escena. NDVI, EVI y SAVI a 10 m; NDRE, NDMI y NBR a 20 m. estado: con_dato (≥70 % y ≥5 píxeles), parcial, sin_vista (cero píxeles claros), no_valido (radiometría fuera de rango)."""
import gzip,io,json,pickle,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
E=('con_dato','parcial','sin_vista','no_valido')
def uno(a):
    o,d,t=a; s=io.StringIO(); s.write('celda_h3,escena,fecha_hora_utc,estado,pixeles_claros_10m,pixeles_10m,NDVI,EVI,SAVI,NDRE,NDMI,NBR\n'); n=0; c=[0]*4
    for f in sorted(Path(o).glob(f'{t}-20*.pkl')):
        S,C,_,_=pickle.loads(f.read_bytes())
        for (e,h),v in sorted(C.items(),key=lambda q:(S[q[0][0]],q[0])):
            ok=lambda z:z[1]>=5 and z[1]/z[2]>=.7 and not z[3]; x=v[0]; st=3 if x[3] else 0 if ok(x) else 1 if x[1] else 2; c[st]+=1; n+=1
            s.write(f"{h},{e},{S[e][:19]},{E[st]},{x[1]},{x[2]},"+','.join(f'{z[0]/z[1]:.4f}' if z[2] and ok(z) else '' for z in v)+'\n')
    L=s.getvalue().splitlines(True); G={'':L}; z=lambda l:gzip.compress(''.join(l).encode(),9,mtime=0); B={'':z(L)}
    if len(B[''])>6_000_000:   # por años cuando no cabe en un archivo de Drive; por semestres si aún es grande
        G={}
        for l in L[1:]: y=l.split(',')[2]; G.setdefault(f"_{y[:4]}_{'1' if y[5:7]<'07' else '2'}",[L[0]]).append(l)
        for y in sorted({k[:5] for k in G}):
            j=[l for k in sorted(G) if k[:5]==y for l in G[k][1:]]; b=z([L[0],*j])
            if len(b)<=6_000_000: G={k:v for k,v in G.items() if k[:5]!=y}|{y:[L[0],*j]}
        B={k:z(v) for k,v in G.items()}
    assert sum(len(v)-1 for v in G.values())==n
    for k,b in B.items(): (Path(d)/f'celdas_por_imagen_{t}{k}.csv.gz').write_bytes(b)
    return t,n,sum(map(len,B.values())),c
if __name__=='__main__':
    o,d=sys.argv[1:3]; Path(d).mkdir(parents=True,exist_ok=True); T=sorted({f.stem.rsplit('-',2)[0] for f in Path(o).glob('*.pkl')})
    with ProcessPoolExecutor(3) as e: R=list(e.map(uno,[(o,d,t) for t in T]))
    print(sum(r[1] for r in R),'filas',sum(r[2] for r in R),'bytes',[sum(r[3][k] for r in R) for k in range(4)],dict(zip(E,range(4)))); print({r[0]:(r[1],r[2]) for r in R})
