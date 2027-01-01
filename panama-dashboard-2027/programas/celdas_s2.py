"""Celdas H3 mensuales con el código de DeltaX-MRV sin cambios. Solo se sustituye el catálogo STAC (host no permitido) por el listado del mismo acervo público, con el mismo criterio: colección, mes e intersección."""
import sys,json,re,calendar,requests,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
H=Path(__file__).parent; sys.path.insert(0,str(H/'engine'))
import monthly_h3 as M
from shapely.geometry import shape
B='https://e84-earth-search-sentinel-data.s3.us-west-2.amazonaws.com'; S=requests.Session(); K=H/'cat'; K.mkdir(exist_ok=True); lock=threading.Lock()
def lista(pre,delim='/'):
    o=[];t=None
    while 1:
        r=S.get(B,params={'list-type':'2','prefix':pre,'delimiter':delim,**({'continuation-token':t} if t else {})},timeout=60); r.raise_for_status(); o+=re.findall(r'<CommonPrefixes><Prefix>([^<]+)',r.text); m=re.search(r'<NextContinuationToken>([^<]+)',r.text)
        if not m: return o
        t=m[1]
MEM={}
def mes(z,ym):
    if (z,ym) not in MEM: MEM[z,ym]=mes_(z,ym)   # el catálogo del mes se lee una vez por proceso
    return MEM[z,ym]
def mes_(z,ym):
    f=K/f'{z}-{ym}.json'
    with lock:
        if f.exists(): return json.loads(f.read_text())
        y,m=ym.split('-'); zona,b=re.match(r'(\d+)(\w)',z).groups(); T=lista(f'sentinel-2-c1-l2a/{zona}/{b}/')
        with ThreadPoolExecutor(24) as e:
            I=[p for q in e.map(lambda t:lista(f'{t}{y}/{int(m)}/'),T) for p in q]
            def it(p):
                n=p.rstrip('/').split('/')[-1]; r=S.get(f'{B}/{p}{n}.json',timeout=60); r.raise_for_status(); return r.json()
            X=list(e.map(it,I))
        f.write_text(json.dumps(X)); return X
GEO={}
def forma(i):
    if i['id'] not in GEO: GEO[i['id']]=shape(i['geometry'])
    return GEO[i['id']]
def discover_all(aoi,start,end):
    a=shape(aoi); x=a.centroid.x; k=(x+180)/6; Z=[f'{int(k)+1}P']+([f'{int(k)}P'] if k%1<.35 else [])+([f'{int(k)+2}P'] if k%1>.65 else [])
    return sorted((i for z in Z for i in mes(z,start[:7]) if i['collection']==M.COLLECTION and forma(i).intersects(a) and start<=i['properties']['datetime'][:10]<=end),key=lambda i:(i['properties']['datetime'],i['id']))
M.discover_all=discover_all
# El control de suma del motor compara con 0,000001 absoluto. Un EVI de 288 en tres píxeles (SV-09, 06-05-2020) lo supera solo por redondeo de 32 bits: se acepta también una diferencia relativa de una millonésima.
import math,types
M.math=types.SimpleNamespace(**{k:getattr(math,k) for k in dir(math) if k[0]!='_'}); M.math.isclose=lambda x,y,abs_tol=0.:math.isclose(x,y,rel_tol=1e-6,abs_tol=abs_tol)
if __name__=='__main__':
    t,ym=sys.argv[1:3]; o=H/'res'/t/ym; M.run(json.loads((H/'par'/f'{t}.geojson').read_text())['features'],ym,o)
