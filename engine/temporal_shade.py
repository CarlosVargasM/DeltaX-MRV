"""Offline step 4 experiment: same-area three-date signatures and temporal slopes."""
import argparse, json, hashlib, math
from pathlib import Path
from collections import Counter
from datetime import date
import numpy as np
from affine import Affine
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
from cultivation_binary import cell, project, INDICES

LABELS={'Cafe bajo sombra':'cafe_bajo_sombra','Cafe sin sombra':'cafe_sin_sombra'}
def extract(folder):
    report=json.loads((folder/'spectral-territorial-report.json').read_text());g0=shape(report['aoi']);layers={};target=None;hashes=[]
    for s in sorted(report['results'],key=lambda q:q['datetime']):
        day=s['datetime'][:10]; ls={}
        for name in INDICES:
            item=s['indicators'][name]['pixel_audit'];p=folder/'pixel-evidence'/item['file'];h=hashlib.sha256(p.read_bytes()).hexdigest()
            if h!=item['sha256']:raise ValueError('Hash mismatch')
            hashes.append({'file':p.name,'sha256':h})
            with np.load(p,allow_pickle=False) as z:
                md=json.loads(z['metadata'].item());a=z['operational'].astype(float);inside=z['inside'].astype(bool)
                if md['scene']!=s['scene'] or md['indicator']!=name or a.shape!=tuple(md['grid_shape']) or np.any(np.isfinite(a)&((a<0)|~inside)):raise ValueError('Archive audit mismatch')
                if item['status']!='passed' and (np.isfinite(a).any() or any(item.get(k,0) for k in ('mask_mismatches','calculation_mismatches','mathematical_range_violations'))):raise ValueError('Actual audit failure')
                tr=Affine(*md['affine']);crs=md['crs']
                if name=='NDRE' and target is None:target=(tr,crs)
                ls[name]=(a,tr,crs)
        if day in layers:raise ValueError('Duplicate date')
        layers[day]=ls
    if len(layers)!=3:raise ValueError('Expected three archived dates')
    tr,crs=target;g=project(g0,'EPSG:4326',crs);inv=~tr;l,b,r,t=g.bounds;x0,y0=inv*(l,t);x1,y1=inv*(r,b)
    trees={}
    for d,ls in layers.items():
        trees[d]={}
        for name,(a,src,scrs) in ls.items():
            polys=[];vals=[]
            for y,x in np.argwhere(np.isfinite(a)):
                q=project(cell(src,int(x),int(y)),scrs,crs).intersection(g)
                if q.area>0:polys.append(q);vals.append(float(a[y,x]))
            trees[d][name]=(polys,vals,STRtree(polys))
    rows=[]
    for y in range(math.floor(y0),math.ceil(y1)):
        for x in range(math.floor(x0),math.ceil(x1)):
            q=cell(tr,x,y).intersection(g)
            if q.area<=0:continue
            pieces={};common=q
            for d,ls in trees.items():
                pieces[d]={}
                for name,(polys,vals,tree) in ls.items():
                    p=[(polys[i].intersection(q),vals[i]) for i in tree.query(q,predicate='intersects')];pieces[d][name]=p
                    common=common.intersection(unary_union([z for z,v in p]))
                    if common.area<=0:break
                if common.area<=0:break
            row={'row':y,'col':x,'area_m2':q.area,'matched_m2':common.area,'series':None}
            if common.area>0:
                vs=[]
                for d in layers:
                    vec=[]
                    for name in INDICES:
                        ws=[(z.intersection(common).area,v) for z,v in pieces[d][name]]
                        vec.append(sum(w*v for w,v in ws)/sum(w for w,v in ws))
                    vs.append(vec)
                row['series']=vs
            rows.append(row)
    if not math.isclose(sum(r['area_m2'] for r in rows),g.area,abs_tol=1e-5):raise ValueError('Geometry mismatch')
    return {'dates':list(layers),'rows':rows,'hashes':hashes,'crs':crs}

def features(row,dates,method):
    a=np.array(row['series']); t=np.array([(date.fromisoformat(d)-date.fromisoformat(dates[0])).days for d in dates],float)
    if method=='mean':return a.mean(axis=0)
    if method=='three_dates':return a.ravel()
    if method=='mean_and_slope':return np.r_[a.mean(axis=0),((t-t.mean())[:,None]*a).sum(axis=0)/((t-t.mean())**2).sum()]
    raise ValueError(method)

