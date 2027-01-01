"""Brecha 10: SoilGrids 2.0 dentro de las parcelas de los territorios sin valor en su punto de referencia.
Brecha 51: especies registradas en GBIF alrededor de cada territorio.
F15: flete y seguro del café salvadoreño hasta Estados Unidos (UN Comtrade).
uso: python suelo_y_especies.py suelo ID,ID|especies|flete
A GBIF solo se envían cuadros amplios redondeados a 0,1° (0,01° en los parques, que son públicos). Nunca nombres ni parcelas.
Los contornos de parcelas no salen de este equipo: el suelo se lee por ventanas de un archivo público."""
import sys,json,math,time,datetime,hashlib,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parent; V=R.parent; G=R/'parcelas_monitoreo'
HOY=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
def caja(i):
    P=[]
    def rec(c):
        if isinstance(c[0],(int,float)): P.append(c[:2])
        else: [rec(q) for q in c]
    for f in json.loads((G/f'{i}.geojson').read_text())['features']: rec(f['geometry']['coordinates'])
    x,y=zip(*P); return min(x),min(y),max(x),max(y)
IDS=sorted(p.stem for p in G.glob('*.geojson'))

def suelo():
    import rasterio,numpy as np
    from rasterio.warp import transform_geom
    from rasterio.features import geometry_mask
    from rasterio.windows import Window
    PR={'phh2o':10,'soc':10,'bdod':100,'sand':10,'silt':10,'clay':10,'cec':10}; DE=['0-5','5-15','15-30','30-60','60-100','100-200']; ES=['mean','Q0.05','Q0.95']
    sin=sys.argv[2].split(',')
    # Cada capa tiene su propio reparto de mosaicos: se baja su índice y se abren solo los mosaicos que tocan las parcelas.
    import re
    from rasterio.features import bounds as bo
    U='https://files.isric.org/soilgrids/latest/data/'; C=re.compile(r'<SourceFilename[^>]*>\./[^/]+/([^<]+)<.*?<DstRect xOff="([\d.]+)" yOff="([\d.]+)" xSize="([\d.]+)" ySize="([\d.]+)"',re.S)
    def indice(p,l):
        for k in range(4):
            try: x=urllib.request.urlopen(U+f'{p}/{l}.vrt',timeout=60).read().decode(); break
            except Exception:
                if k==3: raise
                time.sleep(2**k)
        return x,[(n,*(int(float(v)) for v in q)) for n,*q in C.findall(x)]
    x0,_=indice('phh2o','phh2o_0-5cm_mean')
    import html; crs=html.unescape(re.search(r'<SRS[^>]*>(.*?)</SRS>',x0,re.S).group(1)); Z={}
    for i in sin:
        gs=[transform_geom('EPSG:4326',crs,f['geometry']) for f in json.loads((G/f'{i}.geojson').read_text())['features']]; q=[bo(g) for g in gs]; Z[i]=(gs,min(z[0] for z in q),min(z[1] for z in q),max(z[2] for z in q),max(z[3] for z in q))
    def zona(i,gt):
        gs,x0,y0,x1,y1=Z[i]; c0,c1=math.floor((x0-gt[0])/gt[1]),math.ceil((x1-gt[0])/gt[1]); r0,r1=math.floor((y1-gt[3])/gt[5]),math.ceil((y0-gt[3])/gt[5])
        return c0,r0,c1,r1,geometry_mask(gs,(r1-r0,c1-c0),rasterio.transform.Affine(gt[1],0,gt[0]+c0*gt[1],0,gt[5],gt[3]+r0*gt[5]),all_touched=True,invert=True)
    def leer(job):
        p,d,e=job; l=f'{p}_{d}cm_{e}'; x,T0=indice(p,l); g=[float(q) for q in re.search(r'<GeoTransform>(.*?)<',x).group(1).split(',')]; out={}
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',GDAL_HTTP_MAX_RETRY=4,GDAL_HTTP_RETRY_DELAY=1):
            for i in Z:
                c0,r0,c1,r1,m=zona(i,g)
                a=np.full((r1-r0,c1-c0),np.nan)
                for n,x,y,w,h in T0:
                    X0,X1,Y0,Y1=max(x,c0),min(x+w,c1),max(y,r0),min(y+h,r1)
                    if X0>=X1 or Y0>=Y1: continue
                    with rasterio.open(f'/vsicurl/{U}{p}/{l}/{n}') as r: assert r.shape==(h,w),(l,n); v=r.read(1,window=Window(X0-x,Y0-y,X1-X0,Y1-Y0)).astype(float); v[(v==r.nodata)|(v<=-32768)]=np.nan
                    a[Y0-r0:Y1-r0,X0-c0:X1-c0]=v
                if p=='phh2o': a[a==0]=np.nan
                v=a[m]; ok=v[~np.isnan(v)]; out[i]=(None if not len(ok) else round(float(ok.mean())/PR[p],4),int(len(ok)),int(m.sum()))
        return job,out
    J=[(p,d,e) for p in PR for d in DE for e in ES]
    with ThreadPoolExecutor(8) as ex: L=dict(ex.map(leer,J))
    T={i:{'v':{p:[[L[(p,d,e)][i][0] for e in ES] for d in DE] for p in PR},'celdas_validas':L[('phh2o','0-5','mean')][i][1],'celdas':L[('phh2o','0-5','mean')][i][2]} for i in sin}
    s={'fuente':'ISRIC SoilGrids 2.0','url':'https://files.isric.org/soilgrids/latest/data/','doi':'10.5194/soil-7-217-2021','licencia':'CC BY 4.0','consulta':HOY,'metodo':'media de las celdas de 250 m con valor que tocan las parcelas del territorio','territorios':T}
    (V/'fuentes/suelo_parcelas.json').write_text(json.dumps(s,ensure_ascii=False,indent=1))
    for i in sin: print(i,T[i]['celdas_validas'],T[i]['celdas'],T[i]['v']['phh2o'][0],T[i]['v']['soc'][0])

