"""Shared territorial covariates, no species rules or missing-data imputation."""
import math
import numpy as np

def context_model(registry, data, train, prototypes):
    features={r['feature']:r for r in registry}
    sources=data['sources']
    for f,meta in sources.items():
        if f not in features or meta.get('source')!=features[f]['source'] or not meta.get('version') or not meta.get('sha256') or len(meta['sha256'])!=64 or any(x not in '0123456789abcdef' for x in meta['sha256'].lower()):
            raise ValueError('Unverified context provenance: '+f)
        if not meta.get('authorized_use') or not meta.get('support'):
            raise ValueError('Context license/support missing: '+f)
    def checked(v):
        out={}
        for f,x in v.items():
            if f not in sources:raise ValueError('Context source missing: '+f)
            if x is None:continue
            if not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x):raise ValueError('Invalid context number')
            if f=='water_occurrence' and not 0<=x<=100:raise ValueError('Water occurrence range')
            if f=='water_seasonality' and not 0<=x<=12:raise ValueError('Seasonality range')
            if f=='slope' and not 0<=x<=90:raise ValueError('Slope range')
            if f=='coast_distance' and x<0:raise ValueError('Distance range')
            out[f]=float(x)
        return out
    refs={str(k):checked(v) for k,v in data['references'].items()}
    pilot=checked(data['pilot'])
    by={name:[] for name in prototypes}
    for s in train:
        name=s['properties']['original_label']
        if name in by:by[name].append(refs.get(str(s['id']),{}))
    # Equal polygon weighting; identical variables for all candidate signatures.
    selected=[];centers={name:{} for name in prototypes};scales={}
    for f in sorted(sources):
        if any(not vs or any(f not in v for v in vs) for vs in by.values()):continue
        vals=[v[f] for vs in by.values() for v in vs]
        sd=float(np.std(vals))
        if sd==0:continue
        selected.append(f);scales[f]=sd
        for name,vs in by.items():centers[name][f]=float(np.mean([v[f] for v in vs]))
    def adjustment(name,values):
        return sum(((values[f]-centers[name][f])/scales[f])**2 for f in selected if f in values)
    def describe():
        return {'support':'polygon-level context; identical for pixels in that polygon','trained_features':selected,'pilot_features':[f for f in selected if f in pilot],'omitted_training_features':sorted(set(sources)-set(selected)),'source_metadata':sources,'training_only_scales':scales,'training_only_centers':centers,'missing_policy':'omit for every candidate, never impute','class_specific_filters':False}
    return adjustment,refs,pilot,describe
