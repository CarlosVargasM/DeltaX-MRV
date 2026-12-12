"""Step 3: simplified classes; archived measurements and step-2 support only."""
import argparse,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from parameters import load
from missing_data import summarize
from crop_tree_residual import account_residual
from territorial_context import context_model

def main():
    ap=argparse.ArgumentParser()
    for k in ('input','step2','out'):ap.add_argument('--'+k,type=Path,required=True)
    ap.add_argument('--context',type=Path,help='Verified polygon context manifest; optional experimental comparison')
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    registry=load();mapping={r['original_label']:r['output_class'] for r in registry['crop_tree_reference_classes']}
    groups={r['output_class']:r['parent_class'] for r in registry['crop_tree_output_classes']}
    rules={r['parameter']:r['value'] for r in registry['crop_tree_simplified_rules']}
    if rules['method']!='grouped_reference_signatures':raise ValueError('Unexpected classification method')
    ext={r['id']:r for r in json.loads((a.input/'external-features.json').read_text()) if r['id']<1000 and r['status']=='usable' and r['properties'].get('original_label') in mapping}
    split=json.loads((a.input/'model.json').read_text())['split_ids']; parts=[[ext[i] for i in ids if i in ext] for ids in split]
    blocks=[{tuple(s['block']) for s in p} for p in parts]
    if any(blocks[i]&blocks[j] for i in range(3) for j in range(i)):raise ValueError('Spatial overlap')
    sig=json.loads((a.step2/'signatures.json').read_text()); raw=sig['signatures']; scale=np.array(sig['scale'])
    prototypes={name:{**r,'output_class':mapping[name],'parent_class':r['binary_class']} for name,r in raw.items()}
    for name,r in prototypes.items():
        if groups[r['output_class']]!=r['parent_class']:raise ValueError('Parent mismatch')
    residual=rules['residual']
    if groups[residual]!='residual' or any(r['output_class']==residual for r in prototypes.values()):raise ValueError('Residual must not have signatures')
    relevant={c for c,g in groups.items() if g!='residual'}
    supported={r['output_class'] for r in prototypes.values()}
    training_counts=Counter()
    for r in prototypes.values():training_counts[r['output_class']]+=r['n_polygons']
    context=None
    if a.context:context=context_model(registry['territorial_context_parameters'],json.loads(a.context.read_text()),parts[0],prototypes)
    def predict(v,group=None,values=None):
        ds=[(float(np.sum(((np.array(v)-r['mean'])/scale)**2))+(context[0](name,values) if context is not None and values is not None else 0),name) for name,r in prototypes.items() if group is None or r['parent_class']==group]
        if not ds:return None
        return prototypes[min(ds)[1]]['output_class']
    pilot=json.loads((a.input/'pilot-features.json').read_text()); old=json.loads((a.step2/'pilot-binary.json').read_text()); parents={(r['row'],r['col']):r for r in old['pixels']}
    pixels=[]
    for p in pilot['pixels']:
        parent=parents[(p['row'],p['col'])];group=parent['class']
        for k in ('area_m2','observed_m2','missing_m2'):
            if not math.isclose(p[k],parent[k],abs_tol=1e-6):raise ValueError('Step 2 support mismatch')
        if (group=='no_data') != (p['vector'] is None):raise ValueError('Step 2 missing data mismatch')
        cls='no_data' if group=='no_data' else predict(p['vector'],group,context[2] if context else None)
        pixels.append({**parent,'parent_class':group,'class':cls})
    if len(pixels)!=len(parents):raise ValueError('Pixel count mismatch')
    pixels,areas,parent_ha=account_residual(pixels,pilot['area_m2'],groups,residual)
    for g,ha in parent_ha.items():
        if not math.isclose(ha,old['areas'][g]['ha'],abs_tol=1e-8):raise ValueError('Step 2 area changed')
    def evaluate(ss,use_context=False):
        cm=Counter();predictions=[]
        for s in ss:
            expected=mapping[s['properties']['original_label']];weights=defaultdict(float)
            for p in s['pixels']:
                if p['vector'] is not None:weights[predict(p['vector'],values=context[1].get(str(s['id']),{}) if context and use_context else None) or residual]+=p['observed_m2']
            predicted=max(sorted(weights),key=weights.get);cm[expected+'->'+predicted]+=1
            predictions.append({'id':s['id'],'expected':expected,'predicted':predicted})
        n=len(ss)
        return {'n':n,'agreement':sum(v for k,v in cm.items() if k.split('->')[0]==k.split('->')[1])/n if n else None,'matrix':dict(cm),'reference_classes_tested':sorted({k.split('->')[0] for k in cm}),'predictions':predictions}
    summary={'status':'experimental_only','pilot':'PILOT-10HA','sql':'039','source':'MARN / CCAD-GIZ adaptation','areas':areas,'step2_parent_ha':parent_ha,'pixel_count':len(pixels),'training_counts':dict(training_counts),'unsupported_relevant_classes':sorted(relevant-supported),'residual_class':residual,'residual_requires_training':False,'validation':evaluate(parts[1],bool(context)),'test':evaluate(parts[2],bool(context)),'spectral_baseline_validation':evaluate(parts[1]),'spectral_baseline_test':evaluate(parts[2]),'territorial_context':context[3]() if context else {'status':'no_verified_context_supplied','activated':False},'scope_note':'Categorías de salida simplificadas; se conservan firmas espectrales diferenciadas. Bosques: superficie candidata, no inventario ni árboles de sombra dentro del café. Otras superficies es el área válida no seleccionada por las categorías relevantes; no requiere firmas propias. Cero residual es válido. Se mantiene el selector previo, sin umbrales nuevos; el prototipo más cercano no demuestra por sí solo la identidad en terreno. Concordancia retrospectiva por polígono, no exactitud general ni prueba independiente nueva.'}
    (a.out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));(a.out/'pixels.json').write_text(json.dumps(pixels,ensure_ascii=False,indent=2));(a.out/'signatures.json').write_text(json.dumps({'scale':scale.tolist(),'signatures':prototypes},ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
