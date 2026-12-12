"""PILOT-10HA: bounded acquisition of already-approved complementary sources."""
import argparse,json,hashlib,math,re,tempfile
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from urllib.parse import urlsplit
import requests,numpy as np,rasterio
from rasterio.features import geometry_window
from rasterio.windows import Window
from rasterio.warp import transform_geom
from shapely.geometry import shape,box,Polygon,Point,mapping
from shapely.ops import transform,unary_union
from pyproj import Transformer,Geod
from parameters import load
def digest(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,d):
    Path(p).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False))
def err(e):
    return {'type':type(e).__name__,'http':getattr(getattr(e,'response',None),'status_code',None),'message':str(e).split('?')[0][:240]}
def setup(folder):
    reg=load();pilot=next(r for r in reg['pilot_scope'] if r['code']=='PILOT-10HA')
    refs=[r for r in json.loads((folder/'external-features.json').read_text()) if r['id']<1000 and r['status']=='usable']
    return {'pilot':shape(json.loads(pilot['geometry_geojson'])),**{str(r['id']):shape(r['geometry']) for r in refs}},reg
def tile(n,lat=False,pad=0):
    return f'{abs(n):0{pad}d}'+('N' if n>=0 else 'S') if lat else f'{abs(n):0{pad}d}'+('E' if n>=0 else 'W')
def raster_source(g,kind):
    w,s,e,n=g.bounds
    if kind=='dem':
        lon,lat=math.floor(w),math.floor(s)
        if e>lon+1 or n>lat+1:raise ValueError('Geometry crosses native DEM tile')
        key=f"Copernicus_DSM_COG_10_{'N' if lat>=0 else 'S'}{abs(lat):02d}_00_{'E' if lon>=0 else 'W'}{abs(lon):03d}_00_DEM"
        return f'https://copernicus-dem-30m.s3.amazonaws.com/{key}/{key}.tif'
    lon=math.floor(w/10)*10;lat=math.ceil(n/10)*10
    if e>lon+10 or s<lat-10:raise ValueError('Geometry crosses GSW tile')
    return f'https://s3.waw4-1.cloudferro.com/swift/v1/global-surface-water/download2024/Aggregated/VER1-5/{kind}/{kind}_{tile(lon)}_{tile(lat,True)}_v1_5_2024.tif'