def pide(q):
    u='https://api.gbif.org/v1/'+q
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'python-urllib'}),timeout=40) as r: return json.load(r)
        except Exception as e:
            if k==4: raise
            time.sleep(2**k)
def especies(LI=('CC0_1_0','CC_BY_4_0'),previo=None):
    from shapely.geometry import shape,Point
    from shapely.ops import transform,unary_union
    from shapely.prepared import prep
    CAT=('CR','EN','VU')
    def uno(i):
        km=1 if i.startswith('PA') else 5; a=caja(i); f=100 if km==1 else 10; g=km/111*1.05
        w=(math.floor((a[0]-g)*f)/f,math.floor((a[1]-g)*f)/f,math.ceil((a[2]+g)*f)/f,math.ceil((a[3]+g)*f)/f); c=math.cos(math.radians((a[1]+a[3])/2)); q=lambda x,y,z=None:(x*111.32*c,y*110.6)
        S=[shape(z['geometry']) for z in json.loads((G/f'{i}.geojson').read_text())['features']]
        zona=prep(unary_union([transform(q,s if s.is_valid else s.buffer(0)).buffer(km) for s in S]))
        base=[('hasCoordinate','true'),('hasGeospatialIssue','false'),('occurrenceStatus','PRESENT'),('decimalLongitude',f'{w[0]:.2f},{w[2]:.2f}'),('decimalLatitude',f'{w[1]:.2f},{w[3]:.2f}'),('coordinateUncertaintyInMeters',f'0,{km*1000}'),*(('license',l) for l in LI)]+[('basisOfRecord',b) for b in('HUMAN_OBSERVATION','PRESERVED_SPECIMEN','MACHINE_OBSERVATION','OBSERVATION','MATERIAL_SAMPLE')]
        L=[];o=0
        while 1:
            d=pide('occurrence/search?'+urllib.parse.urlencode(base+[('limit',300),('offset',o)])); L+=d['results']; o+=300
            if d['endOfRecords']: break
        assert len(L)==d['count'],(i,len(L),d['count'])
        L=[r for r in L if r.get('speciesKey') and zona.contains(Point(*q(r['decimalLongitude'],r['decimalLatitude'])))]
        sp={}
        for r in L:
            e=sp.setdefault(str(r['speciesKey']),[r['species'],r.get('kingdom'),r.get('class'),0,0,r.get('iucnRedListCategory')]); e[3]+=1; e[4]=max(e[4],r.get('year') or 0)
        return i,{'km':km,'registros':len(L),'en_cuadro':o and d['count'],'especies':sp,'desde':min([r['year'] for r in L if r.get('year')],default=None),'hasta':max([r['year'] for r in L if r.get('year')],default=None),'no_comercial':sum('by-nc' in (r.get('license') or '').lower() for r in L),'conjuntos':sorted({r['datasetKey'] for r in L})}
    with ThreadPoolExecutor(6) as ex: T=dict(ex.map(uno,IDS))
    if previo:   # las licencias son conjuntos disjuntos: los registros se suman sin repetirse
        for i,n in T.items():
            t=previo['territorios'][i]; t['no_comercial']=n['registros']; t['registros']+=n['registros']; t['en_cuadro']+=n['en_cuadro']; t['conjuntos']=sorted({*t['conjuntos'],*n['conjuntos']})
            for k,e in n['especies'].items():
                if k in t['especies']: t['especies'][k][3]+=e[3]; t['especies'][k][4]=max(t['especies'][k][4],e[4])
                else: t['especies'][k]=e
            for c,f in(('desde',min),('hasta',max)): q=[v for v in(t[c],n[c]) if v]; t[c]=f(q) if q else None
        T=previo['territorios']
    K={k for t in T.values() for k in t['especies']}; DS={d for t in T.values() for d in t['conjuntos']}
    def nom(k):
        v=pide(f'species/{k}/vernacularNames?limit=300')['results']; g=lambda l:next((q['vernacularName'] for q in v if q.get('language')==l),None)
        return k,[g('spa'),g('eng')]
    with ThreadPoolExecutor(24) as ex: N=dict(ex.map(nom,sorted(K))); D=dict(ex.map(lambda k:(k,(lambda q:[q.get('title'),q.get('doi'),q.get('license')])(pide(f'dataset/{k}'))),sorted(DS)))
    s={'fuente':'GBIF, registros de presencia','url':'https://api.gbif.org/v1/occurrence/search','licencia':'registros CC0, CC BY 4.0 y CC BY-NC 4.0; estos últimos, solo para uso no comercial: investigación, pilotos y demostraciones','consulta':HOY,'metodo':'especies distintas registradas a menos de 5 km de las parcelas (1 km en los parques), con precisión igual o mejor que esa distancia. No es un censo.','nombres':N,'conjuntos':D,'territorios':T}
    (V/'fuentes/especies_gbif.json').write_text(json.dumps(s,ensure_ascii=False))
    for i,t in T.items(): print(i,t['en_cuadro'],t['registros'],len(t['especies']),[v[0]+' '+v[5] for v in t['especies'].values() if v[5] in CAT],t['desde'],t['hasta'],len(t['conjuntos']))
    print(len(N),'nombres',len(D),'conjuntos')
def flete():
    A={}
    for y in range(2025,2021,-1):
        time.sleep(3); u=f'https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=842&partnerCode=222&period={y}&cmdCode=090111&flowCode=M'
        q=[r for r in json.load(urllib.request.urlopen(u,timeout=40))['data'] if r['motCode']==0 and r['customsCode']=='C00' and r['partner2Code']==0]
        if q: r=q[0]; A[str(y)]={'cif_usd':r['cifvalue'],'fob_usd':r['fobvalue'],'kg':r['netWgt'],'flete_seguro_usd_kg':round((r['cifvalue']-r['fobvalue'])/r['netWgt'],4)}
    (V/'fuentes/flete_eeuu.json').write_text(json.dumps({'fuente':'UN Comtrade, importaciones de Estados Unidos de café sin tostar (090111) desde El Salvador','url':'https://comtradeapi.un.org/','consulta':HOY,'metodo':'(valor CIF − valor FOB) / kilos netos','anos':A},ensure_ascii=False,indent=1)); print(A)
if __name__=='__main__': {'suelo':suelo,'especies':especies,'flete':flete,'especies_nc':lambda:especies(('CC_BY_NC_4_0',),json.loads((V/'fuentes/especies_gbif.json').read_text()))}[sys.argv[1]]()
