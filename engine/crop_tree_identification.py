"""Step 3 experimental identification, reusing archived signatures and valid pixels."""
import argparse,json,math
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from parameters import load
from missing_data import summarize

def main():
    ap=argparse.ArgumentParser()
    for k in ('input','step2','out'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    registry=load()['crop_tree_reference_classes']
    mapping={r['original_label']:r['output_class'] for r in registry}
    sig=json.loads((a.step2/'signatures.json').read_text()); prototypes=sig['signatures']; scale=np.array(sig['scale'])
    if set(prototypes)-set(mapping):raise ValueError('Unregistered reference class')
    def predict(v,group=None):
        ds=[(float(np.linalg.norm((np.array(v)-r['mean'])/scale)),name) for name,r in prototypes.items() if group is None or r['binary_class']==group]
        if not ds:raise ValueError('No matching group signature')
        return mapping[min(ds)[1]]
    pilot=json.loads((a.input/'pilot-features.json').read_text()); old=json.loads((a.step2/'pilot-binary.json').read_text()); parents={(r['row'],r['col']):r for r in old['pixels']}
    pixels=[]
    for p in pilot['pixels']:
        parent=parents[(p['row'],p['col'])];group=parent['class']
        for k in ('area_m2','observed_m2','missing_m2'):
            if not math.isclose(p[k],parent[k],abs_tol=1e-6):raise ValueError('Step 2 support mismatch')
        if (group=='no_data') != (p['vector'] is None):raise ValueError('Step 2 missing data mismatch')
        cls='no_data' if group=='no_data' else predict(p['vector'],group)
        pixels.append({**parent,'parent_class':group,'class':cls})
    classes=tuple(sorted(set(mapping.values())));areas=summarize(pixels,pilot['area_m2'],classes)
    ext={r['id']:r for r in json.loads((a.input/'external-features.json').read_text()) if r['id']<1000 and r['status']=='usable'}
    split=json.loads((a.input/'model.json').read_text())['split_ids']
    def evaluate(ids):
        cm=Counter();n=0
        for i in ids:
            if i not in ext:continue
            s=ext[i];expected=mapping[s['properties']['original_label']];weights=defaultdict(float)
            for p in s['pixels']:
                if p['vector'] is not None:weights[predict(p['vector'])]+=p['observed_m2']
            predicted=max(sorted(weights),key=weights.get);cm[expected+'->'+predicted]+=1;n+=1
        return {'n':n,'agreement':sum(v for k,v in cm.items() if k.split('->')[0]==k.split('->')[1])/n if n else None,'matrix':dict(cm),'reference_classes_tested':sorted({k.split('->')[0] for k in cm})}
    summary={'status':'experimental_only','pilot':'PILOT-10HA','source':'MARN / CCAD-GIZ adaptation','areas':areas,'validation':evaluate(split[1]),'test':evaluate(split[2]),'scope_note':'Nine available reference categories only; cereals beyond rice, fruit species, isolated tree counts and other classes not verified. No coffee shade differentiation. Historical labels; test not newly collected ground truth. Classifier selects closest available prototype, not confirmed species identity. Step 2 parent areas preserved.'}
    (a.out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));(a.out/'pixels.json').write_text(json.dumps(pixels,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
