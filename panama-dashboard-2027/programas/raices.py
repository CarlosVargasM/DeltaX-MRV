"""Factor de raíz por territorio, según vegetación, zona climática y rango de biomasa. No usa un valor único. Uso: raices.py -> fuentes/raices.json
Factores de bosque: IPCC 2019, tabla 4.4, catálogo que DeltaX-ImpactModels guarda en fao-root-sensitivity.json. Café: medidas en Costa Rica (0,49 doi 10.1007/s10457-020-00575-6; 0,53 agritrop.cirad.fr/579464).
Qué representa cada superficie: el mapa oficial de cobertura que ya usa el tablero. Zona: FAO, zonas ecológicas, también en el tablero."""
import json; from pathlib import Path
R=Path(__file__).resolve().parent.parent; x=json.loads((R/'fuentes/x.json').read_text()); F={(z,o,c):(r,u) for z,o,c,r,u in x['raiz']['f']}
Z={'Tropical moist deciduous forest':'tropical_moist','Tropical dry forest':'tropical_dry','Tropical mountain system':'tropical_mountain','Tropical rainforest':'tropical_rainforest'}; CAFE=(.51,.02)
def tipo(c):
    c=c.lower()
    if 'caf' in c: return 'café'
    if 'plantacion' in c or 'plantación' in c: return 'plantación'
    if 'bosque' in c or 'manglar' in c: return 'bosque'
    if 'arbustiva' in c or 'matorral' in c or 'rastrojo' in c: return 'arbustos'
    if 'caña' in c or 'cultivo' in c or 'horticult' in c or 'agropec' in c: return 'cultivo'
    if 'pasto' in c or 'herb' in c: return 'pasto'
    return 'sin vegetación leñosa'
o={}
for t,v in sorted(x['cob'].items()):
    ab,sd=x['esa'][t]['y'][-1][1:3]; cl='gt125' if ab>125 else 'le125'; zo={Z[z]:a for z,a in v['z']}; sz=sum(zo.values()); k={}
    for c,a in v['c']: k[tipo(c)]=k.get(tipo(c),0)+a
    sup=sum(k.values()); nat=sum(a*F[(z,'natural',cl)][0] for z,a in zo.items())/sz; un=sum(a*min(F[(z,'natural',cl)][1],.16) for z,a in zo.items())/sz; cf=k.get('café',0)/sup
    f=nat*(1-cf)+CAFE[0]*cf; bo=sum(k.get(q,0) for q in('bosque','plantación','café'))/sup; par=t.startswith('PA')
    o[t]=dict(factor=round(f,3),bajo=round(max(0,f-un),3),alto=round(f+un,3),zonas={z:round(100*a/sz,1) for z,a in zo.items()},biomasa_t_ha=ab,rango_biomasa='hasta 125 t/ha' if cl=='le125' else 'más de 125 t/ha',cobertura_pct={q:round(100*a/sup,1) for q,a in sorted(k.items(),key=lambda q:-q[1])},leñosa_pct=round(100*bo,1),uso='bosque' if par else 'árboles dispersos en cultivo y pasto',estricto=round(f if par else f*bo,3))
n=len({v['factor'] for v in o.values()}); assert len(o)==28 and all(.22<v['factor']<.4 for v in o.values()),o
(R/'fuentes/raices.json').write_text(json.dumps(dict(t=o,fuente='IPCC 2019, tabla 4.4; café: Costa Rica',notas=['factor: raíz dividida por madera viva, solo de árboles y café','estricto: solo cuenta la parte con bosque, plantación o café; los árboles sueltos en cultivos quedan en cero','no incluye raíces de caña, maíz ni pasto: se renuevan y no son una reserva de madera','la fila de montaña del catálogo coincide con la de África según una fuente secundaria; solo pesa 1,9 % de SV-02']),ensure_ascii=False))
print(n,'valores distintos'); [print(t,v['factor'],v['bajo'],v['alto'],v['estricto'],v['rango_biomasa'],v['zonas'],v['cobertura_pct']) for t,v in o.items()]
