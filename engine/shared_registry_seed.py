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
        master=json.loads(Path(__file__).with_name('DeltaX-Master-Cooperatives.json').read_text(encoding='utf-8'))
        rows=[(item['id'],item['name']) for item in master if item['country']=='SV']
        assert len(rows)==len({r[0] for r in rows})
        db.executemany('INSERT INTO territories(id,country,name,parent_id,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,updated_at=excluded.updated_at',[(i,'SV',n,'SV',now) for i,n in rows])
        assert all(db.execute("SELECT name FROM territories WHERE id=?",(i,)).fetchone()[0]==n for i,n in rows)
        populate(db,Path(__file__).with_name("DeltaX-Master-Cooperatives.json"),Path(__file__).with_name("DeltaX-Master-Geometries.json"))
        assert db.execute('SELECT COUNT(*) FROM territories WHERE id IN (?,?,?,?)',tuple(c for c,n in COUNTRIES)).fetchone()[0]==4
        assert db.execute('SELECT COUNT(*) FROM sources WHERE id IN (?,?,?,?,?,?)',tuple(s[0] for s in SOURCES)).fetchone()[0]==6
    return initialize(path)
if __name__=='__main__':
    print(seed(sys.argv[1]))
