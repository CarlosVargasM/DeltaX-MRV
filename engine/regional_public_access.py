"""Read-only, bounded checks of public regional sources. No credentials, no personal records."""
import concurrent.futures as cf, hashlib, json, re, urllib.request, urllib.parse, urllib.error
from html.parser import HTMLParser
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'regional-access-output'
OUT.mkdir(exist_ok=True)
rows=json.loads((ROOT/'evidence/regional-access-register.json').read_text())
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            a=dict(attrs)
            if a.get('href'):self.links.append(a['href'])
def get(url,params=None,limit=1048576,range_=False):
    if params:url+='?'+urllib.parse.urlencode(params)
    headers={'User-Agent':'DeltaX-MRV public-data availability check','Accept':'*/*'}
    if range_:headers['Range']='bytes=0-4095'
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=15) as r:
        body=r.read(limit+1)
        return {'http':r.status,'url':r.geturl(),'content_type':r.headers.get('Content-Type'),'content_length':r.headers.get('Content-Length'),'content_range':r.headers.get('Content-Range'),'bytes_read':len(body),'complete':len(body)<=limit and r.status!=206,'sha256_read':hashlib.sha256(body).hexdigest()},body[:limit]
def check(row):
    id=row['id'];u=row['url'];kind=row['probe'];result={**row,'tested_at':datetime.now(timezone.utc).isoformat()}
    if kind=='hold':
        result['test_status']='not_repeated_existing_restriction';return result
    try:
        if kind.startswith('arcgis'):
            m,b=get(u,{'f':'json'})
            d=json.loads(b)
            result['metadata']=m
            if 'error' in d:result.update(test_status='api_error',api_error=d['error']);return result
            result['schema']={'name':d.get('name'),'type':d.get('type'),'fields':[{'name':f.get('name'),'alias':f.get('alias'),'type':f.get('type')} for f in d.get('fields',[])],'capabilities':d.get('capabilities'),'copyright':d.get('copyrightText')}
            if kind=='arcgis_count':p={'where':'1=1','returnCountOnly':'true','f':'json'}
            else:p={'where':'1=1','outFields':'Classvalue,Class_name,Count' if kind=='arcgis_classes' else 'clave,descripcio','returnGeometry':'false','f':'json','resultRecordCount':10}
            m,b=get(u+'/query',p);d=json.loads(b);result['query']=m
            if 'error' in d:result.update(test_status='query_error',api_error=d['error'])
            elif kind=='arcgis_count' and isinstance(d.get('count'),int):result.update(test_status='count_verified',count=d['count'])
            elif isinstance(d.get('features'),list):result.update(test_status='records_verified' if d['features'] else 'empty_query',records=len(d['features']),sample=[f.get('attributes',{}) for f in d['features'][:10]])
            else:result['test_status']='unexpected_response'
        elif kind=='binary_probe':
            m,b=get(u,limit=4096,range_=True);result['response']=m
            sig=b[:16];iszip=sig.startswith(b'PK\x03\x04');ishfa=sig.startswith(b'EHFA_HEADER_TAG');result.update(signature_hex=sig.hex(),format_detected='ZIP' if iszip else 'ERDAS HFA' if ishfa else None,test_status='file_header_verified' if iszip or ishfa else 'unexpected_payload')
        elif kind=='text_data':
            m,b=get(u,limit=16384);result['response']=m
            s=b.decode('utf-8',errors='replace');result.update(test_status='text_read' if '<html' not in s.lower() and m['complete'] else 'unexpected_payload',text=s[:4000])
        else:
            m,b=get(u);result['response']=m;s=b.decode('utf-8',errors='replace');parser=Links();parser.feed(s)
            found=[]
            for href in parser.links:
                v=urllib.parse.urljoin(m['url'],href);p=urllib.parse.urlsplit(v)
                if p.scheme!='https' or p.username or p.password or p.query and re.search(r'(?i)token=|key=|password=',p.query):continue
                if re.search(r'(?i)\.(zip|shp|tif|img|csv|xlsx|gpkg)(?:$|\?)|/rest/services/|[?&]service=(WMS|WFS|WCS)',v):found.append(v)
            result.update(test_status='catalog_only',data_links=list(dict.fromkeys(found))[:30])
            # Only probe official government-hosted links, no query for personal information.
            if id in ('REG-08','REG-20'):
                suitable=[v for v in found if re.search(r'(?i)caf[eé]|arbolado|inventario|infys',v) and urllib.parse.urlsplit(v).hostname and urllib.parse.urlsplit(v).hostname.endswith(('.gob.hn','.gob.mx','.cnf.gob.mx')) and re.search(r'(?i)\.(zip|xlsx|csv)(?:$|\?)',v)]
                if suitable:
                    try:
                        mm,bb=get(suitable[0],limit=4096,range_=True);result['candidate_download']={**mm,'signature_hex':bb[:16].hex(),'zip_signature':bb.startswith(b'PK\x03\x04')}
                        if bb.startswith(b'PK\x03\x04'):result['test_status']='file_header_verified'
                    except Exception as e:result['candidate_error']=str(e)[:300]
        return result
    except urllib.error.HTTPError as e:result.update(test_status='http_error',http=e.code,error=str(e)[:300])
    except Exception as e:result.update(test_status='connection_or_parse_error',error_type=type(e).__name__,error=str(e)[:300])
    return result
with cf.ThreadPoolExecutor(max_workers=8) as pool: results=list(pool.map(check,rows))
(OUT/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
for r in results:
    print(json.dumps({k:r.get(k) for k in ('id','country','test_status','http','count','records','format_detected','error','candidate_error','text','data_links','sample') if r.get(k) is not None},ensure_ascii=False))