def raster_task(geoms,out,kind):
    report={'pilot':'PILOT-10HA','source':kind,'version':'Copernicus GLO-30 public 2021 DSM' if kind=='dem' else 'JRC GSW v1.5 2024','polygons':{},'assets':{}}
    cache={}
    for id,g in geoms.items():
        item={};report['polygons'][id]=item
        try:
            url=raster_source(g,kind)
            if kind=='dem' and url not in cache:
                local=out/Path(url).name
                with requests.get(url,stream=True,timeout=(10,60)) as r:
                    r.raise_for_status()
                    with local.open('wb') as f:
                        for chunk in r.iter_content(1024*1024):f.write(chunk)
                    report['assets'][url]={'sha256':digest(local),'bytes':local.stat().st_size,'etag':r.headers.get('ETag')}
                cache[url]=local
            source=cache[url] if kind=='dem' else url
            if url not in report['assets']:
                r=requests.head(url,timeout=15);r.raise_for_status()
                report['assets'][url]={'etag':r.headers.get('ETag'),'content_length':r.headers.get('Content-Length'),'provenance':'native raster windows; full file SHA not claimed'}
            with rasterio.Env(GDAL_HTTP_TIMEOUT='25',GDAL_HTTP_MAX_RETRY='1',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR'):
                with rasterio.open(source) as ds:
                    native=transform_geom('EPSG:4326',ds.crs,mapping(g));win=geometry_window(ds,[native],pad_x=1 if kind=='dem' else 0,pad_y=1 if kind=='dem' else 0)
                    tr=ds.window_transform(win);arr=ds.read(1,window=win,masked=True).astype('float64').filled(np.nan)
                    pr=Transformer.from_crs(ds.crs,'EPSG:32616',always_xy=True);gm=transform(Transformer.from_crs('EPSG:4326','EPSG:32616',always_xy=True).transform,g)
                    if kind=='dem':
                        # native DSM spacing in metres at window centre; no resampling
                        x,y=tr*(arr.shape[1]/2,arr.shape[0]/2);p0=np.array(pr.transform(x,y));px=np.array(pr.transform(x+tr.a,y+tr.d));py=np.array(pr.transform(x+tr.b,y+tr.e))
                        dy,dx=np.gradient(arr,np.linalg.norm(py-p0),np.linalg.norm(px-p0));slope=np.degrees(np.arctan(np.hypot(dx,dy)))
                    rows=[]
                    for i,j in np.ndindex(arr.shape):
                        poly=Polygon([tr*(j,i),tr*(j+1,i),tr*(j+1,i+1),tr*(j,i+1)]);area=gm.intersection(transform(pr.transform,poly)).area
                        if area<=0:continue
                        v=float(arr[i,j]);valid=np.isfinite(v) and (kind=='dem' or 0<=v<=(100 if kind=='occurrence' else 12))
                        record={'row':int(win.row_off)+i,'col':int(win.col_off)+j,'area_m2':area,'value':v if valid else None}
                        if kind=='dem':record['slope_deg']=float(slope[i,j]) if np.isfinite(slope[i,j]) and valid else None
                        rows.append(record)
                    def stats(field):
                        a=[r for r in rows if r.get(field) is not None];w=sum(r['area_m2'] for r in a)
                        return {'mean':sum(r[field]*r['area_m2'] for r in a)/w if w else None,'valid_m2':w,'missing_m2':max(0,gm.area-w),'cells':len(a)}
                    raw=json.dumps(rows,allow_nan=False,sort_keys=True).encode()
                    (out/f'{kind}-{id}-cells.json').write_bytes(raw)
                    item.update(status='read_native_cells',asset=url,crs=str(ds.crs),transform=list(tr)[:6],nodata=ds.nodata,resolution=list(ds.res),cell_sha256=hashlib.sha256(raw).hexdigest(),total_m2=gm.area,value=stats('value'))
                    if kind=='dem':item['slope']=stats('slope_deg')
        except Exception as e:item.update(status='access_or_processing_error',error=err(e))
        write(out/'summary.json',report)
    for p in cache.values():p.unlink(missing_ok=True)
    return report
def infrastructure(geoms,out):
    from osm_context import fetch
    g=geoms['pilot'];pr=Transformer.from_crs('EPSG:4326','EPSG:32616',always_xy=True);gm=transform(pr.transform,g)
    # Geometry is already published in public repository SQL026; user authorized OSM context.
    result=fetch(g.bounds);write(out/'osm-context.geojson',result)
    groups={'roads':[],'roofs':[],'other':[]};length=[];counts=Counter()
    if result['status']=='complementary_unverified':
        for f in result['features']:
            prop=f['properties'];cat=prop['category'];geom=transform(pr.transform,shape(f['geometry'])).intersection(gm)
            if geom.is_empty:continue
            if cat in ('road_candidate','path_candidate'):
                counts['roads']+=1
                if geom.geom_type in ('Polygon','MultiPolygon'):groups['roads'].append(geom)
                else:length.append(geom)
            elif cat=='building_candidate':
                counts['roofs']+=1
                if geom.geom_type in ('Polygon','MultiPolygon'):groups['roofs'].append(geom)
            elif cat in ('parking_candidate','public_facility_candidate'):
                counts['other']+=1
                if geom.geom_type in ('Polygon','MultiPolygon'):groups['other'].append(geom)
    report={'pilot':'PILOT-10HA','status':result['status'],'source':'OSM complementary only; not official inventory','counts':dict(counts),'mapped_candidate_area_ha':{k:unary_union(v).area/10000 if v else None for k,v in groups.items()},'mapped_road_length_m':unary_union(length).length if length else None,'verified_area_ha':{k:None for k in groups},'note':'No inferred widths; mapped building footprints not measured roof area. No missing feature interpreted as absence. No subtraction from approved classes. Relations skipped by existing reader.'}
    # Official CNR service catalog, no assumed layer or inferred area.
    url='https://cloud.cnr.gob.sv/ArcGIS/rest/services/SVWGS84/MapOficial/MapServer'
    try:
        r=requests.get(url,params={'f':'json'},timeout=20);r.raise_for_status();d=r.json()
        write(out/'cnr-catalog.json',d);report['cnr']={'url':url,'status':'service_metadata_read' if 'layers' in d else 'service_error','layers':d.get('layers',[])}
    except Exception as e:report['cnr']={'url':url,'status':'access_error','error':err(e)}
    write(out/'summary.json',report);return report
def gedi(geoms,out,reg):
    import earthaccess,h5py
    from shapely import intersects_xy
    g=geoms['pilot'];report={'pilot':'PILOT-10HA','product':'GEDI02_B V003','window':['2024-01-01','2026-11-30'],'dictionary':'https://lpdaac.usgs.gov/documents/2438/gedi_l2b_v3_product_data_dictionary.html','status':'not_completed','granules':[],'rows':[]}
    try:
        # Existing bounded pilot acquisition; do not describe as exhaustive.
        limit=int(next(r['value'] for r in reg['atl08_read_parameters'] if r['parameter']=='candidate_limit'))
        response=requests.get('https://cmr.earthdata.nasa.gov/search/granules.json',params={'short_name':'GEDI02_B','version':'003','bounding_box':','.join(map(str,g.bounds)),'temporal':'2024-01-01T00:00:00Z,2026-11-30T23:59:59Z','page_size':limit+1},timeout=45);response.raise_for_status()
        entries=response.json()['feed']['entry'];report.update(catalog_returned=len(entries),truncated=len(entries)>limit,catalog_url=response.url)
        if entries and not earthaccess.login(strategy='environment',persist=False).authenticated:raise RuntimeError('Earthdata authentication failed')
        for e in entries[:limit]:
            item={'id':e['id'],'title':e.get('title'),'start':e.get('time_start'),'end':e.get('time_end')};report['granules'].append(item)
            try:
                urls=[l['href'] for l in e.get('links',[]) if not l.get('inherited') and urlsplit(l.get('href','')).scheme=='https' and (urlsplit(l.get('href','')).hostname or '').endswith('.nasa.gov') and urlsplit(l.get('href','')).path.lower().endswith('.h5')]
                if not urls:raise ValueError('No trusted HDF5 link')
                with tempfile.TemporaryDirectory() as d:
                    files=earthaccess.download([urls[0]],local_path=d,threads=1)
                    p=Path(files[0]);item.update(file=p.name,bytes=p.stat().st_size,sha256=digest(p))
                    with h5py.File(p,'r') as h:
                        for beam in h:
                            if not re.fullmatch(r'BEAM\d+',beam):continue
                            b=h[beam];keys=['lat_lowestmode','lon_lowestmode','cover','rch','l2b_quality_flag_rel3','geolocation/degrade_flag','shot_number','l2_algrunflag']
                            if not all(k in b for k in keys):raise ValueError('Required L2B V003 field missing: '+','.join(k for k in keys if k not in b))
                            lat,lon=(b[k][:] for k in keys[:2]);ix=np.flatnonzero(np.isfinite(lat)&np.isfinite(lon));ix=ix[intersects_xy(g,lon[ix],lat[ix])]
                            for j in ix:
                                cover,quality,degrade,shot,run=[b[k][j] for k in keys[2:] if k!='rch']
                                ds=b['rch'];n=len(lat)
                                if ds.shape==(n,101):height=ds[j,100]
                                elif ds.shape==(101,n):height=ds[100,j]
                                else:raise ValueError('Unexpected rch dimensions')
                                v=float(cover);h0=float(height)/100.0;good=bool(np.isfinite(v) and 0<=v<=1 and np.isfinite(h0) and 0<=h0<=213 and int(quality)==1 and int(degrade)==0 and int(run)==1)
                                report['rows'].append({'granule':e['id'],'beam':beam,'shot':str(shot),'lat':float(lat[j]),'lon':float(lon[j]),'cover_fraction':v if np.isfinite(v) and 0<=v<=1 else None,'rch100_m':h0 if np.isfinite(h0) and 0<=h0<=213 else None,'rch100_raw_cm':int(height),'quality':int(quality),'degrade':int(degrade),'algorithm_run':int(run),'status':'preliminary_candidate' if good else 'excluded'})
                    item['status']='processed'
            except Exception as ex:item.update(status='error',error=err(ex))
            write(out/'summary.json',report)
        report['status']='coverage_checked' if all(i.get('status')=='processed' for i in report['granules']) else 'partial_or_failed'
    except Exception as e:report.update(status='access_or_processing_error',error=err(e))
    report['counts']=dict(Counter(r['status'] for r in report['rows']));report['note']='Native GEDI shot centres only, not continuous coverage. Version-specific fields and quality; no shade inference or imputation. Existing candidate limit, report truncation.'
    write(out/'summary.json',report);return report
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--task',choices=['dem','occurrence','seasonality','gedi','infrastructure'],required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    geoms,reg=setup(a.input)
    result=gedi(geoms,a.out,reg) if a.task=='gedi' else infrastructure(geoms,a.out) if a.task=='infrastructure' else raster_task(geoms,a.out,a.task)
    print(json.dumps({k:v for k,v in result.items() if k not in ('polygons','rows','granules','assets')},ensure_ascii=False))
if __name__=='__main__':main()
