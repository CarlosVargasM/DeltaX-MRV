"""Attach FTW candidate representative coordinates without changing source coordinates or areas."""
import argparse,base64,copy,gzip,hashlib,json,sqlite3
from pathlib import Path
from shapely.geometry import shape
from shapely.ops import unary_union
from ftw_coordinate_registry import populate,STATUS,linked_master_hash
from rebuild_master_geometries import area_and_validate

def digest(raw):return hashlib.sha256(raw).hexdigest()
def sync(master,geometry,out):
    raw=master.read_bytes(); original=json.loads(raw); rows=copy.deepcopy(original)
    g=json.loads(geometry.read_text()); records=g["cooperatives"];oldsha=digest(raw)
    assert linked_master_hash(master,g["master_sha256"])
    assert set(records)=={r["id"] for r in rows} and g["validated"]==len(rows)
    for row in rows:
        rec=records[row["id"]]; ref=row["reference"]
        assert rec["status"]=="validated" and rec["target_ha"]==row["reported_area_ha"]
        assert rec["reference"]["lat"]==ref["lat"] and rec["reference"]["lon"]==ref["lon"]
        data=gzip.decompress(base64.b64decode(rec["geometry_gzip"],validate=True))
        assert digest(data)==rec["sha256"]
        fc=json.loads(data)
        assert area_and_validate(fc["features"],ref,rec["source_year"])==rec["union_area_ha"]
        union=unary_union([shape(f["geometry"]) for f in fc["features"]])
        p=union.representative_point()
        assert union.covers(p)
        candidate={"lat":p.y,"lon":p.x,"scope":f"FTW 2e {rec['source_year']}; punto interior de geometría candidata {row['id']}; no sede ni límite de propiedad","status":STATUS}
        row["coordinate_references"]=[x for x in row.get("coordinate_references",[]) if x.get("status")!=STATUS]+[candidate]
        rec["candidate_reference"]=candidate
    for before,after in zip(original,rows):
        assert {k:v for k,v in before.items() if k!="coordinate_references"}=={k:v for k,v in after.items() if k!="coordinate_references"}
        assert [x for x in after["coordinate_references"] if x.get("status")!=STATUS]==[x for x in before.get("coordinate_references",[]) if x.get("status")!=STATUS]
    out.mkdir(parents=True,exist_ok=True)
    m=out/"DeltaX-Master-Cooperatives.json";m.write_text(json.dumps(rows,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    newsha=digest(m.read_bytes())
    g.setdefault("extraction_master_sha256",oldsha);g["master_sha256"]=newsha
    for rec in records.values():
        rec.setdefault("extraction_master_sha256",rec.get("master_sha256",oldsha));rec["master_sha256"]=newsha
    path=out/"DeltaX-Master-Geometries.json";path.write_text(json.dumps(g,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    with sqlite3.connect(out/"ftw-coordinate-registry.sqlite") as conn:
        assert populate(conn,m,path)==len(rows)
        actual=conn.execute("SELECT cooperative_id,reference_lat,reference_lon,candidate_lat,candidate_lon,target_ha,candidate_area_ha,within_tolerance FROM ftw_coordinate_registry WHERE status=? ORDER BY cooperative_id",(STATUS,)).fetchall()
        assert len(actual)==len(rows)
        assert conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    report=[dict(zip(("id","reference_lat","reference_lon","candidate_lat","candidate_lon","target_ha","candidate_area_ha","within_tolerance"),x)) for x in actual]
    (out/"coordinate-validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print("COORDINATES_SYNC",len(actual),len(rows),"WITHIN_TOLERANCE",g["within_tolerance"],flush=True)
    for record in report:print("COORDINATE",json.dumps(record),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--master",type=Path,default=Path("engine/DeltaX-Master-Cooperatives.json"));p.add_argument("--geometry",type=Path,default=Path("engine/DeltaX-Master-Geometries.json"));p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();sync(a.master,a.geometry,a.output)
