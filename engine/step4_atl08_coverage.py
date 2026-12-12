"""Acquire existing NASA ATL08 V7 structure data for exact step-4 geometries."""
import json, hashlib, tempfile
from pathlib import Path
from collections import Counter
from urllib.parse import urlsplit
from datetime import datetime, timezone
import earthaccess, h5py
from shapely.geometry import shape
from parameters import load
from lidar import discover
from atl08_geosegments import extract, P

def main():
    reg=load()
    pilot=next(r for r in reg['pilot_scope'] if r['code']=='PILOT-10HA')
    refs=[r for r in json.loads(Path('input/external-features.json').read_text()) if r['status']=='usable' and r['properties'].get('original_label') in ('Cafe bajo sombra','Cafe sin sombra')]
    ids=['PILOT-10HA']+[str(r['id']) for r in refs]
    geoms=[shape(json.loads(pilot['geometry_geojson']))]+[shape(r['geometry']) for r in refs]
    report={'pilot':'PILOT-10HA','product':'ATL08 V7','source':'NASA NSIDC','queries':[],'granules':[],'rows':[],'status':'not_completed','retrieved_at':datetime.now(timezone.utc).isoformat(),'window':['2024-01-01','2026-11-30'],'reference_ids':ids[1:]}
    try:
        if not earthaccess.login(strategy='environment',persist=False).authenticated:raise RuntimeError('Earthdata authentication failed')
        report['authentication']='success'
        candidates={}
        limit=int(P['candidate_limit'])
        for id,g in zip(ids,geoms):
            try:
                q=discover(g.__geo_interface__,*report['window'],'ATL08_V7',limit+1)
                rows=q['granules']
                report['queries'].append({'id':id,'status':'success','returned':len(rows),'truncated':len(rows)>limit,'query_url':q['query_url'],'granule_ids':[r['id'] for r in rows[:limit]]})
                for r in rows[:limit]:candidates[r['id']]=r
            except Exception as e:report['queries'].append({'id':id,'status':'failed','error_type':type(e).__name__})
        for id,r in candidates.items():
            item={'id':id,'start':r['start'],'end':r['end'],'status':'pending'}
            report['granules'].append(item)
            try:
                urls=[u for u in r['links'] if urlsplit(u).scheme=='https' and (urlsplit(u).hostname or '').endswith(('.nasa.gov','.nsidc.org')) and urlsplit(u).path.lower().endswith(('.h5','.hdf5'))]
                if not urls:raise RuntimeError('No trusted HDF5 link')
                with tempfile.TemporaryDirectory() as d:
                    files=earthaccess.download([urls[0]],local_path=d,provider=id.split('-',1)[-1],threads=1)
                    path=Path(files[0])
                    if not h5py.is_hdf5(path):raise ValueError('Invalid HDF5')
                    with path.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
                    rows,schema=extract(path,geoms,ids)
                    report['rows'].extend(rows)
                    item.update(status='processed',file=path.name,sha256=sha,bytes=path.stat().st_size,schema=schema,matching_rows=len(rows))
            except Exception as e:item.update(status='failed',error_type=type(e).__name__)
        report['status']='coverage_checked' if all(q['status']=='success' for q in report['queries']) and all(g['status']=='processed' for g in report['granules']) else 'partial_or_failed'
    finally:
        report['native_candidates_by_polygon']=dict(Counter(i for r in report['rows'] if r['status']=='preliminary_candidate' for i in r['parcel_ids']))
        report['note']='Historical ATL08 point/segment coverage only; no extrapolation, no automatic shade assignment. Missing candidates are not zero tree height. Catalog truncation and failed downloads are separately recorded.'
        Path('step4-atl08-coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
        print(json.dumps({k:v for k,v in report.items() if k not in ('rows','granules')},ensure_ascii=False))
if __name__=='__main__':main()
