"""Download only three verified public artifacts; validate content, archive evidence not raw datasets."""
import concurrent.futures, hashlib,json, tempfile, urllib.request, zipfile
from pathlib import Path
import rasterio
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'regional-download-output';OUT.mkdir(exist_ok=True)
data=json.loads((ROOT/'evidence/regional-access-register.json').read_text())
sizes={'REG-15':200296818,'REG-16':66403332,'REG-22':39959456}
def check(r):
    id=r['id'];res={'id':id,'url':r['url'],'expected_bytes':sizes[id]}
    try:
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/('map.img' if id=='REG-22' else 'map.zip')
            h=hashlib.sha256();n=0
            with urllib.request.urlopen(urllib.request.Request(r['url'],headers={'User-Agent':'DeltaX-MRV public-data check'}),timeout=60) as response,p.open('wb') as f:
                res['http']=response.status
                while True:
                    chunk=response.read(1024*1024)
                    if not chunk:break
                    n+=len(chunk)
                    if n>sizes[id]+1024*1024:raise ValueError('unexpected content length')
                    h.update(chunk);f.write(chunk)
            res.update(bytes=n,sha256=h.hexdigest())
            if n!=sizes[id]:raise ValueError('size changed; check version')
            if id=='REG-22':
                with rasterio.open(p) as ds:
                    w=min(128,ds.width);h=min(128,ds.height);a=ds.read(1,window=((0,h),(0,w)),masked=True)
                    res['raster']={'driver':ds.driver,'width':ds.width,'height':ds.height,'crs':str(ds.crs),'resolution':ds.res,'nodata':ds.nodata,'dtype':ds.dtypes[0],'sample_valid':int(a.count())}
            else:
                with zipfile.ZipFile(p) as z:
                    bad=z.testzip()
                    if bad:raise ValueError('ZIP CRC mismatch')
                    names=z.namelist();res['entries']=names[:100];res['entries_count']=len(names)
                    res['expected_type_present']=any(n.lower().endswith('.shp' if id=='REG-15' else ('.tif','.tiff')) for n in names)
                    if not res['expected_type_present']:raise ValueError('expected format missing')
            res['status']='full_file_verified'
    except Exception as e:res.update(status='error',error_type=type(e).__name__,error=str(e)[:300])
    return res
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(check,[r for r in data if r['id'] in sizes]))
(OUT/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False))
for r in results:print(json.dumps(r,ensure_ascii=False))
