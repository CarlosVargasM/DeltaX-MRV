"""Copernicus variables of the master territories, pixel by pixel, in the native SQL schema of MRV.

queue    compares the provider catalogues with the stored products and lists the missing ones
measure  reads the missing products of one partition once and writes every variable to a SQL delta
publish  joins a delta with its stored partition, verifies it and keeps it in the private SQL release
clean    removes the replaced file of a partition when its new index is in the repository

A partition is a month of Sentinel-2 (s2-YYYY-MM) or the CLMS products (clms). A run may stop at any point:
what is not stored is still missing in the next queue. No image is written; only numerical blocks are kept.
"""
import argparse,calendar,datetime as dt,hashlib,io,json,os,re,sqlite3,subprocess,sys,tempfile,threading,time,zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import numpy as np
from master_aoi import geometry_sha256,parcel_collection
from parameters import load

ROOT=Path(__file__).resolve().parents[1]
INDEX=ROOT/"data"/"copernicus"
RELEASE="mrv-copernicus-integral"
VERSION="copernicus-integral-v1"
FIRST="2020-01-01"  # Start of the recovery period of MRV
ODATA="https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
CDSE="https://eodata.dataspace.copernicus.eu"
STAC="https://earth-search.aws.element84.com/v1"
COLLECTION="sentinel-2-c1-l2a"
SAFE=re.compile(r"(S2[A-D])_MSIL2A_(\d{8}T\d{6})_N(\d{4})_(R\d{3})_(T\w{5})_\d{8}T\d{6}\.SAFE")
CLMS=re.compile(r"c_gls_([A-Z]+)300-RT(\d)_(\d{12})_GLOBE_(\w+)_V([\d.]+)_cog")
ASSETS={"B02":"blue","B03":"green","B04":"red","B05":"rededge1","B06":"rededge2","B07":"rededge3","B08":"nir",
        "B8A":"nir08","B11":"swir16","B12":"swir22","SCL":"scl"}
FINE=("B02","B03","B04","B08");COARSE=("B05","B06","B07","B8A","B11","B12","SCL")
S3_CONNECTIONS=4  # Simultaneous connections that Copernicus allows to one account
REMOTE={"GDAL_DISABLE_READDIR_ON_OPEN":"EMPTY_DIR","GDAL_PAM_ENABLED":"NO","GDAL_HTTP_TIMEOUT":"60","GDAL_HTTP_MAX_RETRY":"5",
        "GDAL_HTTP_RETRY_DELAY":"2","VSI_CACHE":"TRUE"}

def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(v):return hashlib.sha256(v if isinstance(v,bytes) else canonical(v).encode()).hexdigest()
def utcnow():return dt.datetime.now(dt.timezone.utc).isoformat()
def registry():return {r["code"]:{**r,**{k:json.loads(r[k+"_json"] or "null") for k in ("bands","scl","layers")}} for r in load()["copernicus_variables"]}

# ---------------------------------------------------------------- territories

