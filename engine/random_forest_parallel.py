"""Parallel research: same archived scene support, no changes to original results."""
import argparse, json, math, hashlib, csv
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
from affine import Affine
from shapely.geometry import shape
from shapely.ops import unary_union
from shapely.strtree import STRtree
from sklearn.ensemble import RandomForestClassifier
from cultivation_binary import cell, project, classify
from cultivation_satellite import INDICES

CLASSES=('cultivated','noncultivated')
def read(path): return json.loads(path.read_text())
def find(root,name):
    paths=list(root.rglob(name))
    if len(paths)!=1: raise ValueError((name,len(paths)))
    return read(paths[0])
def train(root):
    model=find(root,'model.json')
    samples={s['id']:s for s in find(root,'external-features.json') if s['status']=='usable'}
    parts=[[samples[i] for i in ids] for ids in model['split_ids']]
    blocks=[{tuple(s['block']) for s in p} for p in parts]
    assert not any(blocks[i]&blocks[j] for i in range(3) for j in range(i))
    x=[];y=[];w=[];counts=Counter(s['properties']['candidate_class'] for s in parts[0])
    for s in parts[0]:
        label=s['properties']['candidate_class']
        for v in s['vectors']:
            x.append(v);y.append(label);w.append(1/(2*counts[label]*len(s['vectors'])))
    rf=RandomForestClassifier(n_estimators=100,random_state=42,max_features='sqrt',n_jobs=2)
    rf.fit(x,y,sample_weight=np.array(w)*len(w))
    return model,rf
def layers(root,scene,g0):
    raw={}
    for name in INDICES:
        audit=scene['indicators'][name]['pixel_audit'];p=root/'pixel-evidence'/audit['file']
        if hashlib.sha256(p.read_bytes()).hexdigest()!=audit['sha256'] or audit['status']!='passed':raise ValueError('Invalid source evidence')
        with np.load(p,allow_pickle=False) as z:
            m=json.loads(z['metadata'].item());a=z['operational'].astype(float);inside=z['inside'].astype(bool)
            if m['scene']!=scene['scene'] or m['indicator']!=name or np.any(np.isfinite(a)&((a<0)|~inside)):raise ValueError('Invalid operational data')
            raw[name]=(a,Affine(*m['affine']),m['crs'])
    _,tr,crs=raw['NDRE'];g=project(g0,'EPSG:4326',crs);trees={}
    for name,(a,src,scrs) in raw.items():
        polys=[];vals=[]
        for y,x in np.argwhere(np.isfinite(a)):
            q=project(cell(src,int(x),int(y)),scrs,crs).intersection(g)
            if q.area>0:polys.append(q);vals.append(float(a[y,x]))
        trees[name]=(polys,vals,STRtree(polys))
    return g,tr,crs,trees
def scene_rows(root,scene,g0):
    g,tr,crs,trees=layers(root,scene,g0);inv=~tr
    l,b,r,t=g.bounds;x0,y0=inv*(l,t);x1,y1=inv*(r,b);rows=[];support={}
    for y in range(math.floor(y0),math.ceil(y1)):
        for x in range(math.floor(x0),math.ceil(x1)):
            q=cell(tr,x,y).intersection(g)
            if q.area<=0:continue
            pieces={name:[(polys[i].intersection(q),vals[i]) for i in tree.query(q,predicate='intersects')] for name,(polys,vals,tree) in trees.items()}
            common=q
            for name in INDICES:
                common=common.intersection(unary_union([p for p,v in pieces[name]]))
                if common.area<=0:break
            a=common.area;v=None;parts={}
            if a>0:
                parts={name:[(p.intersection(common),v) for p,v in pieces[name] if p.intersection(common).area>0] for name in INDICES}
                v=[sum(p.area*z for p,z in parts[name])/sum(p.area for p,z in parts[name]) for name in INDICES]
                support[(y,x)]=parts
            rows.append({'row':y,'col':x,'area_m2':q.area,'observed_m2':a,'missing_m2':q.area-a,'vector':v})
    assert math.isclose(sum(r['area_m2'] for r in rows),g.area,abs_tol=.1)
    return rows,support,g.area,crs
def summarize(rows,support,area):
    out={};mass_parts=[]
    for label in CLASSES:
        selected=[r for r in rows if r['class']==label]
        a=sum(r['observed_m2'] for r in selected)/10000
        stats={};biomass=0.;ba=0.
        for name in INDICES:
            pieces=[(p,z) for r in selected for p,z in support[(r['row'],r['col'])][name]]
            weight=sum(p.area for p,z in pieces)
            stats[name]={'mean':sum(p.area*z for p,z in pieces)/weight if weight else None,'min':min((z for p,z in pieces),default=None),'max':max((z for p,z in pieces),default=None),'observed_ha':weight/10000}
            if name=='NDVI':
                for p,z in pieces:
                    density=(z-.2)*80
                    if density>=0:
                        ba+=p.area/10000;biomass+=density*p.area/10000;mass_parts.append((p,density,label))
        out[label]={'area_ha':a,'indices':stats,'biomass_valid_ha':ba,'biomass_t':biomass if ba else None,'agbd_t_ha':biomass/ba if ba else None,'carbon_t':biomass*.47 if ba else None,'co2_t':biomass*.47*44/12 if ba else None}
    out['no_data']={'area_ha':sum(r['missing_m2'] for r in rows)/10000}
    assert math.isclose(sum(v['area_ha'] for v in out.values()),area/10000,abs_tol=.0001)
    return out,mass_parts
