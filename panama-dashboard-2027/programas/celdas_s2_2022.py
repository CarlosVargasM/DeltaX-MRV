"""Enero a noviembre de 2022: la colección sentinel-2-c1-l2a pública no trae esas escenas. Se leen de la colección pública anterior, sentinel-2-l2a (sentinel-cogs), con el mismo motor de DeltaX-MRV sin cambios.
En esa colección el desfase radiométrico ya está aplicado cuando earthsearch:boa_offset_applied es verdadero: el desfase de la lectura pasa a cero. Uso: celdas0.py <territorio> <AAAA-MM> [carpeta]"""
import celdas_s2 as C,sys,re,json
from concurrent.futures import ThreadPoolExecutor
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com'; M=C.M; TE=json.loads((__import__('pathlib').Path(__file__).resolve().parents[1]/'fuentes/teselas_s2.json').read_text())
def lista(pre):
    r=C.S.get(B,params={'list-type':'2','prefix':pre,'delimiter':'/'},timeout=60); r.raise_for_status(); assert '<IsTruncated>true' not in r.text; return re.findall(r'<CommonPrefixes><Prefix>([^<]+)',r.text)
def escena(p):
    f=C.K/('v0-'+p.rstrip('/').split('/')[-1]+'.json')
    if f.exists(): i=json.loads(f.read_text())
    else:
        r=C.S.get(f"{B}/{p}{p.rstrip('/').split('/')[-1]}.json",timeout=60); r.raise_for_status(); i=r.json(); f.write_text(r.text)
    b=float(i['properties']['s2:processing_baseline']); des=0. if i['properties'].get('earthsearch:boa_offset_applied') or b<4 else -.1
    for k,a in i['assets'].items():
        for q in a.get('raster:bands',[]):
            if q.get('offset') is not None: q['offset']=des
    i['collection']=M.COLLECTION; return i
MEM={}
def busca(aoi,start,end):
    a=C.shape(aoi); y,m=start[:7].split('-')
    if start not in MEM: MEM[start]=todas(y,m)   # las escenas del mes se leen una vez por proceso
    X=MEM[start]
    return sorted((i for i in X if C.shape(i['geometry']).intersects(a) and start<=i['properties']['datetime'][:10]<=end),key=lambda i:(i['properties']['datetime'],i['id']))
def todas(y,m):
    P=[p for t in TE[sys.argv[1]] for p in lista(f'sentinel-s2-l2a-cogs/{int(t[:2])}/{t[2]}/{t[3:]}/{y}/{int(m)}/')]
    with ThreadPoolExecutor(8) as e: return list(e.map(escena,P))
M.discover_all=busca
if __name__=='__main__':
    t,ym=sys.argv[1:3]; M.run(json.loads((C.H/'par'/f'{t}.geojson').read_text())['features'],ym,C.H/(sys.argv[3] if len(sys.argv)>3 else 'res0')/t/ym)
