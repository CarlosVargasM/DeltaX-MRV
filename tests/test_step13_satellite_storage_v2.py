"""Synthetic migration tests. No downloads and no production database access."""
import hashlib
from pathlib import Path
import sqlite3
import struct
import tempfile
import unittest

from engine.migrate_satellite_storage_v2 import migrate_copy, CORE, columns

class Step13Migration(unittest.TestCase):
    def test_copy_and_lossless_payload(self):
        with tempfile.TemporaryDirectory() as folder:
            original=Path(folder)/"original.sqlite"
            migrated=Path(folder)/"v2.sqlite"
            with sqlite3.connect(original) as db:
                db.executescript(CORE.read_text())
                db.execute("INSERT INTO territories VALUES ('SV-05','SV','test',NULL,NULL,'2026-12-12')")
                db.execute("INSERT INTO territories VALUES ('SV-08','SV','test2',NULL,NULL,'2026-12-12')")
                db.execute("INSERT INTO sources VALUES ('test','test','test','https://example.invalid','test','1','2026-12-12')")
                row=("legacy","SV-05","test","B02","2020-06-15","2026-12-12",0.125,"1",None,"pixel",None,10,None,"test","{}")
                db.execute("INSERT INTO satellite_observations VALUES ("+",".join("?" for _ in row)+")",row)
            digest=hashlib.sha256(original.read_bytes()).hexdigest()
            report=migrate_copy(original,migrated)
            self.assertEqual(report["satellite_columns"],31)
            self.assertEqual(report["new_tables"],11)
            self.assertEqual(report["platforms"],22)
            self.assertEqual(report["legacy_satellite_rows"],1)
            self.assertEqual(hashlib.sha256(original.read_bytes()).hexdigest(),digest)
            with sqlite3.connect(migrated) as db:
                db.execute("PRAGMA foreign_keys=ON")
                self.assertEqual(db.execute("SELECT value FROM satellite_observations WHERE id='legacy'").fetchone(),(0.125,))
                db.execute("INSERT INTO product_versions(id,source_id,official_code,version) VALUES ('p','test','test','1')")
                db.execute("INSERT INTO product_variables(id,product_version_id,native_code,native_path,official_name,variable_role,native_dtype,dimensions_json) VALUES ('v','p','shot','/BEAM/shot','shot','identifier','uint64','[2]')")
                db.execute("INSERT INTO acquisitions(id,product_version_id,provider_product_id,observed_start,original_uri) VALUES ('a','p','test','2020-06-15','https://example.invalid')")
                db.execute("INSERT INTO acquisition_assets(id,acquisition_id,original_filename,original_uri,asset_role) VALUES ('f','a','test','https://example.invalid','data')")
                db.execute("INSERT INTO spatial_supports(id,acquisition_id,support_type) VALUES ('s','a','footprint')")
                db.execute("INSERT INTO ingestion_runs(id,started_at,software_version,configuration_hash,status) VALUES ('r','2026-12-12','test','test','test')")
                payload=struct.pack("<QQ",2**63+1,2**64-1)
                names="id,source_id,indicator,observed_at,retrieved_at,unit,spatial_support,quality,provenance_json,variable_id,acquisition_id,asset_id,support_id,storage_kind,native_dtype,shape_json,source_selection_json,payload_blob,payload_sha256,element_count,byte_count,encoding_json,ingestion_run_id"
                args=("native","test","shot","2020-06-15","2026-12-12","1","footprint","test","{}","v","a","f","s","vector","uint64","[2]","[0,2]",payload,hashlib.sha256(payload).hexdigest(),2,len(payload),'{"byte_order":"little"}',"r")
                query="INSERT INTO satellite_observations("+names+") VALUES ("+",".join("?" for _ in args)+")"
                db.execute(query,args)
                for territory in ("SV-05","SV-08"):
                    db.execute("INSERT INTO satellite_observation_territories VALUES ('native',?,'hash','[0,1]','test')",(territory,))
                self.assertEqual(struct.unpack("<QQ",db.execute("SELECT payload_blob FROM satellite_observations WHERE id='native'").fetchone()[0]),(2**63+1,2**64-1))
                self.assertEqual(db.execute("SELECT count(*) FROM satellite_observation_territories WHERE observation_id='native'").fetchone(),(2,))
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(query,("duplicate",)+args[1:])
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("UPDATE satellite_observations SET indicator='changed' WHERE id='native'")
                bad=list(args)
                bad[0]="bad"
                bad[16]="[2,4]"
                bad[18]=None
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute(query,bad)
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(),("ok",))
            with self.assertRaises(ValueError):
                migrate_copy(original,migrated)

if __name__=="__main__":
    unittest.main()
