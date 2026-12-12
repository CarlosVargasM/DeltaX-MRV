"""Offline comparison: existing temporal coffee signatures + archived positive RTC VV/VH.
Native radar-cell intersections with the previously valid optical support; no new index computations.
"""
import argparse,csv,hashlib,io,json,math,zipfile
from collections import Counter
from datetime import date
from pathlib import Path
import numpy as np
from affine import Affine
from pyproj import Transformer
from shapely.geometry import Polygon,box,shape
from shapely.ops import transform,unary_union
from shapely.strtree import STRtree
LABELS={'Cafe bajo sombra':'cafe_bajo_sombra','Cafe sin sombra':'cafe_sin_sombra'}
def project(g,src,dst):
    return g if src==dst else transform(Transformer.from_crs(src,dst,always_xy=True).transform,g)
def cell(tr,x,y):return Polygon([tr*(x,y),tr*(x+1,y),tr*(x+1,y+1),tr*(x,y+1)])
def supports(folder):
    r=json.loads((folder/'spectral-territorial-report.json').read_text());target=None;layers=[]
    for s in sorted(r['results'],key=lambda q:q['datetime']):
        for k,it in s['indicators'].items():
            au=it['pixel_audit'];p=folder/'pixel-evidence'/au['file'];raw=p.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=au['sha256']:raise ValueError('Optical hash mismatch')
            with np.load(io.BytesIO(raw),allow_pickle=False) as z:
                md=json.loads(z['metadata'].item());valid=np.isfinite(z['operational']);tr=Affine(*md['affine']);crs=md['crs']
                if np.any(valid&((z['operational']<0)|~z['inside'])):raise ValueError('Optical mask mismatch')
                if k=='NDRE' and target is None:target=(tr,crs)
                layers.append((tr,crs,valid))
    t,crs=target;g=project(shape(r['aoi']),'EPSG:4326',crs);common=g
    for tr,src,valid in layers:
        # Union of native valid footprints, rather than interpolating the underlying values.
        polys=[cell(tr,int(x),int(y)) for y,x in np.argwhere(valid)]
        common=common.intersection(project(unary_union(polys),src,crs))
    return t,crs,g,common

def temporal(r,dates):
    a=np.array(r['series']);t=np.array([(date.fromisoformat(x)-date.fromisoformat(dates[0])).days for x in dates],float)
    return np.r_[a.mean(axis=0),((t-t.mean())[:,None]*a).sum(axis=0)/((t-t.mean())**2).sum()]

