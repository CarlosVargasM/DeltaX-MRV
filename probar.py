"""Prueba sin red: catálogo con la imagen del borde, una ya guardada y las pendientes. Uso: probar.py <engine>"""
import sys,json,io,tarfile,tempfile,re; from pathlib import Path; import numpy as np; from rasterio.io import MemoryFile; from rasterio.transform import from_origin
E=sys.argv[1]; sys.path[:0]=[E,str(Path(__file__).parent)]; import task7_cdse_extract as X, task7_policy as T, recuperar as R
L=json.loads((Path(__file__).parent/'imagenes.json').read_text())['SV-15']; ids=L['2026-03']; extra=['S2B_MSIL2A_20260314T161939_N0512_R040_T16PBA_20260314T214405.SAFE','S2B_MSIL2A_20260301T161939_N0512_R040_T16PBA_20260301T214405.SAFE']; pedidas=[]
def cat(a,geo,*r): return [dict(id=i,properties=dict(datetime=f'{i[11:15]}-{i[15:17]}-{i[17:19]}T16:{n:02d}:33.966Z'),geometry=geo) for n,i in enumerate(ids+extra)]
def resp(acc,pay,p):
    i=json.loads(re.search(r'PRODUCT|indexOf\("/" \+ (".*?") \+ "\.SAFE',pay['evalscript']).group(1))+'.SAFE'; pedidas.append(i); o=pay['output']; w,h=o['width'],o['height']; x0,y0,x1,y1=pay['input']['bounds']['bbox']; res=round((x1-x0)/w)
    b=json.loads(pay['evalscript'].split('bands:')[1].split(']')[0]+']')[:-2]; g=np.random.default_rng(1); a=(g.integers(100,5000,(len(b)+2,h,w))/1e4).astype('float32'); a[-2]=4; a[-1]=1; d=pay['input']['data'][0]['dataFilter']['timeRange']['from']
    with MemoryFile() as m:
        with m.open(driver='GTiff',width=w,height=h,count=len(a),dtype='float32',crs='EPSG:'+pay['input']['bounds']['properties']['crs'].split('/')[-1],transform=from_origin(x0,y1,res,res)) as z: z.write(a)
        t=m.read()
    u=dict(tiles=[dict(date=d,dataPath=f'creo://x/{i}/G')],candidates=[]); q=io.BytesIO()
    with tarfile.open(fileobj=q,mode='w') as z:
        for nm,c in(('default.tif',t),('userdata.json',json.dumps(u).encode())): k=tarfile.TarInfo(nm); k.size=len(c); z.addfile(k,io.BytesIO(c))
    return q.getvalue()
X.catalog,X.process_response,X.token=cat,resp,lambda p:'x'
with tempfile.TemporaryDirectory() as d:
    c=R.main(E,'SV-15',d+'/o'); s=json.loads(Path(d+'/o/resumen.json').read_text()); assert c==0 and s['imagenes']==14 and not s['faltan']; assert set(pedidas)==set(ids) and len(pedidas)==28
    z=np.load(d+'/o/pixeles_SV-15.npz'); r=json.loads(Path(d+'/o/informes.json').read_text())['2026-03']['acquisitions'][0]; p=r['catalog_product']; v=z[f'{p}|10|B02,B04,B08']/1e4; nd=(v[:,2]-v[:,1])/(v[:,2]+v[:,1]); nd=nd[nd>=0]; assert abs(nd.mean()-r['indicators']['NDVI']['mean'])<1e-5,(nd.mean(),r['indicators']['NDVI']['mean'])
print('5/5: 14 imágenes pedidas, ninguna de más, sin la del borde; la copia compacta reproduce el NDVI')
