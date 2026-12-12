"""MOD-10 provenance enforcement. No certification requirement.
Only registered DeltaX implementations can produce operational carbon outputs.
External products remain reference data, not operational estimates.
"""
import hashlib,json,sqlite3,math,subprocess,sys,tempfile
from pathlib import Path
from parameters import initialize
ROOT=Path(__file__).resolve().parent.parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verified_path(rel,expected,base=ROOT):
    p=(base/rel).resolve()
    if not p.is_relative_to(base.resolve()) or not p.is_file() or digest(p)!=expected:
        raise ValueError("PROV-02: archivo ausente o huella incorrecta")
    return p
def replay(manifest,db,root=ROOT):
    """Re-execute registered model; metadata alone never establishes provenance."""
    if manifest.get("origin")!="deltax_own_model":raise ValueError("PROV-02: origen externo")
    m=db.execute("SELECT version,entrypoint,code_sha256 FROM own_carbon_models WHERE model_id=?",(manifest.get("model_id"),)).fetchone()
    i=db.execute("SELECT pilot,period_year,path,sha256 FROM own_carbon_inputs WHERE input_id=?",(manifest.get("input_id"),)).fetchone()
    if not m or not i or (manifest.get("pilot"),manifest.get("period_year"))!=tuple(i[:2]) or manifest.get("model_version")!=m[0]:
        raise ValueError("PROV-02: modelo, insumo, periodo o poligono no registrados")
    model=verified_path(m[1],m[2],root); source=verified_path(i[2],i[3],root)
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/"result.json"
        subprocess.run([sys.executable,str(model),"--input",str(source),"--output",str(target)],check=True,cwd=root,timeout=600)
        result=json.loads(target.read_text())
    for key in ("pilot","period_year","origin","model_id","model_version","input_id"):
        if result.get(key)!=manifest.get(key):raise ValueError("PROV-02: identidad del resultado incompatible")
    if result!=manifest:raise ValueError("PROV-03: resultado no coincide con reproducción independiente")
    return result
def check_publication(root=ROOT):
    """Publication gate for the current pilot; absence does not block other work."""
    root=Path(root).resolve()
    if (root/"data/pilot10/carbon.json").exists():raise ValueError("PROV-03: salida externa prohibida")
    path=root/"data/pilot10/deltax-carbon-2026.json"
    if not path.exists():return "Sin estimación propia publicada"
    manifest=json.loads(path.read_text())
    if manifest.get("pilot")!="PILOT-10HA" or manifest.get("period_year")!=2026:
        raise ValueError("PROV-03: alcance incorrecto")
    with sqlite3.connect(":memory:") as db:
        db.execute("PRAGMA foreign_keys=ON");initialize(db)
        replay(manifest,db,root)
        db.execute("INSERT INTO own_carbon_runs VALUES (?,?,?,?,?,?,?)",(digest(path),manifest["model_id"],manifest["input_id"],manifest["pilot"],manifest["period_year"],manifest["origin"],digest(path)))
    return "Resultado propio reproducido"
if __name__=="__main__":print(check_publication())
