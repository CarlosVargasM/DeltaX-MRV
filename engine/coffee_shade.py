"""Step 4: experimental shade comparison on archived Step 3 coffee cells only."""
import argparse, json, math
from collections import Counter
from pathlib import Path
import numpy as np
from parameters import load


def main():
    ap=argparse.ArgumentParser()
    for k in ('input','step2','step3','out'):ap.add_argument('--'+k,type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    rules={r['parameter']:r['value'] for r in load()['coffee_shade_parameters']}
    labels=json.loads(rules['reference_labels'])
    s=json.loads((a.step2/'signatures.json').read_text());scale=np.array(s['scale'])
    prototypes={k:np.array(s['signatures'][k]['mean']) for k in labels}
    if not np.all(np.isfinite(scale)&(scale>0)):raise ValueError('Invalid scale')
    def predict(v):
        v=np.array(v,dtype=float)
        if v.shape!=scale.shape or not np.all(np.isfinite(v)&(v>=0)):raise ValueError('Invalid archived vector')
        return labels[min(prototypes,key=lambda k: (float(np.sum(((v-prototypes[k])/scale)**2)),k))]
    pilot=json.loads((a.input/'pilot-features.json').read_text()); lookup={(p['row'],p['col']):p for p in pilot['pixels']}
    parent=json.loads((a.step3/'pixels.json').read_text()); old=json.loads((a.step3/'summary.json').read_text())
    if len(parent)!=len(lookup) or len({(p['row'],p['col']) for p in parent})!=len(parent):raise ValueError('Pixel mismatch')
    areas=Counter(); counts=Counter(); pixels=[]
    for r in parent:
        if r['class']!='cafe':continue
        p=lookup[(r['row'],r['col'])]
        if any(not math.isclose(p[k],r[k],abs_tol=1e-6) for k in ('area_m2','observed_m2','missing_m2')):raise ValueError('Area mismatch')
        c=predict(p['vector']);areas[c]+=p['observed_m2'];counts[c]+=1
        pixels.append({**r,'step3_class':'cafe','shade_class':c})
    total=old['areas']['cafe']['ha']*10000
    if not math.isclose(sum(areas.values()),total,abs_tol=1e-5):raise ValueError('Coffee area mismatch')
    splits=json.loads((a.input/'model.json').read_text())['split_ids']; ext={r['id']:r for r in json.loads((a.input/'external-features.json').read_text()) if r['status']=='usable' and r['properties'].get('original_label') in labels}
    def evaluate(ids):
        matrix=Counter();rows=[]
        for i in ids:
            if i not in ext:continue
            r=ext[i];expected=labels[r['properties']['original_label']];w=Counter()
            for p in r['pixels']:
                if p['vector'] is not None:w[predict(p['vector'])]+=p['observed_m2']
            if not w:continue
            predicted=max(sorted(w),key=w.get);matrix[expected+'->'+predicted]+=1
            rows.append({'id':i,'expected':expected,'predicted':predicted,'areas_m2':dict(w)})
        n=len(rows);return {'n':n,'agreement':sum(x['expected']==x['predicted'] for x in rows)/n if n else None,'matrix':dict(matrix),'predictions':rows}
    result={'status':'experimental_only','sql':'040','pilot':'PILOT-10HA','coffee_area_ha':total/10000,'coffee_cells':len(pixels),'areas':{c:{'ha':areas[c]/10000,'percent_coffee':100*areas[c]/total,'percent_pilot':100*areas[c]/pilot['area_m2'],'cells':counts[c]} for c in labels.values()},'training_counts':{labels[k]:s['signatures'][k]['n_polygons'] for k in labels},'validation':evaluate(splits[1]),'test':evaluate(splits[2]),'step3_unchanged':True,'limitations':'Historical MARN labels; closest spectral signature does not directly measure shade. No held-out coffee polygons in the prior test split. Complementary context not supplied. No production activation.'}
    (a.out/'summary.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False));(a.out/'pixels.json').write_text(json.dumps(pixels,indent=2,ensure_ascii=False,allow_nan=False));print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
