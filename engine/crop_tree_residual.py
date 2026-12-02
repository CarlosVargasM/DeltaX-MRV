"""Area accounting for Step 3 residual; does not change the selector."""
import math
from collections import defaultdict
from missing_data import summarize


def account_residual(rows, total, groups, residual):
    """None means valid observed area explicitly left unselected, not failed processing."""
    if groups.get(residual) != 'residual':
        raise ValueError('Residual category not registered')
    normalized=[]
    parent_m2=defaultdict(float)
    for r in rows:
        p=dict(r)
        parent=p['parent_class']
        c=p['class']
        if p.get('status')=='processing_error':raise ValueError('Processing error is not residual')
        if parent not in ('cultivated','noncultivated','no_data'):raise ValueError('Invalid parent')
        if parent=='no_data':
            if c!='no_data' or p['observed_m2']!=0:raise ValueError('Missing area cannot be selected')
        else:
            if c is None:p['class']=residual
            elif c==residual:pass
            elif groups.get(c)!=parent:raise ValueError('Selection does not match parent')
        normalized.append(p)
        parent_m2[parent]+=p['observed_m2']
        parent_m2['no_data']+=p['missing_m2']
    areas=summarize(normalized,total,tuple(groups))
    expected=total/10000-sum(a['ha'] for c,a in areas.items() if c!=residual)
    if not math.isclose(expected,areas[residual]['ha'],abs_tol=1e-8):raise ValueError('Residual does not reconcile')
    return normalized,areas,{g:parent_m2[g]/10000 for g in ('cultivated','noncultivated','no_data')}
