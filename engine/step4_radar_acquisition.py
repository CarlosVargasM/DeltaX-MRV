"""Step 4 radar acquisition, exact archived coffee-reference polygons and pilot."""
import argparse,json
from pathlib import Path
from datetime import date,timedelta
from parameters import load
from radar_rtc_pilot import main as acquire, P

def inputs(folder):
    reg=load()
    pilot=next(r for r in reg['pilot_scope'] if r['code']=='PILOT-10HA')
    data=json.loads((folder/'pilot-features.json').read_text())
    refs=[r for r in json.loads((folder/'external-features.json').read_text()) if r['status']=='usable' and r['properties'].get('original_label') in ('Cafe bajo sombra','Cafe sin sombra')]
    rows=[{'id':'PILOT-10HA','geometry':json.loads(pilot['geometry_geojson']),'dates':data['dates']}]+refs
    for r in rows:
        dates=sorted(date.fromisoformat(d) for d in r['dates'])
        if not dates:raise ValueError('Missing archived scene dates')
        yield {'id':str(r['id']),'geometry':r['geometry']},dates[0],dates[-1]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--ids',nargs='+',help='Only missing reference IDs')
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    plan=list(inputs(a.input))
    if a.ids:
        if not set(a.ids)<={f['id'] for f,_,_ in plan}:raise ValueError('Unknown reference ID')
        plan=[r for r in plan if r[0]['id'] in a.ids]
    sign_cache={}
    report={'pilot':'PILOT-10HA','scope':'Step 4 coffee radar acquisition only','source':'SQL010 Sentinel-1 RTC / NASA OPERA catalog','targets':[],'classification_executed':False,'quality':'Preliminary; radar geometry and local calibration controls remain required. Radar is not shade directly.'}
    for f,first,last in plan:
        rec={'id':f['id'],'first_optical_scene':str(first),'last_optical_scene':str(last),'status':'pending'}
        report['targets'].append(rec)
        folder=a.out/f['id']
        try:
            acquire(feature=f,start=first,target=last,out=folder,sign_cache=sign_cache)
            r=json.loads((folder/'summary.json').read_text())
            rec.update(status=r['status'],valid_pairs=r.get('valid_pairs'),catalogs=r.get('catalogs'),scene=r.get('scene'),rate_limited=r.get('rate_limited',False))
        except Exception as e:rec.update(status='processing_error',error_type=type(e).__name__)
        (a.out/'coverage.json').write_text(json.dumps(report,indent=2,allow_nan=False))
        if rec.get('rate_limited'):break
    print(json.dumps(report,allow_nan=False))
if __name__=='__main__':main()
