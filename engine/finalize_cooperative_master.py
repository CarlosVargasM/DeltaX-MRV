"""Stage authorized lossless final master normalization, no geometry or satellite updates."""
import hashlib,json,pathlib,sqlite3,sys,copy
root=pathlib.Path(__file__).resolve().parents[1];engine=root/'engine'
sys.path.insert(0,str(engine))
from ftw_coordinate_registry import linked_master_hash, STATUS
from shared_registry_seed import seed
m=engine/'DeltaX-Master-Cooperatives.json'
g=engine/'DeltaX-Master-Geometries.json'
research=engine/'DeltaX-Cooperatives-Research.json'
v05=root/'backups/DeltaX-Master-Cooperatives-Backup-2026-12-12-v05.json'
v06=root/'backups/DeltaX-Master-Cooperatives-Backup-2026-12-12-v06.json'
v07=root/'backups/DeltaX-Master-Cooperatives-Backup-2026-12-12-v07.json'
evidence=root/'backups/ftw/2026-12-12-final-master-v07'
assert not v07.exists() and not evidence.exists()
old=v05.read_bytes(); current=m.read_bytes()
assert current==v06.read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
oldrows=json.loads(old);rows=json.loads(current)
assert len(oldrows)==len(rows)==25 and len({r['id'] for r in rows})==25
nonspatial={'area_references':'area_observations','registration_references':'registrations','research_evidence':'evidence'}
removed=set(nonspatial)|{'locality_reference','area_basis','reference','coordinate_references','additional_references'}
assert rows==[{k:v for k,v in r.items() if k not in removed-{'reference','coordinate_references','additional_references'}} for r in oldrows]
protected=['DeltaX-Master-Geometries.json','DeltaX-Cooperatives-Internal-Control.json','DeltaX-Master-Localities.json','DeltaX-Master-Area-Basis.json']
original={f:(engine/f).read_bytes() for f in protected}
gg=json.loads(original[protected[0]])
assert gg['master_sha256']==sha(old)
assert set(gg['cooperatives'])=={r['id'] for r in rows}
invest=json.loads(research.read_bytes()); prior=copy.deepcopy(invest)
loc=json.loads(original[protected[2]]);basis=json.loads(original[protected[3]])
add_count=0;history_count=0
clean=[]
for row in oldrows:
    i=row['id']; rec=gg['cooperatives'][i]; data=invest[i]
    assert rec['cooperative_id']==i and rec['status']=='validated' and rec['target_ha']==row['reported_area_ha']
    assert rec['reference']==row['reference']
    assert data['coordinate_references']+[rec['candidate_reference']]==row['coordinate_references']
    history_count+=len(data['coordinate_references'])
    for f,d in nonspatial.items():assert row[f]==data[d]
    assert loc[i]==row['locality_reference']
    assert ('area_basis' in row)==(i in basis)
    if i in basis:assert basis[i]==row['area_basis']
    if 'additional_references' in row:
        assert 'additional_references' not in data or data['additional_references']==row['additional_references']
        data['additional_references']=copy.deepcopy(row['additional_references'])
        add_count+=len(data['additional_references'])
    slim={k:v for k,v in row.items() if k not in removed}
    restored={**slim,'reference':rec['reference'],'coordinate_references':data['coordinate_references']+[rec['candidate_reference']],
              'locality_reference':loc[i],**{f:data[d] for f,d in nonspatial.items()}}
    if i in basis:restored['area_basis']=basis[i]
    if 'additional_references' in data:restored['additional_references']=data['additional_references']
    assert restored==row
    clean.append(slim)
assert add_count==5 and history_count==14
for i,data in invest.items():
    assert {k:v for k,v in data.items() if k!='additional_references'}==prior[i]
# JSON array, not JSONL: exactly 25 physical lines with brackets on first/last lines.
encoded=('['+',\n'.join(json.dumps(r,ensure_ascii=False,separators=(',',':'),allow_nan=False) for r in clean)+']').encode()
assert len(encoded.splitlines())==25 and json.loads(encoded)==clean
m.write_bytes(encoded);v07.write_bytes(encoded)
research.write_text(json.dumps(invest,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
assert linked_master_hash(m,gg['master_sha256'])
assert all((engine/f).read_bytes()==b for f,b in original.items())
evidence.mkdir(parents=True)
seed(evidence/'shared-registry.sqlite')
with sqlite3.connect(evidence/'shared-registry.sqlite') as db:
    assert db.execute('SELECT count(*) FROM ftw_coordinate_registry WHERE status=?',(STATUS,)).fetchone()[0]==25
    assert db.execute('SELECT sum(within_tolerance) FROM ftw_coordinate_registry').fetchone()[0]==24
    assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
stats={'lines_before_v05':len(old.splitlines()),'lines_before_v06':len(current.splitlines()),'lines_after':25,'bytes_before_v05':len(old),'bytes_before_v06':len(current),'bytes_after':len(encoded),'cooperatives':25,'removed_fields':sorted(removed),'fields_after':sum(len(r) for r in clean),'additional_historical_coordinates_preserved':add_count,'historical_coordinates_already_backed_up':history_count,'geometry_records_unchanged':len(gg['cooperatives']),'parcel_occurrences_unchanged':sum(r['parcel_count'] for r in gg['cooperatives'].values()),'protected_sha256':{f:sha(b) for f,b in original.items()},'reconstruction_exact':True,'sql_coordinates':25,'audit_run':49046578034}
(evidence/'validation.json').write_text(json.dumps(stats,indent=2))
print('FINAL_MASTER',json.dumps(stats),flush=True)