def territories():
    """Parcels of every territory of the master, with one digest of all their geometries."""
    from shapely.geometry import shape
    rows=json.loads((ROOT/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))
    master=json.loads((ROOT/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
    parcels={r["id"]:{str(f["id"]):f["geometry"] for f in parcel_collection(r["id"])["features"]} for r in rows}
    hashes={i:geometry_sha256(i,master) for i in parcels}
    bounds={}
    for r in rows:
        boxes=[shape(g).bounds for g in parcels[r["id"]].values()]
        bounds[r["id"]]=(r["country"],[min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)])
    return parcels,bounds,digest(hashes)

def pixel_support(parcels,crs,transform,width,height,resolution,geometry_hash):
    """Every pixel that touches a parcel, once, with the parcels that it belongs to."""
    from rasterio.features import geometry_mask,geometry_window
    from rasterio.errors import WindowError
    from rasterio.warp import transform_geom
    from rasterio.windows import transform as window_transform
    from types import SimpleNamespace
    grid=SimpleNamespace(transform=transform,height=height,width=width,crs=crs)
    pixels={};centres=[]
    for ident,group in parcels.items():
        for parcel,geometry in group.items():
            local=transform_geom("EPSG:4326",crs,geometry)
            try:w=geometry_window(grid,[local])
            except WindowError:continue
            r0,c0,h,n=int(w.row_off),int(w.col_off),int(w.height),int(w.width)
            if h<1 or n<1:continue
            t=window_transform(w,transform)
            def flat(touched):
                r,c=np.nonzero(geometry_mask([local],(h,n),t,invert=True,all_touched=touched))
                return (r.astype("int64")+r0)*width+c+c0
            found=flat(True)
            if found.size:pixels[ident,parcel]=found;centres.append(flat(False))
    if not pixels:return None
    index=np.unique(np.concatenate(list(pixels.values())))
    centre=np.isin(index,np.concatenate(centres)).astype("uint8")
    members=defaultdict(dict)
    for (ident,parcel),found in sorted(pixels.items()):members[ident][parcel]=np.searchsorted(index,found).tolist()
    blobs=[zlib.compress(b,9) for b in (np.diff(index,prepend=0).astype("<i8").tobytes(),centre.tobytes(),canonical(members).encode())]
    meta={"crs":crs.to_wkt(),"transform":list(transform)[:6],"size":[height,width],"geometry":geometry_hash}
    ident=digest([meta,digest(index.astype("<i8").tobytes()),digest(canonical(members).encode())])
    return {"id":ident,"index":index,"territories":sorted(members),"resolution":resolution,"row":dict(id=ident,grid=f"{crs.to_string()}/{resolution:g}",crs=meta["crs"],
        transform_json=canonical(meta["transform"]),width=width,height=height,resolution_m=resolution,pixel_count=int(index.size),
        index_blob=blobs[0],centre_blob=blobs[1],parcels_blob=blobs[2],geometry_hash=geometry_hash),"transform":transform,"crs":crs,"width":width,"height":height}

def read_support(row):
    """Pixel numbers, centre rule and parcels of a stored support."""
    return (np.cumsum(np.frombuffer(zlib.decompress(row["index_blob"]),"<i8")),np.frombuffer(zlib.decompress(row["centre_blob"]),"uint8"),
            json.loads(zlib.decompress(row["parcels_blob"])))

# ---------------------------------------------------------------- catalogues

def request(method,url,**options):
    import requests
    for attempt in range(8):
        try:
            r=requests.request(method,url,timeout=90,headers={"User-Agent":"DeltaX-MRV"},**options)
            if r.status_code==200:return r.json()
            if r.status_code!=429 and r.status_code<500:raise RuntimeError(f"{url.split('?')[0]}: HTTP {r.status_code}")
            error=f"HTTP {r.status_code}"
        except requests.RequestException as ex:error=type(ex).__name__
        time.sleep(min(60,2**attempt))
    raise RuntimeError(f"{url.split('?')[0]}: {error}")

def odata(condition):
    url=ODATA;params={"$filter":condition,"$select":"Id,Name,S3Path,ContentDate,PublicationDate,GeoFootprint","$orderby":"ContentDate/Start","$top":1000}
    found=[];seen=set()
    while url:
        if url in seen or not url.startswith(ODATA):raise RuntimeError("Unexpected catalogue page")
        seen.add(url);page=request("GET",url,params=params);found+=page["value"];url=page.get("@odata.nextLink");params=None
    return found

def stac(bounds,start,end):
    url=STAC+"/search";body={"collections":[COLLECTION],"bbox":bounds,"datetime":f"{start}T00:00:00Z/{end}T23:59:59Z","limit":200,
        "fields":{"include":["id","geometry","properties.s2:product_uri"],"exclude":["assets","links"]}}
    found=[];seen=set()
    while url:
        key=canonical([url,body])
        if key in seen:raise RuntimeError("Repeated catalogue page")
        seen.add(key);page=request("POST",url,json=body);found+=page["features"]
        link=next((x for x in page.get("links",[]) if x["rel"]=="next"),None)
        url=link and link["href"]
        if link:body={**body,**link.get("body",{})}
    return found

def sentinel_products(year,month,bounds,start,end):
    """Products of a month that reach a territory: from the public COGs if they are there, else from Copernicus."""
    from shapely.geometry import box,shape
    first=max(start,f"{year}-{month:02d}-01");last=min(end,f"{year}-{month:02d}-{calendar.monthrange(year,month)[1]}")
    after=(dt.date.fromisoformat(last)+dt.timedelta(days=1)).isoformat();chosen={}
    for country in sorted({c for c,_ in bounds.values()}):
        areas={i:box(*b) for i,(c,b) in bounds.items() if c==country}
        whole=[f([a.bounds[k] for a in areas.values()]) for k,f in enumerate((min,min,max,max))]
        reach=lambda footprint:sorted(i for i,a in areas.items() if a.intersects(shape(footprint)))
        groups=defaultdict(dict)
        for p in odata(f"Collection/Name eq 'SENTINEL-2' and contains(Name,'MSIL2A') and ContentDate/Start ge {first}T00:00:00Z and ContentDate/Start lt {after}T00:00:00Z and OData.CSC.Intersects(area=geography'SRID=4326;{box(*whole).wkt}')"):
            m=SAFE.fullmatch(p["Name"])
            if not m or not p.get("GeoFootprint"):continue
            reached=reach(p["GeoFootprint"])
            if reached:groups[m[1],m[2],m[4],m[5]][p["Name"]]={"name":p["Name"],"provider":"CDSE","path":p["S3Path"],"territories":reached}
        for s in stac(whole,first,last):
            name=s["properties"].get("s2:product_uri") or "";m=SAFE.fullmatch(name)
            if not m:continue
            reached=reach(s["geometry"])
            if reached:groups[m[1],m[2],m[4],m[5]][name]={"name":name,"provider":"ELEMENT84","path":s["id"],"territories":reached}
        for group in groups.values():
            # The same acquisition has several processing baselines: the public COGs decide, else the most recent one.
            public=[n for n,p in group.items() if p["provider"]=="ELEMENT84"]
            baseline=max(SAFE.fullmatch(n)[3] for n in (public or group))
            chosen.update({n:p for n,p in group.items() if SAFE.fullmatch(n)[3]==baseline})
    return [chosen[n] for n in sorted(chosen,key=lambda n:n.split("_")[2])]

def clms_products(variables,start,end):
    """Most consolidated version of every period of each CLMS product."""
    best={}
    for code in variables:
        family=code.upper()+"300"
        for p in odata(f"Collection/Name eq 'CLMS' and startswith(Name,'c_gls_{family}-') and endswith(Name,'_cog') and ContentDate/Start ge {start}T00:00:00Z and ContentDate/Start le {end}T23:59:59Z"):
            m=CLMS.fullmatch(p["Name"])
            if not m or int(m[5].split(".")[0])!=2:continue
            rank=(int(m[2]),tuple(map(int,m[5].split("."))));key=(code,m[3])
            if key not in best or rank>best[key][0]:
                best[key]=(rank,{"name":p["Name"],"provider":"CDSE","path":p["S3Path"],"variable":code,"start":p["ContentDate"]["Start"],"end":p["ContentDate"]["End"],"published":p["PublicationDate"]})
    return [best[k][1] for k in sorted(best,key=lambda k:(k[1],k[0]),reverse=True)]

def derived(variable):
    """Spectral indices are not stored: recalculate() gives the same numbers from the stored bands and classification."""
    return variable["family"]=="spectral_index"

def required(partition):
    """Variables that a complete product of the partition stores, with their versions."""
    return sorted(f"{k}:{v['version']}" for k,v in registry().items() if (v["family"]=="clms_product")==(partition=="clms") and not derived(v))

def stored(partition,geometry_hash):
    """Products complete for the current geometries and registry; a change in either one asks for them again."""
    path=INDEX/(partition+".json")
    if not path.exists():return set()
    data=json.loads(path.read_text(encoding="utf-8"))
    return set(data["products"]) if data["geometry_hash"]==geometry_hash and set(required(partition))<=set(data["registry"]) else set()

def queue(a):
    today=dt.datetime.now(dt.timezone.utc).date().isoformat()
    start,end=a.start or FIRST,min(a.end or today,today)
    if dt.date.fromisoformat(start)>dt.date.fromisoformat(end):raise SystemExit("The first date is after the last one")
    variables=registry();wanted=set(a.variable or variables);_,bounds,geometry_hash=territories()
    lower={v.lower():v for v in variables};wanted={lower.get(v.lower(),v) for v in wanted}
    unknown=(wanted-set(variables))|(set(a.territory or ())-set(bounds))
    if unknown:raise SystemExit("Not in the registry or in the master: "+", ".join(sorted(unknown)))
    # A product filter is a collection of the registry (MSIL2A, clms_...) or part of the name of the products.
    collections={v["product"] for v in variables.values()};named=[p for p in a.product or () if p not in collections]
    if a.product and not named:wanted={v for v in wanted if variables[v]["product"] in a.product}
    clms=[v for v in sorted(wanted) if variables[v]["family"]=="clms_product"];jobs=[];counts={"available":0,"stored":0}
    def add(partition,products):
        if named:products=[p for p in products if any(n in p["name"] for n in named)]
        done=stored(partition,geometry_hash);counts["available"]+=len(products);counts["stored"]+=sum(p["name"] in done for p in products)
        for provider in ("ELEMENT84","CDSE"):
            missing=[p for p in products if p["name"] not in done and p["provider"]==provider]
            if missing:jobs.append({"partition":partition,"provider":provider,"products":missing})
    if clms:add("clms",clms_products(clms,start,end))
    if wanted-set(clms):
        months=[];y,m=map(int,end[:7].split("-"))
        while f"{y}-{m:02d}">=start[:7]:months.append((y,m));y,m=(y,m-1) if m>1 else (y-1,12)
        def month(x):
            products=sentinel_products(*x,bounds,start,end)
            return [p for p in products if not a.territory or set(p["territories"])&set(a.territory)]
        with ThreadPoolExecutor(4) as pool:
            for (y,m),products in zip(months,pool.map(month,months)):add(f"s2-{y}-{m:02d}",products)
    # GitHub accepts 256 jobs in a matrix and Copernicus one group of connections: the rest waits for the next run.
    lanes={"public":[j for j in jobs if j["provider"]=="ELEMENT84"][:a.public_jobs],"copernicus":[j for j in jobs if j["provider"]=="CDSE"][:a.copernicus_jobs]}
    counts["missing"]=sum(len(j["products"]) for j in jobs);counts["this_run"]=sum(len(j["products"]) for l in lanes.values() for j in l)
    Path(a.out).write_text(canonical({"geometry_hash":geometry_hash,"counts":counts,"jobs":{j["partition"]+"."+j["provider"]:j["products"] for l in lanes.values() for j in l}}),encoding="utf-8")
    names={k:canonical([{"partition":j["partition"],"provider":j["provider"]} for j in l]) for k,l in lanes.items()}
    print(canonical({"counts":counts,"jobs":{k:len(l) for k,l in lanes.items()}}))
    if os.getenv("GITHUB_OUTPUT"):
        partitions=sorted({j["partition"] for l in lanes.values() for j in l},reverse=True)
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("".join(f"{k}={v}\n" for k,v in {**names,"partitions":canonical(partitions),"missing":counts["missing"]}.items()))
        print("::notice::"+", ".join(f"{k} {v}" for k,v in counts.items()))

# ---------------------------------------------------------------- numerical reading

class S3:
    """Range reads of Copernicus files; the traffic is counted because the account has a transfer quota."""
    def __init__(self,client=None):
        if client is None:
            import boto3
            from botocore.config import Config
            access,secret=os.getenv("CDSE_S3_ACCESS_KEY"),os.getenv("CDSE_S3_SECRET_KEY")
            if not access or not secret:raise SystemExit("Copernicus S3 credentials are not configured")
            client=boto3.client("s3",endpoint_url=CDSE,aws_access_key_id=access,aws_secret_access_key=secret,region_name="default",
                config=Config(retries={"max_attempts":8,"mode":"adaptive"},max_pool_connections=S3_CONNECTIONS,s3={"addressing_style":"path"}))
        self.client=client;self.requests=self.bytes=0;self.lock=threading.Lock()
    def count(self,n=0):
        with self.lock:self.requests+=1;self.bytes+=n
    def files(self,path):
        bucket,prefix=path.lstrip("/").split("/",1);prefix=prefix.rstrip("/")+"/";found={};token=None
        while True:
            self.count();r=self.client.list_objects_v2(Bucket=bucket,Prefix=prefix,**({"ContinuationToken":token} if token else {}))
            found.update({o["Key"]:{"size":int(o["Size"]),"etag":o["ETag"]} for o in r.get("Contents",[]) if o["Size"]})
            token=r.get("NextContinuationToken")
            if not r.get("IsTruncated"):return found
    def read(self,key,first,last,etag):
        r=self.client.get_object(Bucket="eodata",Key=key,Range=f"bytes={first}-{last}",IfMatch=etag)
        with closing(r["Body"]) as body:data=body.read()
        if len(data)!=last-first+1:raise RuntimeError("Incomplete range")
        self.count(len(data));return data
    def whole(self,key,meta):return self.read(key,0,meta["size"]-1,meta["etag"])
    def opener(self,files):
        """File objects for GDAL; each one keeps the blocks that it has read."""
        store=self
        # JPEG 2000 is read by jumping from one internal tile to the next: small blocks, and none is read twice.
        class Remote(io.RawIOBase):
            def __init__(self,key):super().__init__();self.key=key;self.meta=files[key];self.at=0;self.blocks={};self.block=32768 if key.endswith(".jp2") else 262144
            def readable(self):return True
            def seekable(self):return True
            def tell(self):return self.at
            def seek(self,offset,whence=0):self.at=max(0,offset+(0,self.at,self.meta["size"])[whence]);return self.at
            def read(self,n=-1):
                end=self.meta["size"] if n is None or n<0 else min(self.meta["size"],self.at+n)
                if end<=self.at:return b""
                block=self.block;a,b=self.at//block,(end-1)//block;missing=[i for i in range(a,b+1) if i not in self.blocks]
                if missing:
                    first,last=missing[0]*block,min(self.meta["size"],(missing[-1]+1)*block)-1
                    data=store.read(self.key,first,last,self.meta["etag"])
                    for i in range(missing[0],missing[-1]+1):self.blocks[i]=data[i*block-first:(i+1)*block-first]
                data=b"".join(self.blocks[i] for i in range(a,b+1))
                part=data[self.at-a*block:end-a*block];self.at=end;return part
            def readinto(self,b):data=self.read(len(b));b[:len(data)]=data;return len(data)
        def open_(path,mode="rb"):
            key=str(path).replace("\\","/").lstrip("/")
            if key not in files or mode not in ("r","rb"):raise FileNotFoundError(key)
            return Remote(key)
        return open_

def read_pixels(source,index,expected=None):
    """Original numbers of the given pixels; each internal block of the file is read once."""
    import rasterio
    from rasterio.windows import Window
    with rasterio.Env(**REMOTE),source() as ds:
        if expected and (ds.crs!=expected["crs"] or ds.width!=expected["width"] or ds.height!=expected["height"] or not ds.transform.almost_equals(expected["transform"],1e-6)):
            raise ValueError("The file is not on the expected native grid")
        rows,cols=np.divmod(index,ds.width);h,w=ds.block_shapes[0]
        if h>4096 or w>4096:h=w=1024
        blocks=(rows//h)*(ds.width//w+1)+cols//w;order=np.argsort(blocks,kind="stable");out=np.empty(index.size,dtype=ds.dtypes[0])
        for part in np.split(order,np.flatnonzero(np.diff(blocks[order]))+1):
            r,c=int(rows[part[0]]//h*h),int(cols[part[0]]//w*w)
            tile=ds.read(1,window=Window(c,r,min(w,ds.width-c),min(h,ds.height-r)))
            out[part]=tile[rows[part]-r,cols[part]-c]
        return out,{"scale":float(ds.scales[0]),"offset":float(ds.offsets[0]),"nodata":ds.nodata,"format":ds.driver}

def grid_of(source):
    import rasterio
    with rasterio.Env(**REMOTE),source() as ds:return {"crs":ds.crs,"transform":ds.transform,"width":ds.width,"height":ds.height}

# ---------------------------------------------------------------- SQL

TABLES=("territories","sources","platforms","sensors","product_versions","product_sensors","product_variables","copernicus_variables","acquisitions",
        "acquisition_sensors","acquisition_assets","pixel_supports","spatial_supports","ingestion_runs","satellite_observations","satellite_observation_territories")

def create(path):
    """New partition: the shared registry of the masters with the approved native schema, both unchanged."""
    from contextlib import redirect_stdout
    from migrate_satellite_storage_v2 import migrate_copy
    from shared_registry_seed import seed
    path=Path(path).resolve();path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent,ignore_cleanup_errors=True) as d:  # The seed leaves its connection to the collector
        base=Path(d)/"registry.sqlite";seed(base);migrate_copy(base,path)
    with closing(sqlite3.connect(path)) as db:
        db.executescript((ROOT/"engine/sql/025_copernicus_variables.sql").read_text(encoding="utf-8"))

def insert(db,table,**row):
    db.execute(f"INSERT INTO {table}({','.join(row)}) VALUES({','.join('?'*len(row))}) ON CONFLICT DO NOTHING",tuple(row.values()))

def encode(values):
    """Lossless block: bytes grouped by significance, which compresses better, and zlib."""
    a=np.ascontiguousarray(values);a=a.astype(a.dtype.newbyteorder("<"));size=a.dtype.itemsize;raw=a.tobytes()
    blob=zlib.compress(np.frombuffer(raw,"uint8").reshape(-1,size).T.tobytes(),6)
    return blob,a.dtype.str,{"compression":"zlib","byte_groups":size,"raw_bytes":len(raw),"raw_sha256":digest(raw)}

def decode(blob,dtype,encoding):
    """Numbers of a stored block, verified with its digest."""
    e=json.loads(encoding) if isinstance(encoding,str) else encoding
    raw=np.frombuffer(zlib.decompress(blob),"uint8").reshape(e["byte_groups"],-1).T.tobytes()
    if digest(raw)!=e["raw_sha256"]:raise ValueError("Stored block digest mismatch")
    return np.frombuffer(raw,dtype)

class Writer:
    def __init__(self,path,geometry_hash,settings):
        if not Path(path).exists():create(path)
        self.db=sqlite3.connect(path,timeout=60);self.db.execute("PRAGMA foreign_keys=ON");self.hash=geometry_hash;self.now=utcnow()
        self.run=digest([VERSION,settings,self.now]);self.values=defaultdict(int)
        for i,n,o,u in (("CDSE","Copernicus Data Space","ESA/European Commission",CDSE),("ELEMENT84","Earth Search, Sentinel-2 Collection 1 COG","Element 84, from the Copernicus originals",STAC)):
            insert(self.db,"sources",id=i,name=n,institution=o,url=u,update_policy="native acquisitions",updated_at=self.now)
        insert(self.db,"ingestion_runs",id=self.run,started_at=self.now,software_version=VERSION,configuration_hash=digest(settings),status="running",actual_manifest_uri=os.getenv("GITHUB_RUN_ID"))
        self.db.commit()
    def acquisition(self,product,source,code,version,level,start,end,uri,sensors,attributes,published=None):
        db=self.db;vid=digest([source,code,version,level]);aid=digest([source,product]);full=version if level=="L2A" else f"{version}-{level}"
        insert(db,"product_versions",id=vid,source_id=source,official_code=code,version=full,processing_level=level,format="COG" if uri.startswith("https") or level!="L2A" else "SAFE",license="Copernicus open data")
        insert(db,"acquisitions",id=aid,product_version_id=vid,provider_product_id=product,observed_start=start,observed_end=end,published_at=published,retrieved_at=self.now,processing_baseline=version,original_uri=uri,metadata_json=canonical(attributes))
        for platform,name,mission,sensor,title in sensors:
            insert(db,"platforms",id=platform,official_name=name,mission=mission,platform_type="satellite")
            insert(db,"sensors",id=f"{platform}-{sensor}",platform_id=platform,official_code=sensor,official_name=title,technology="optical")
            insert(db,"product_sensors",product_version_id=vid,sensor_id=f"{platform}-{sensor}",sensor_role="primary")
            insert(db,"acquisition_sensors",acquisition_id=aid,sensor_id=f"{platform}-{sensor}",role="primary")
        self.current=dict(aid=aid,vid=vid,source=source,start=start,product=product,uri=uri);self.asset(uri,"product",{})
        return aid
    def asset(self,uri,role,attributes,size=None,etag=None):
        aid=self.current["aid"];ident=digest([aid,uri])
        insert(self.db,"acquisition_assets",id=ident,acquisition_id=aid,original_filename=uri.rstrip("/").rsplit("/",1)[-1],original_uri=uri,asset_role=role,byte_count=size,source_checksum=etag,attributes_json=canonical(attributes))
        return ident
    def store(self,code,values,support,unit,valid,role,uri=None,path=None,attributes=None,scale=None,offset=None,nodata=None,missing=None):
        """One variable on one support. A repeated observation is verified, never written twice."""
        c=self.current;db=self.db;path=path or code;attributes=attributes or {};s=support
        dtype=np.asarray(values).dtype.newbyteorder("<").str
        var=digest([c["vid"],path,code]);sid=digest([c["aid"],s["id"]]);asset=digest([c["aid"],uri or c["uri"]])
        insert(db,"pixel_supports",**s["row"])
        insert(db,"spatial_supports",id=sid,acquisition_id=c["aid"],support_type="pixel",native_grid_id=s["id"],crs=s["row"]["crs"],transform_json=s["row"]["transform_json"],
            dimensions_json=canonical([s["height"],s["width"]]),resolution_x=abs(s["transform"].a),resolution_y=abs(s["transform"].e),native_index_json=canonical({"table":"pixel_supports","id":s["id"]}))
        insert(db,"product_variables",id=var,product_version_id=c["vid"],native_code=code,native_path=path,official_name=attributes.get("title",code),variable_role=role,native_dtype=dtype,dimensions_json='["pixel"]',
            unit=unit,nominal_resolution=s["resolution"],scale_factor=scale,add_offset=offset,fill_value_json=canonical(nodata),attributes_json=canonical(attributes))
        selection=canonical({"pixel_support":s["id"],"order":"pixel number"});oid=digest([c["aid"],var,sid,selection])
        row=dict(id=oid,source_id=c["source"],indicator=code,observed_at=c["start"],retrieved_at=self.now,unit=unit,spatial_support="pixel",resolution_m=s["resolution"],
            quality=f"{valid} of {s['index'].size} pixels valid",provenance_json=canonical({"product":c["product"],"software":VERSION}),variable_id=var,acquisition_id=c["aid"],asset_id=asset,support_id=sid,source_selection_json=selection,ingestion_run_id=self.run)
        if missing:row.update(storage_kind="missing",missing_reason=missing);expected=None
        else:
            blob,dtype,encoding=encode(values);expected=encoding["raw_sha256"]
            row.update(storage_kind="block",native_dtype=dtype,shape_json=canonical([int(s["index"].size)]),payload_blob=blob,payload_sha256=digest(blob),element_count=int(s["index"].size),byte_count=len(blob),encoding_json=canonical({**encoding,"valid":int(valid)}))
        old=db.execute("SELECT storage_kind,encoding_json FROM satellite_observations WHERE id=?",(oid,)).fetchone()
        if old:
            if (json.loads(old[1])["raw_sha256"] if old[1] else None)!=expected:raise RuntimeError("The provider returned other numbers for a stored observation: "+code+" "+c["product"])
            return
        insert(db,"satellite_observations",**row)
        for t in s["territories"]:insert(db,"satellite_observation_territories",observation_id=oid,territory_id=t,geometry_hash=self.hash,selection_json=canonical({"pixel_support":s["id"],"territory":t}),intersection_method="all_touched")
        self.values[code]+=int(valid)
    def close(self,errors,traffic):
        self.db.execute("UPDATE ingestion_runs SET finished_at=?,status=?,metrics_json=? WHERE id=?",(utcnow(),"partial" if errors else "complete",canonical({"valid_values":self.values,"errors":errors,"traffic":traffic}),self.run))
        self.db.commit();check(self.db);self.db.close()

def check(db):
    if db.execute("PRAGMA integrity_check").fetchall()!=[("ok",)] or db.execute("PRAGMA foreign_key_check").fetchone():raise RuntimeError("SQL integrity failure")

# ---------------------------------------------------------------- products

class Sentinel:
    """Reads the ten bands and the classification once and calculates every stored variable of the registry from them."""
    def __init__(self,writer,parcels,geometry_hash,store=None):
        self.w=writer;self.parcels=parcels;self.hash=geometry_hash;self.s3=store;self.supports={};self.lock=threading.Lock()
        self.variables={k:v for k,v in registry().items() if v["product"]=="MSIL2A" and not derived(v)}
    def open(self,product):
        """Files, radiometry and granule metadata of the product, from either provider."""
        import rasterio
        name=product["name"]
        if product["provider"]=="ELEMENT84":
            item=request("GET",f"{STAC}/collections/{COLLECTION}/items/{product['path']}");assets=item["assets"]
            if item["properties"].get("s2:product_uri")!=name:raise ValueError("The catalogue returned another product")
            files={b:assets[k]["href"] for b,k in ASSETS.items()}
            scale={b:{"scale":float(assets[ASSETS[b]]["raster:bands"][0]["scale"]),"offset":float(assets[ASSETS[b]]["raster:bands"][0]["offset"])} for b in ASSETS if b!="SCL"}
            import requests
            def xml():
                r=requests.get(assets["granule_metadata"]["href"],timeout=90);r.raise_for_status();return r.content
            return {"uri":f"{STAC}/collections/{COLLECTION}/items/{item['id']}","files":files,"radiometry":scale,"source":{b:(lambda u=u:rasterio.open(u)) for b,u in files.items()},"xml":xml,"meta":{},"start":item["properties"]["datetime"]}
        from copernicus_native import locate_assets,parse_metadata
        files=self.s3.files(product["path"]);prefix=product["path"].lstrip("/").split("/",1)[1].rstrip("/")+"/"
        metadata,keys=locate_assets(prefix,files,FINE+COARSE[:-1]);open_=self.s3.opener(files)
        radiometry=parse_metadata(self.s3.whole(metadata,files[metadata]),name,FINE+COARSE[:-1])["bands"]
        granule=keys["SCL"].split("/IMG_DATA/")[0]+"/MTD_TL.xml"
        xml=self.s3.whole(granule,files[granule]);sensing=re.search(rb"<SENSING_TIME[^>]*>([^<]+)<",xml)
        return {"uri":"s3://eodata/"+prefix,"files":{b:"s3://eodata/"+k for b,k in keys.items()},"radiometry":radiometry,"source":{b:(lambda k=k:rasterio.open(k,opener=open_)) for b,k in keys.items()},
                "xml":lambda:xml,"meta":{b:files[k] for b,k in keys.items()},"start":sensing[1].decode()}
    def grids(self,tile,source):
        """The 10 m and 20 m supports of a tile, calculated once."""
        with self.lock:
            if tile not in self.supports:
                fine,coarse=grid_of(source["B04"]),grid_of(source["B05"])
                if fine["width"]!=2*coarse["width"] or abs(fine["transform"].a-10)>1e-6 or abs(coarse["transform"].a-20)>1e-6:raise ValueError("Unexpected native grids")
                self.supports[tile]=[pixel_support(self.parcels,g["crs"],g["transform"],g["width"],g["height"],r,self.hash) for g,r in ((fine,10.),(coarse,20.))]
            return self.supports[tile]
    def calculate(self,product,pool):
        """Every array of a product, without touching the database."""
        name=product["name"];platform,_,baseline,_,tile=SAFE.fullmatch(name).groups();p=self.open(product);fine,coarse=self.grids(tile,p["source"])
        head={"product":product,"p":p,"platform":platform,"baseline":f"{int(baseline[:2]):02d}.{baseline[2:]}","rows":[]}
        if coarse is None:return head
        w20=coarse["width"];w10=fine["width"];r,c=np.divmod(coarse["index"],w20)
        # A 20 m pixel takes the 10 m value that the nearest-neighbour rule of the engine takes: second row, second column.
        inner=(2*r+1)*w10+2*c+1;r,c=np.divmod(fine["index"],w10);outer=(r//2)*w20+c//2
        need10=np.union1d(fine["index"],inner);need20=np.union1d(coarse["index"],outer)
        def on(support,all_,values,sampled=None):return values[np.searchsorted(all_,support["index"] if sampled is None else sampled)]
        scl=read_pixels(p["source"]["SCL"],need20,coarse)[0];head["rows"].append(("SCL",on(coarse,need20,scl),coarse,None))
        accepted=sorted({v for x in registry().values() if x["product"]=="MSIL2A" for v in x["scl"]})
        if not np.isin(scl,accepted).any():
            head["rows"]+=[(k,None,fine if v["resolution_m"]==10 else coarse,"no pixel of an accepted surface class") for k,v in self.variables.items()];return head
        jobs={b:pool.submit(read_pixels,p["source"][b],need10 if b in FINE else need20,fine if b in FINE else coarse) for b in ASSETS if b!="SCL"}
        raw={b:j.result() for b,j in jobs.items()};layers={10:{},20:{}}
        for b,(values,file) in raw.items():
            k=p["radiometry"][b]
            if (file["scale"]!=1 or file["offset"]!=0) and (abs(file["scale"]-k["scale"])>1e-10 or abs(file["offset"]-k["offset"])>1e-8):raise ValueError("Radiometry conflict in "+b)
            for res,support,picked in ((10,fine,None),(20,coarse,inner)) if b in FINE else ((20,coarse,None),):
                dn=on(support,need10 if b in FINE else need20,values,picked);head["rows"].append((b,dn,support,None))
                layers[res][b]=np.where(dn==0,np.nan,dn.astype("float64")*k["scale"]+k["offset"])
        classes={20:on(coarse,need20,scl)}
        for code,v in self.variables.items():
            res=int(v["resolution_m"]);support=fine if res==10 else coarse;bands=layers[res]
            good=np.isin(classes[20],v["scl"])
            for b in v["bands"]:good&=np.isfinite(bands[b])&(bands[b]>=0)
            values=np.full(good.size,np.nan,"float32");flags=np.zeros(good.size,"uint8")
            if good.any():
                import s2_biophysical
                if "angles" not in head:
                    r,c=np.divmod(coarse["index"],w20);head["angles"]=s2_biophysical.cosines(p["xml"](),c*20.+10,r*20.+10)
                good&=np.isfinite(head["angles"]).all(axis=1)
                x=np.column_stack([bands[b] for b in v["bands"]]+[head["angles"]])[good]
                if len(x):values[good],flags[good]=s2_biophysical.network(platform,code,x)
            none=None if np.isfinite(values).any() else "no valid pixel after the surface class and reflectance checks"
            head["rows"].append((code,values,support,none))
            if not none:head["rows"].append((code+"_FLAGS",flags,support,None))
        return head
    def write(self,head):
        p=head["p"];w=self.w;platform=head["platform"]
        w.acquisition(head["product"]["name"],head["product"]["provider"],"MSIL2A",head["baseline"],"L2A",p["start"],None,p["uri"],[(platform,"Sentinel-"+platform[1:],"Sentinel-2","MSI","Multispectral Instrument")],{"tile":head["product"]["name"].split("_")[5]})
        for code,values,support,missing in head["rows"]:
            v=self.variables.get(code);res=int(support["resolution"])
            if v:
                about={"title":v["name"],"version":v["version"],"bands":v["bands"],"scl":v["scl"],"reference":v["reference"]}
                about["angles"]="mean of the bands of the 5 km grids of the granule, bilinear"
                w.store(code,np.empty(0,"float32") if values is None else values,support,v["unit"],0 if values is None else int(np.isfinite(values).sum()),v["family"],path=f"{code}@{v['version']}",attributes=about,missing=missing)
            elif code.endswith("_FLAGS"):
                import s2_biophysical
                w.store(code,values,support,"flags",values.size,"quality",path=f"{code}@{self.variables[code[:-6]]['version']}",attributes={"bits":s2_biophysical.FLAGS})
            else:
                k=p["radiometry"].get(code,{});m=p["meta"].get(code,{});w.asset(p["files"][code],"band",k,m.get("size"),m.get("etag"))
                sampled=code in FINE and res==20
                w.store(code,values,support,"class" if code=="SCL" else "digital number",int((values!=0).sum()),"classification" if code=="SCL" else "reflectance",uri=p["files"][code],path=f"{code}@{res}m",
                    attributes={"sampling":"10 m pixel at the second row and column of the 20 m pixel"} if sampled else {},scale=k.get("scale"),offset=k.get("offset"),nodata=0)

def clms_layers(product,files,variable):
    """Files of the product by layer name, as the collection names them."""
    code=CLMS.fullmatch(product["name"])[1];found={}
    for key in files:
        m=re.search(rf"/c_gls_{code}300-([A-Z]+)-RT\d_[^/]+\.tiff?$",key)
        if m and m[1].lower() in variable["layers"]:found[m[1].lower()]=key
    if set(found)!=set(variable["layers"]):raise ValueError("Missing layers: "+", ".join(sorted(set(variable["layers"])-set(found))))
    return found

def measure_clms(products,writer,parcels,geometry_hash,store,deadline,errors):
    import rasterio
    variables=registry();supports={};done=[]
    with ThreadPoolExecutor(S3_CONNECTIONS) as pool:
        for product in products:
            if time.time()>deadline:break
            try:
                v=variables[product["variable"]];m=CLMS.fullmatch(product["name"]);files=store.files(product["path"]);layers=clms_layers(product,files,v);open_=store.opener(files)
                source={k:(lambda key=key:rasterio.open(key,opener=open_)) for k,key in layers.items()}
                if not supports:
                    g=grid_of(source[product["variable"].lower()]);supports[0]=(g,pixel_support(parcels,g["crs"],g["transform"],g["width"],g["height"],v["resolution_m"],geometry_hash))
                grid,support=supports[0];read={k:pool.submit(read_pixels,s,support["index"],grid) for k,s in source.items()};read={k:j.result() for k,j in read.items()}
                for k,(values,file) in read.items():
                    rule=v["layers"][k]
                    if str(values.dtype)!=rule["dtype"] or (file["scale"]!=1 and abs(file["scale"]-rule["scale"])>1e-6) or (file["nodata"] is not None and file["nodata"]!=rule["nodata"]):raise ValueError(f"The {k} layer does not match the registry")
                sensors=[(p,"Sentinel-3"+p[-1],"Sentinel-3","OLCI","Ocean and Land Colour Instrument") for p in ("S3A","S3B")] if "OLCI" in m[4] else [("PROBAV","PROBA-V","PROBA-V","VEGETATION","Vegetation instrument")]
                uri="s3://"+product["path"].strip("/")
                writer.acquisition(product["name"],"CDSE",v["product"],"V"+m[5],"RT"+m[2],product["start"],product["end"],uri,sensors,{"consolidation":"RT"+m[2]},product["published"])
                for k,(values,_) in sorted(read.items()):
                    rule=v["layers"][k];main=k==product["variable"].lower();key=layers[k];link="s3://eodata/"+key;writer.asset(link,k,{},files[key]["size"],files[key]["etag"])
                    valid=int(((values!=rule["nodata"])&(values>=0)).sum())
                    writer.store(v["code"] if main else f"{v['code']}_{k.upper()}",values,support,v["unit"] if main or k=="rmse" else "flags" if k=="qflag" else "days" if k in ("lafter","lbefore") else "count",valid,
                        "clms_product" if main else "uncertainty" if k=="rmse" else "quality",uri=link,path=k,attributes={"title":rule["title"],"stored":"original numbers; value = number x scale + offset"},scale=rule["scale"],offset=rule["offset"],nodata=rule["nodata"])
                writer.db.commit();done.append(product["name"])
            except Exception as ex:writer.db.rollback();errors.append({"product":product["name"],"error":f"{type(ex).__name__}: {ex}"[:300]})
    return done

def measure_sentinel(products,writer,parcels,geometry_hash,store,deadline,errors):
    engine=Sentinel(writer,parcels,geometry_hash,store);done=[];public=products[0]["provider"]=="ELEMENT84"
    scenes=3 if public else 1  # Copernicus: one product at a time, with its four connections
    with ThreadPoolExecutor(12 if public else S3_CONNECTIONS) as readers,ThreadPoolExecutor(scenes) as pool:
        for at in range(0,len(products),scenes):
            if time.time()>deadline:break
            group=products[at:at+scenes]
            for product,job in [(x,pool.submit(engine.calculate,x,readers)) for x in group]:
                try:engine.write(job.result());writer.db.commit();done.append(product["name"])
                except Exception as ex:writer.db.rollback();errors.append({"product":product["name"],"error":f"{type(ex).__name__}: {ex}"[:300]})
    return done

def measure(a):
    plan=json.loads(Path(a.queue).read_text(encoding="utf-8"));products=plan["jobs"][a.partition+"."+a.provider];parcels,_,geometry_hash=territories()
    if plan["geometry_hash"]!=geometry_hash:raise SystemExit("The master changed after the queue")
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True);started=time.time();deadline=started+a.minutes*60;errors=[]
    store=S3() if a.provider=="CDSE" else None
    writer=Writer(out/"delta.sqlite",geometry_hash,{"partition":a.partition,"provider":a.provider})
    done=(measure_clms if a.partition=="clms" else measure_sentinel)(products,writer,parcels,geometry_hash,store,deadline,errors)
    traffic={"s3_requests":store.requests,"s3_bytes":store.bytes} if store else {}
    values=dict(writer.values);writer.close(errors,traffic)
    report={"partition":a.partition,"provider":a.provider,"geometry_hash":geometry_hash,"products":done,"requested":len(products),"errors":errors,"traffic":traffic,"valid_values":values,"seconds":round(time.time()-started)}
    (out/"delta.json").write_text(canonical(report),encoding="utf-8")
    print(canonical({**report,"products":len(done),"valid_values":sum(values.values()),"errors":errors[:5]}))
    if os.getenv("GITHUB_ACTIONS"):
        print(f"::notice::{a.partition} {a.provider}: {len(done)} of {len(products)} products, {sum(values.values())} valid values, {len(errors)} errors, {report['seconds']} s, {traffic.get('s3_bytes',0)} S3 bytes")
        for e in errors[:3]:print("::error::"+canonical(e))
    if errors and not done:raise SystemExit(1)

# ---------------------------------------------------------------- indices, from what is stored

def blocks(db,acquisition):
    """Observations of a product by variable and resolution, with the radiometry and the pixels that they use."""
    cursor=db.execute("""SELECT o.id,o.indicator,CAST(o.resolution_m AS INTEGER),o.storage_kind,o.payload_blob,o.native_dtype,o.encoding_json,v.scale_factor,v.add_offset,
        json_extract(o.source_selection_json,'$.pixel_support') FROM satellite_observations o JOIN product_variables v ON v.id=o.variable_id WHERE o.acquisition_id=?""",(acquisition,))
    names=("id","code","resolution","kind","blob","dtype","encoding","scale","offset","support")
    return {(r[1],r[2]):dict(zip(names,r)) for r in cursor}

def recalculate(db,acquisition,codes=None,cache=None,border=None):
    """Spectral indices of a stored product, {code: float32 values in the order of its pixels}. None when no pixel is valid.

    They are the numbers that were stored until 2026-12: same bands, classification, radiometry and formula. A 10 m
    pixel whose 20 m pixel has no stored classification (3 of 587,000, on the border of a parcel) has no index."""
    from copernicus_native import vector_index
    stored_=blocks(db,acquisition);cache={} if cache is None else cache;layers={10:{},20:{}};classes={};out={}
    def pixels(resolution,name="B04"):
        key=stored_[name,resolution]["support"]
        if key not in cache:
            found=db.execute("SELECT index_blob,width FROM pixel_supports WHERE id=?",(key,)).fetchone()
            cache[key]=(np.cumsum(np.frombuffer(zlib.decompress(found[0]),"<i8")),found[1])
        return cache[key]
    def band(name,resolution):
        if name not in layers[resolution]:
            row=stored_[name,resolution];dn=decode(row["blob"],row["dtype"],row["encoding"])
            layers[resolution][name]=np.where(dn==0,np.nan,dn.astype("float64")*row["scale"]+row["offset"])
        return layers[resolution][name]
    def parents():
        """20 m pixel that contains each 10 m pixel, and its place among the stored ones."""
        key=(stored_["B04",10]["support"],stored_["SCL",20]["support"])
        if key not in cache:
            (fine,w10),(coarse,w20)=pixels(10),pixels(20,"SCL");r,c=np.divmod(fine,w10);parent=(r//2)*w20+c//2;at=np.minimum(np.searchsorted(coarse,parent),coarse.size-1)
            cache[key]=(coarse[at]!=parent,at)
        return cache[key]
    def scl(resolution):
        if resolution not in classes:
            row=stored_["SCL",20];values=decode(row["blob"],row["dtype"],row["encoding"])
            if resolution==10:values=np.where(parents()[0],0,values[parents()[1]])  # Class 0, no data, is not accepted by any index
            classes[resolution]=values
        return classes[resolution]
    for code,v in registry().items():
        if not derived(v) or codes is not None and code not in codes:continue
        if ("B04",20) not in stored_:out[code]=None;continue  # Only the classification: no pixel of an accepted surface class
        res=int(v["resolution_m"]);bands={b:band(b,res) for b in v["bands"]};classes_=scl(res)
        values=vector_index(code,bands,classes_,np.ones(classes_.size,bool));out[code]=values if np.isfinite(values).any() else None
    if border is not None and ("B04",20) in stored_:border[10]=parents()[0]
    return out

def drop_indices(path):
    """Removes the stored indices of a partition after checking that every one of them is recalculated bit by bit.

    Nothing is removed when one number differs; only the border pixels without classification lose their index, and
    they are counted. Bands, classification, CCC, CWC and flags are not touched."""
    codes={k for k,v in registry().items() if derived(v)};marks=",".join("?"*len(codes));names=sorted(codes);checked=missing=lost=0;cache={}
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        for (acquisition,) in db.execute(f"SELECT DISTINCT acquisition_id FROM satellite_observations WHERE indicator IN ({marks})",names).fetchall():
            border={};again=recalculate(db,acquisition,codes,cache,border)
            for (code,resolution),row in blocks(db,acquisition).items():
                if code not in codes:continue
                values=again[code]
                if row["kind"]!="block":
                    if values is not None:raise RuntimeError(f"{code} is stored as missing and now has values")
                    missing+=1;continue
                old=decode(row["blob"],row["dtype"],row["encoding"]);edge=np.isfinite(old)&border[resolution] if resolution in border else np.zeros(old.size,bool);lost+=int(edge.sum())
                if values is None:values=np.full(old.size,np.nan,"float32")
                if np.where(edge,np.float32(np.nan),old).astype("<f4").tobytes()!=values.astype("<f4").tobytes():raise RuntimeError(f"{code} of {acquisition} is not recalculated exactly: nothing was removed")
                checked+=1
        before=db.execute("SELECT count(*) FROM satellite_observations").fetchone()[0]
        with db:
            db.execute(f"DELETE FROM satellite_observation_territories WHERE observation_id IN (SELECT id FROM satellite_observations WHERE indicator IN ({marks}))",names)
            removed=db.execute(f"DELETE FROM satellite_observations WHERE indicator IN ({marks})",names).rowcount
        if removed!=checked+missing or db.execute("SELECT count(*) FROM satellite_observations").fetchone()[0]!=before-removed:raise RuntimeError("Unexpected number of removed observations")
        db.execute("VACUUM");check(db)
    return {"identical":checked,"without_valid_pixels":missing,"border_values_without_index":lost,"removed":removed}

# ---------------------------------------------------------------- persistence

def merge(delta,target):
    """Adds a delta to a partition in one transaction. Rows that exist are compared, not replaced."""
    with closing(sqlite3.connect(target,timeout=60)) as db:
        db.execute("PRAGMA foreign_keys=ON");db.execute("ATTACH ? AS delta",(str(delta),))
        different=db.execute("""SELECT count(*) FROM delta.satellite_observations d JOIN main.satellite_observations o ON o.id=d.id
            WHERE json_extract(o.encoding_json,'$.raw_sha256') IS NOT json_extract(d.encoding_json,'$.raw_sha256')""").fetchone()[0]
        if different:raise RuntimeError(f"{different} stored observations have other numbers in the delta")
        before=db.execute("SELECT count(*) FROM main.satellite_observations").fetchone()[0]
        with db:
            for t in TABLES:
                cols=",".join(r[1] for r in db.execute(f"PRAGMA main.table_info({t})"))
                db.execute(f"INSERT INTO main.{t}({cols}) SELECT {cols} FROM delta.{t} WHERE true ON CONFLICT DO NOTHING")
        if db.execute("SELECT count(*) FROM delta.satellite_observations d WHERE NOT EXISTS(SELECT 1 FROM main.satellite_observations o WHERE o.id=d.id)").fetchone()[0]:raise RuntimeError("The delta was not stored completely")
        added=db.execute("SELECT count(*) FROM main.satellite_observations").fetchone()[0]-before
        db.execute("DETACH delta");check(db);return added

def verify(path):
    """Decodes every stored block and counts what the partition holds."""
    totals=defaultdict(lambda:[0,0]);dates=[None,None]
    with closing(sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)) as db:
        check(db)
        for code,kind,blob,sha,dtype,n,encoding,day in db.execute("SELECT indicator,storage_kind,payload_blob,payload_sha256,native_dtype,element_count,encoding_json,substr(observed_at,1,10) FROM satellite_observations"):
            totals[code][0]+=1;dates=[min(dates[0] or day,day),max(dates[1] or day,day)]
            if kind!="block":continue
            if digest(blob)!=sha or decode(blob,dtype,encoding).size!=n:raise RuntimeError("Damaged block of "+code)
            totals[code][1]+=json.loads(encoding)["valid"]
        repeated=db.execute("""SELECT count(*) FROM (SELECT 1 FROM satellite_observations GROUP BY acquisition_id,variable_id,support_id HAVING count(*)>1)""").fetchone()[0]
        products=sorted(r[0] for r in db.execute("SELECT provider_product_id FROM acquisitions"))
        covered=[r[0] for r in db.execute("SELECT DISTINCT territory_id FROM satellite_observation_territories ORDER BY 1")]
    if repeated:raise RuntimeError(f"{repeated} duplicated observations")
    return {"observations":sum(v[0] for v in totals.values()),"valid_values":sum(v[1] for v in totals.values()),"first":dates[0],"last":dates[1],"territories":covered,
            "variables":{k:v for k,v in sorted(totals.items())},"products":products}

def gh(*args,**options):return subprocess.run(["gh",*args],check=True,text=True,capture_output=True,**options).stdout

def compress(source,target):
    import gzip,shutil
    with open(source,"rb") as i,open(target,"wb") as raw,gzip.GzipFile(filename="",mode="wb",fileobj=raw,compresslevel=1,mtime=0) as o:shutil.copyfileobj(i,o,1<<20)

def expand(source,target):
    import gzip,shutil
    with gzip.open(source,"rb") as i,open(target,"wb") as o:shutil.copyfileobj(i,o,1<<20)

def file_digest(path):
    with open(path,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def fetch(asset,sha,folder):
    """Stored partition, checked with the digest that was published with it."""
    gh("release","download",RELEASE,"--pattern",asset+".sqlite.gz","--dir",str(folder));packed=Path(folder)/(asset+".sqlite.gz");path=Path(folder)/(asset+".sqlite");expand(packed,path);packed.unlink()
    if file_digest(path)!=sha:raise RuntimeError("The stored partition does not match its digest: "+asset)
    return path

def upload(partition,path,facts,folder):
    """Publishes a verified partition and reads it back. The previous file is not touched."""
    sha=file_digest(path);asset=f"{partition}.{sha[:12]}"
    packed=Path(folder)/(asset+".sqlite.gz");compress(path,packed);size=packed.stat().st_size;path.unlink()
    if size>=2_000_000_000:raise RuntimeError("The partition is larger than a release file can be")
    manifest=Path(folder)/(asset+".json");manifest.write_text(canonical({"sha256":sha,"records":facts["observations"],"partition":partition}))
    gh("release","upload",RELEASE,str(packed),str(manifest),"--clobber");packed.unlink()
    if verify(fetch(asset,sha,folder))!=facts:raise RuntimeError("The published partition differs from the verified one")  # What counts is what can be read back
    return asset,sha,size

def compact(a):
    """Publishes a stored partition without its spectral indices. The old file stays until the new index is in the repository (clean)."""
    index=INDEX/(a.partition+".json");old=json.loads(index.read_text(encoding="utf-8"));codes={k for k,v in registry().items() if derived(v)}
    if not codes&set(old["variables"]):print(f"::notice::{a.partition}: no stored indices");return
    with tempfile.TemporaryDirectory(dir=a.work,ignore_cleanup_errors=True) as d:
        path=fetch(old["asset"],old["sha256"],d);before=verify(path);result=drop_indices(path);facts=verify(path)
        if facts["variables"]!={k:v for k,v in before["variables"].items() if k not in codes} or any(facts[k]!=before[k] for k in ("products","territories","first","last")):raise RuntimeError("Something other than the indices would be lost")
        asset,sha,size=upload(a.partition,path,facts,d)
    facts["products"]=old["products"]
    index.write_text(json.dumps({**old,"asset":asset,"sha256":sha,"bytes":size,"updated":utcnow(),"registry":[r for r in old["registry"] if r.split(":")[0] not in codes],**facts},indent=0,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"::notice::{a.partition}: {canonical(result)}, {old['bytes']} -> {size} bytes, read back from the release")

def publish(a):
    """The new file and its index; the previous file stays until the index is in the repository (clean)."""
    deltas=sorted(Path(a.deltas).glob("*/delta.sqlite"))
    if not deltas:print("::warning::Nothing was measured for "+a.partition);return
    reports=[json.loads((d.parent/"delta.json").read_text(encoding="utf-8")) for d in deltas];geometry_hash=reports[0]["geometry_hash"]
    if any(r["geometry_hash"]!=geometry_hash or r["partition"]!=a.partition for r in reports):raise RuntimeError("The deltas do not belong together")
    complete=stored(a.partition,geometry_hash).union(*(r["products"] for r in reports))
    index=INDEX/(a.partition+".json");old=json.loads(index.read_text(encoding="utf-8")) if index.exists() else None;INDEX.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.work,ignore_cleanup_errors=True) as d:
        path=Path(d)/"partition.sqlite"
        if old:fetch(old["asset"],old["sha256"],d).rename(path)
        else:create(path)
        before=verify(path);added=sum(merge(x,path) for x in deltas)
        if old and not added and complete==stored(a.partition,geometry_hash):print(f"::notice::{a.partition}: nothing new");return
        with closing(sqlite3.connect(path)) as db:db.execute("VACUUM")
        facts=verify(path)
        if not set(before["products"])|complete<=set(facts["products"]) or facts["observations"]!=before["observations"]+added:raise RuntimeError("Stored products would be lost")
        asset,sha,size=upload(a.partition,path,facts,d)
    facts["products"]=sorted(complete)
    index.write_text(json.dumps({"partition":a.partition,"release":RELEASE,"asset":asset,"sha256":sha,"bytes":size,"updated":utcnow(),"geometry_hash":geometry_hash,"registry":required(a.partition),**facts},indent=0,ensure_ascii=False)+"\n",encoding="utf-8")
    print(f"::notice::{a.partition}: {added} new observations, {facts['observations']} stored, {facts['valid_values']} valid values, {size} bytes, read back from the release")

def prepare(a):
    """The private release that keeps the partitions. Only one job creates it: two drafts can have the same name."""
    for attempt in range(1 if a.create else 20):
        try:gh("release","view",RELEASE);return
        except subprocess.CalledProcessError:
            if not a.create:time.sleep(15)
    if not a.create:raise SystemExit("The release does not exist")
    gh("release","create",RELEASE,"--draft","--title","MRV Copernicus variables, native SQL","--notes","Private numerical SQL partitions of DeltaX-MRV. The index is in data/copernicus.")

def clean(a):
    """Removes the files of a partition that the published index has replaced. All their rows are in the new one."""
    current=json.loads((INDEX/(a.partition+".json")).read_text(encoding="utf-8"))["asset"]
    names=[x["name"] for x in json.loads(gh("release","view",RELEASE,"--json","assets"))["assets"]]
    if not {current+".sqlite.gz",current+".json"}<=set(names):raise RuntimeError("The indexed partition is not in the release")
    for name in names:
        if re.fullmatch(re.escape(a.partition)+r"\.[0-9a-f]{12}\.(sqlite\.gz|json)",name) and not name.startswith(current+"."):gh("release","delete-asset",RELEASE,name,"--yes")

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);s=p.add_subparsers(dest="command",required=True)
    q=s.add_parser("queue");q.add_argument("--start");q.add_argument("--end");q.add_argument("--territory",nargs="*");q.add_argument("--variable",nargs="*");q.add_argument("--product",nargs="*");q.add_argument("--public-jobs",type=int,default=30);q.add_argument("--copernicus-jobs",type=int,default=4);q.add_argument("--out",default="queue.json");q.set_defaults(run=queue)
    m=s.add_parser("measure");m.add_argument("--queue",required=True);m.add_argument("--partition",required=True);m.add_argument("--provider",required=True,choices=("ELEMENT84","CDSE"));m.add_argument("--minutes",type=float,default=300);m.add_argument("--out",required=True);m.set_defaults(run=measure)
    b=s.add_parser("publish");b.add_argument("--partition",required=True);b.add_argument("--deltas",required=True);b.add_argument("--work",default=".");b.set_defaults(run=publish)
    k=s.add_parser("compact");k.add_argument("--partition",required=True);k.add_argument("--work",default=".");k.set_defaults(run=compact)
    r=s.add_parser("prepare");r.add_argument("--create",action="store_true");r.set_defaults(run=prepare)
    c=s.add_parser("clean");c.add_argument("--partition",required=True);c.set_defaults(run=clean)
    a=p.parse_args();a.run(a)

if __name__=="__main__":main()