def change(prev,now):
    if not prev or not now:return None
    tree=STRtree([p for p,d,l in prev]);out=defaultdict(lambda:[0.,0.,0.])
    for p,d,l in now:
        for i in tree.query(p,predicate='intersects'):
            q,d0,l0=prev[i];a=p.intersection(q).area/10000
            if a<=0:continue
            for k in ('all_common',l if l==l0 else 'changed_class'):
                out[k][0]+=a;out[k][1]+=d0*a;out[k][2]+=d*a
    return {k:{'common_ha':a,'initial_biomass_t':b,'final_biomass_t':c,'delta_biomass_t':c-b,'delta_co2_t':(c-b)*.47*44/12,'delta_biomass_pct':100*(c-b)/b if b else None} for k,(a,b,c) in out.items()}
def main():
    ap=argparse.ArgumentParser()
    for k in ('monthly','training','out'):ap.add_argument('--'+k,type=Path,required=True)
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    model,rf=train(args.training);report=read(args.monthly/'spectral-territorial-report.json')
    original=read(args.monthly/'pilot10-monthly-results.json');g0=shape(report['aoi'])
    bymonth={s['datetime'][:7]:s for s in report['results']};out=[];previous={}
    from parameters import load
    cfg={r['parameter']:r['value'] for r in load()['cultivation_binary_parameters']}
    for m in original['months']:
        month=m['month'];result={'month':month,'original':m,'status':'no_data','classification':None}
        if month not in bymonth:
            previous={};out.append(result);continue
        try:
            scene=bymonth[month];rows,support,area,crs=scene_rows(args.monthly,scene,g0)
            base=classify(rows,np.array(model['weights']),model['intercept'],model['decision_probability'],int(cfg['majority_window']),float(cfg['protect_margin']),model['filter'])
            new=[dict(r) for r in rows];ids=[i for i,r in enumerate(new) if r['vector'] is not None]
            if ids:
                ps=rf.predict_proba([new[i]['vector'] for i in ids])[:,list(rf.classes_).index('cultivated')]
                for i,p in zip(ids,ps):new[i]['class']='cultivated' if p>=.5 else 'noncultivated'
            for r in new:
                if r['vector'] is None:r['class']='no_data'
            results={}
            for key,rs in [('baseline_classifier',base),('random_forest',new)]:
                summary,parts=summarize(rs,support,area)
                old=previous.get(key)
                results[key]={'classes':summary,'temporal_change':change(old[1],parts) if old and old[0]==crs else None}
                previous[key]=(crs,parts)
            def diff(a,b):
                if isinstance(a,dict) and isinstance(b,dict):
                    return {k:diff(a[k],b[k]) for k in a.keys()&b.keys()}
                if a is None or b is None:return None
                return b-a if isinstance(a,(float,int)) and isinstance(b,(float,int)) else None
            differences={label:diff(results['baseline_classifier']['classes'][label],results['random_forest']['classes'][label]) for label in (*CLASSES,'no_data')}
            result.update(status='experimental',scene=scene['scene'],date=scene['datetime'][:10],classification=results,difference_rf_minus_baseline=differences)
        except Exception as e:
            result.update(status='error',reason=str(e));previous={}
        out.append(result)
    payload={'status':'experimental_only','training_run':46905107506,'model':'SQL056 v2 unchanged','note':'Six-index joint support; original totals preserved; noncultivated is not zero biomass. Monthly snapshots use historical multitemporal training; accuracy transfer unverified. No species, infrastructure, credit or revenue estimates without verified inputs.','months':out}
    (args.out/'parallel-results.json').write_text(json.dumps(payload,indent=2,allow_nan=False))
    with (args.out/'parallel-results.csv').open('w') as f:
        fields=['month','status','method','class','area_ha','biomass_valid_ha','agbd_t_ha','biomass_t','carbon_t','co2_t']+[n+'_'+s for n in INDICES for s in ('mean','min','max')]
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for m in out:
            for method,v in (m['classification'] or {}).items():
                for label,d in v['classes'].items():
                    row={k:d.get(k) for k in fields};row.update(month=m['month'],status=m['status'],method=method,**{'class':label})
                    for n,ss in d.get('indices',{}).items():
                        for s in ('mean','min','max'):row[n+'_'+s]=ss[s]
                    w.writerow(row)
    print('RF_MONTHS',json.dumps([(m['month'],m['status']) for m in out]))
if __name__=='__main__':main()