def main(a):
    a.out.mkdir(parents=True,exist_ok=True);d=json.loads(a.temporal.read_text());prior=json.loads(a.prior.read_text());prev={(r['row'],r['col']):r for r in prior};
    with zipfile.ZipFile(a.binary) as z:
        refs={str(r['id']):r for r in json.loads(z.read('external-features.json')) if r['status']=='usable' and r['properties'].get('original_label') in LABELS};split=json.loads(z.read('model.json'))['split_ids']
    z1=zipfile.ZipFile(a.radar);z2=zipfile.ZipFile(a.retry);obs={};manifest={}
    for key,s in d.items():
        id='PILOT-10HA' if key=='pilot' else key; z=z1 if id+'/rtc-pixels.csv' in z1.namelist() else z2
        summary=json.loads(z.read(id+'/summary.json'));raw=z.read(id+'/rtc-pixels.csv');rr=list(csv.DictReader(io.StringIO(raw.decode())))
        t,crs,g,common=supports(a.root/('pilot' if key=='pilot' else f'external/sample-{int(key):03d}'))
        if s['crs']!=crs:raise ValueError('Optical grid mismatch')
        pol=[];values=[];seen=set();spacing=summary['native_pixel_spacing_m'];sx,sy=spacing
        for r in rr:
            if r['quality']!='preliminary':continue
            x,y=float(r['x']),float(r['y']);pair=np.array([float(r['vv_linear']),float(r['vh_linear'])]);
            if not np.all(np.isfinite(pair)&(pair>0)) or (x,y) in seen or r['scene']!=summary['scene']:raise ValueError('Radar evidence mismatch')
            seen.add((x,y));q=project(box(x-sx/2,y-sy/2,x+sx/2,y+sy/2),r['crs'],crs);pol.append(q);values.append(pair)
        if len(pol)!=summary['valid_pairs']:raise ValueError('Radar pair count mismatch')
        tree=STRtree(pol);rows=[]
        for r in s['rows']:
            if r['series'] is None:continue
            k=(r['row'],r['col']); q=cell(t,k[1],k[0]).intersection(common)
            if not math.isclose(q.area,r['matched_m2'],abs_tol=1e-4):raise ValueError(f'Optical support mismatch {id} {k}: {q.area} {r["matched_m2"]}')
            if key=='pilot' and k not in prev:continue
            pieces=[(q.intersection(pol[i]),values[i]) for i in tree.query(q,predicate='intersects')];pieces=[(h,v) for h,v in pieces if h.area>0]
            area=sum(h.area for h,v in pieces)
            if area<=0:continue
            joint=unary_union([h for h,v in pieces]).area
            if not math.isclose(joint,area,abs_tol=1e-4) or joint>q.area+1e-4:raise ValueError('Overlapping radar cells')
            rad=np.average([v for h,v in pieces],axis=0,weights=[h.area for h,v in pieces]);temp=temporal(r,s['dates'])
            rows.append({'row':k[0],'col':k[1],'joint_m2':joint,'optical_m2':r['matched_m2'],'temporal':temp.tolist(),'radar_vv_vh':rad.tolist()})
        obs[key]=rows;manifest[key]={'scene':summary['scene'],'valid_pairs':len(pol),'joint_m2':sum(r['joint_m2'] for r in rows),'csv_sha256':hashlib.sha256(raw).hexdigest()}
    train=[str(i) for i in split[0] if str(i) in refs];val=[str(i) for i in split[1] if str(i) in refs]
    def compare(combined):
        def vector(r):return np.r_[r['temporal'],r['radar_vv_vh']] if combined else np.array(r['temporal'])
        means={i:np.average([vector(r) for r in obs[i]],axis=0,weights=[r['joint_m2'] for r in obs[i]]) for i in train}
        scale=np.std(list(means.values()),axis=0);scale[scale==0]=1
        centers={c:np.mean([m for i,m in means.items() if LABELS[refs[i]['properties']['original_label']]==c],axis=0) for c in LABELS.values()}
        def pred(r):return min(centers,key=lambda c:(float(np.sum(((vector(r)-centers[c])/scale)**2)),c))
        ev=[]
        for i in val:
            w=Counter()
            for r in obs[i]:w[pred(r)]+=r['joint_m2']
            ev.append({'id':i,'expected':LABELS[refs[i]['properties']['original_label']],'predicted':max(sorted(w),key=w.get),'joint_m2':sum(w.values())})
        areas=Counter();pix=[];total=sum(r['matched_m2'] for r in prior);matched=0.
        for r in obs['pilot']:
            c=pred(r);areas[c]+=r['joint_m2'];matched+=r['joint_m2'];pix.append({**r,'shade_class':c})
        rem=total-matched
        if rem< -1e-4:raise ValueError('Area excess')
        return {'correct':sum(r['expected']==r['predicted'] for r in ev),'n':len(ev),'predictions':ev,'classified_ha':{c:areas[c]/10000 for c in LABELS.values()},'unassessed_joint_ha':max(0,rem)/10000,'joint_ha':matched/10000,'scale':scale.tolist(),'centers':{k:v.tolist() for k,v in centers.items()}},pix
    b,_=compare(False);c,pix=compare(True)
    summary={'pilot':'PILOT-10HA','status':'experimental_only','train_ids':train,'validation_ids':val,'test_n':0,'coffee_ha':sum(r['matched_m2'] for r in prior)/10000,'native_radar_pairs':sum(x['valid_pairs'] for x in manifest.values()),'reference_radar_pairs':sum(x['valid_pairs'] for k,x in manifest.items() if k!='pilot'),'manifest':manifest,'temporal_on_joint_support':b,'combined_temporal_vv_vh':c,'note':'Radar means on joint native support; previously computed temporal features remain cell-level features. No radar geometry quality verification beyond preliminary source checks. No imputation, no new thresholds, no independent holdout test. Compare same four historical validation polygons, not a production accuracy claim.'}
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False));(a.out/'pixels.json').write_text(json.dumps(pix,indent=2,allow_nan=False));(a.out/'joined-features.json').write_text(json.dumps(obs,allow_nan=False));print(json.dumps(summary,indent=2,allow_nan=False))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','temporal','prior','binary','radar','retry','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
