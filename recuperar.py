"""Recupera las imágenes de imagenes.json con el motor existente de DeltaX-MRV, sin modificarlo.
El motor recibe del catálogo solo esas imágenes y pide a Copernicus únicamente el círculo de la cooperativa. Escribe en una base nueva.
Uso: recuperar.py <carpeta engine> <cooperativa> <salida>"""
import sys,json,time,sqlite3,hashlib,contextlib,io
from pathlib import Path
import numpy as np
def main(engine,coop,out):
    sys.path.insert(0,str(engine)); import task7_cdse_extract as X
    out=Path(out); out.mkdir(parents=True,exist_ok=True); db=out/f'recuperacion_{coop}.sqlite'; assert not db.exists()
    lista=json.loads((Path(__file__).parent/'imagenes.json').read_text())[coop]; original=X.catalog; rep={}; quiero=set()
    X.catalog=lambda *a,**k:[i for i in original(*a,**k) if i['id'] in quiero]
    for mes,ids in lista.items():
        quiero=set(ids)
        for intento in range(3):
            sys.argv=['x','--db',str(db),'--cooperative',coop,'--month',mes,'--out',str(out/mes)]
            with contextlib.redirect_stdout(io.StringIO()): X.main()
            r=json.loads((out/mes/'extraction.json').read_text()); e=r.get('error','')
            if r['status']=='numeric_pixels_stored' or 'provenance mismatch' in e or any('HTTP '+c in e for c in('401','402','403','429')): break
            time.sleep(20*(intento+1))
        rep[mes]=r; hay={m['catalog_product'] for m in r.get('acquisitions') or []}
        print(mes,r['status'],len(hay),'de',len(ids),r.get('stored_pixels'),e[:900],flush=True)
        if any('HTTP '+c in e for c in('401','402','403','429')): print('Límite o acceso del proveedor: me detengo'); break
    (out/'informes.json').write_text(json.dumps(rep,ensure_ascii=False)); falta={m:sorted(set(i)-{x['catalog_product'] for x in (rep.get(m) or {}).get('acquisitions') or []}) for m,i in lista.items()}; falta={m:v for m,v in falta.items() if v}
    # Copia compacta y exacta: reflectancia ×10.000 por imagen; la rejilla se guarda una vez por resolución y recuadro
    with sqlite3.connect(db) as c:
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; q={}; n=0
        for p,f,res in c.execute('SELECT DISTINCT product_id,observed_at,resolution_m FROM task7_pixels ORDER BY 2,1,3').fetchall():
            F=c.execute('SELECT lat,lon,scl,data_mask,area_ha,bands_json FROM task7_pixels WHERE cooperative_id=? AND product_id=? AND resolution_m=? ORDER BY lat DESC,lon',(coop,p,res)).fetchall(); n+=len(F); t=p.split('_')[5]; b=[json.loads(x[5]) for x in F]; k=sorted(b[0])
            g=np.array([[x[0],x[1],x[4]] for x in F]); G=f'rejilla|{t}|{res}'
            if G in q: assert np.array_equal(q[G],g),G
            else: q[G]=g
            v=np.array([[np.nan if y[a] is None else y[a] for a in k] for y in b],float); d=np.where(np.isnan(v),65535,np.rint(v*1e4)); assert np.nanmax(np.abs(v-d/1e4)*(~np.isnan(v)))<2e-5 and d.min()>=0
            q[f'{p}|{res}|'+','.join(k)]=d.astype('uint16'); q[f'{p}|{res}|SCL']=np.array([[x[2],x[3]] for x in F],'uint8')
        np.savez_compressed(out/f'pixeles_{coop}.npz',**q)
    s=dict(cooperativa=coop,imagenes=sum(len({x['catalog_product'] for x in r.get('acquisitions') or []}) for r in rep.values()),esperadas=sum(map(len,lista.values())),filas=n,faltan=falta,sha256_base=hashlib.sha256(db.read_bytes()).hexdigest(),bytes_base=db.stat().st_size,sha256_pixeles=hashlib.sha256((out/f'pixeles_{coop}.npz').read_bytes()).hexdigest())
    (out/'resumen.json').write_text(json.dumps(s,ensure_ascii=False,indent=1)); print(json.dumps(s,ensure_ascii=False)); return 1 if falta else 0
if __name__=='__main__': sys.exit(main(*sys.argv[1:4]))