def run(root,binary,step3,step4,out):
    out.mkdir(parents=True,exist_ok=True)
    prior=json.loads((step4/'pixels.json').read_text()); old=json.loads((step4/'summary.json').read_text()); refs0=json.loads((binary/'external-features.json').read_text());split=json.loads((binary/'model.json').read_text())['split_ids'];refs={r['id']:r for r in refs0 if r['status']=='usable' and r['properties'].get('original_label') in LABELS};
    data={str(i):extract(root/'external'/f'sample-{i:03d}') for i in sorted(refs)};data['pilot']=extract(root/'pilot');(out/'temporal_features.json').write_text(json.dumps(data,allow_nan=False))
    pilot={ (r['row'],r['col']):r for r in data['pilot']['rows']}; matched=sum(pilot[(r['row'],r['col'])]['matched_m2'] for r in prior)
    for r in prior:
        p=pilot[(r['row'],r['col'])]
        if not math.isclose(p['area_m2'],r['area_m2'],abs_tol=1e-6) or p['matched_m2']>r['observed_m2']+1e-6:raise ValueError('Support mismatch')
    train=[i for i in split[0] if i in refs];val=[i for i in split[1] if i in refs];test=[i for i in split[2] if i in refs]
    def fit_predict(method):
        means={};weights={};counts={}
        for i in train:
            s=data[str(i)];rows=[r for r in s['rows'] if r['series'] is not None];w=[r['matched_m2'] for r in rows]
            if not w:continue
            means[i]=np.average([features(r,s['dates'],method) for r in rows],axis=0,weights=w)
        scale=np.std(list(means.values()),axis=0);scale[scale==0]=1
        centers={c:np.mean([m for i,m in means.items() if LABELS[refs[i]['properties']['original_label']]==c],axis=0) for c in LABELS.values()}
        def pred(r,dates):
            v=features(r,dates,method);return min(centers,key=lambda c:(float(np.sum(((v-centers[c])/scale)**2)),c))
        def evaluate(ids):
            records=[]
            for i in ids:
                s=data[str(i)];w=Counter()
                for r in s['rows']:
                    if r['series'] is not None:w[pred(r,s['dates'])]+=r['matched_m2']
                if not w:continue
                expected=LABELS[refs[i]['properties']['original_label']];records.append({'id':i,'expected':expected,'predicted':max(sorted(w),key=w.get),'matched_m2':sum(w.values())})
            return {'n':len(records),'correct':sum(x['expected']==x['predicted'] for x in records),'agreement':sum(x['expected']==x['predicted'] for x in records)/len(records) if records else None,'predictions':records}
        pix=[];tot=Counter();unchanged=Counter()
        for r in prior:
            p=pilot[(r['row'],r['col'])];m=p['matched_m2'];remainder=max(0,r['observed_m2']-m);c=pred(p,data['pilot']['dates']) if m>0 else None
            if c:tot[c]+=m
            unchanged[r['shade_class']]+=remainder
            pix.append({'row':r['row'],'col':r['col'],'matched_m2':m,'temporal_class':c,'unassessed_temporal_m2':remainder,'previous_class':r['shade_class']})
        if not math.isclose(sum(tot.values())+sum(unchanged.values()),old['coffee_area_ha']*10000,abs_tol=1e-5):raise ValueError('Coffee closure mismatch')
        (out/f'pixels-{method}.json').write_text(json.dumps(pix,allow_nan=False))
        return {'training_ids':list(means),'scale':scale.tolist(),'centers':{k:v.tolist() for k,v in centers.items()},'validation':evaluate(val),'test':evaluate(test),'matched_ha':{k:v/10000 for k,v in tot.items()},'not_assessed_temporal_ha':sum(unchanged.values())/10000,'previous_class_retained_ha':{k:v/10000 for k,v in unchanged.items()}}
    result={'status':'experimental_only','pilot':'PILOT-10HA','coffee_area_ha':old['coffee_area_ha'],'coffee_cells':len(prior),'pilot_dates':data['pilot']['dates'],'source_files_verified':sum(len(s['hashes']) for s in data.values()),'matched_ha':matched/10000,'reference_support':{str(i):{'dates':s['dates'],'matched_m2':sum(r['matched_m2'] for r in s['rows'])} for i,s in data.items() if i!='pilot'},'original_validation':old['validation'],'experiments':{m:fit_predict(m) for m in ('mean','mean_and_slope','three_dates')},'note':'Only area observed in all six indicators at all three dates is classified by the temporal experiment. Signed slopes are temporal differences, not negative spectral index observations. No imputation; unmatched observed area retains previous experimental class separately. Same historical split, no independent test coffee references. No change to steps 1–3.'}
    (out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','binary','step3','step4','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();run(a.root,a.binary,a.step3,a.step4,a.out)
