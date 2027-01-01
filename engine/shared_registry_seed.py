"""Seed country roots and documented source catalog; no fabricated observations."""
import sqlite3
import json
from pathlib import Path
import sys
from datetime import datetime, timezone
from shared_registry import initialize
from ftw_coordinate_registry import populate

COUNTRIES = [('SV','El Salvador'),('PE','Perú'),('DO','República Dominicana'),('PA','Panamá')]
SOURCES = [
('copernicus','Copernicus Data Space','ESA / EU','https://dataspace.copernicus.eu/','weekly'),
('nasa-power','NASA POWER','NASA','https://power.larc.nasa.gov/','source publication'),
('soilgrids','SoilGrids','ISRIC','https://soilgrids.org/','source publication'),
('gaez','GAEZ V5','FAO','https://gaez.fao.org/','source publication'),
('gbif','GBIF occurrences','GBIF','https://www.gbif.org/','source publication'),
('hdx','Humanitarian Data Exchange','OCHA','https://data.humdata.org/','source publication'),
]
def seed(path):
    initialize(path)
    now=datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(path) as db:
        db.execute('PRAGMA foreign_keys=ON')
        db.executemany('INSERT OR IGNORE INTO territories(id,country,name,updated_at) VALUES(?,?,?,?)',[(c,c,n,now) for c,n in COUNTRIES])
        db.executemany('INSERT OR IGNORE INTO sources(id,name,institution,url,update_policy,updated_at) VALUES(?,?,?,?,?,?)',[(*s,now) for s in SOURCES])
        root=Path(__file__).resolve().parent
        master=json.loads((root/'DeltaX-Master-Cooperatives.json').read_text(encoding='utf-8'))
        geometries=json.loads((root/'DeltaX-Master-Geometries.json').read_text(encoding='utf-8'))
        assert len(master)==len({r['id'] for r in master})
        for item in master:
            ident,country,name=item['id'],item['country'],item['name']
            if country not in dict(COUNTRIES):
                raise ValueError("Unsupported country: "+country)
            if item.get('entity_type')=='monitoring_site':
                site=geometries['additional_sites'][ident]
                assert site['country']==country and site['name']==name
                # Membership in the canonical master defines the monitoring scope.
                # Geometry status describes provenance, not a second authorization gate.
                assert site['area_ha']==item['reported_area_ha']
                geometry=json.dumps(site['geometry'],ensure_ascii=False,separators=(',',':'))
                db.execute('INSERT INTO territories(id,country,name,parent_id,geometry_geojson,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET country=excluded.country,name=excluded.name,parent_id=excluded.parent_id,geometry_geojson=excluded.geometry_geojson,updated_at=excluded.updated_at',(ident,country,name,country,geometry,now))
            else:
                db.execute('INSERT INTO territories(id,country,name,parent_id,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,updated_at=excluded.updated_at',(ident,country,name,country,now))
        populate(db,root/'DeltaX-Master-Cooperatives.json',root/'DeltaX-Master-Geometries.json')
        assert db.execute('SELECT COUNT(*) FROM territories WHERE id IN (?,?,?,?)',tuple(c for c,n in COUNTRIES)).fetchone()[0]==4
        assert db.execute('SELECT COUNT(*) FROM sources WHERE id IN (?,?,?,?,?,?)',tuple(s[0] for s in SOURCES)).fetchone()[0]==6
    return initialize(path)
if __name__=='__main__':
    print(seed(sys.argv[1]))
