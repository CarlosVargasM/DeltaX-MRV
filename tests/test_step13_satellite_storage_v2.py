"""Synthetic migration tests. No downloads and no production database access."""
from contextlib import closing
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
            with closing(sqlite3.connect(original)) as db, db:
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
            with closing(sqlite3.connect(migrated)) as db, db:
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


class AuthorizedSentinel2(unittest.TestCase):
    def test_motor_sql_allowlist_and_native_roundtrip(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
        import pixel_measurements as pm
        import numpy as np
        from rasterio.io import MemoryFile
        from rasterio.transform import from_origin
        from shapely.geometry import box
        with tempfile.TemporaryDirectory() as folder:
            original=Path(folder)/"original.sqlite"; target=Path(folder)/"v2.sqlite"
            with closing(sqlite3.connect(original)) as db, db:db.executescript(CORE.read_text())
            migrate_copy(original,target)
            with closing(sqlite3.connect(target)) as db, db:
                db.execute("PRAGMA foreign_keys=ON")
                self.assertEqual(db.execute("SELECT count(*),sum(max_components) FROM sentinel2_authorized_variables").fetchone(),(57,57))
                # Reopen an existing working copy with an obsolete authorization view.
                db.execute("DROP VIEW sentinel2_authorized_variables")
                db.execute("CREATE VIEW sentinel2_authorized_variables AS SELECT 'obsolete' AS code,'instrument_quality' AS variable_group,1 AS l1c,1 AS l2a,NULL AS nominal_resolution_m,104 AS max_components,'test' AS source_file")
                self.assertEqual(pm.sync_step13_allowlist(db),{"spectral":13,"derived":5,"classification":3,"tile_metadata":19,"ecmwf":6,"cams":11})
                self.assertEqual(db.execute("SELECT count(*),sum(max_components) FROM sentinel2_authorized_variables").fetchone(),(57,57))
                self.assertEqual(db.execute("SELECT count(*) FROM satellite_observations").fetchone(),(0,))
                a=pm.approved_variables(db,"L1C");b=pm.approved_variables(db,"L2A")
                self.assertIn("B10",a);self.assertNotIn("B10",b)
                self.assertEqual(set(pm.BANDS)&set(a),set(pm.BANDS))
                keys=["X/IMG_DATA/R10m/T_B02_10m.jp2","X/IMG_DATA/R20m/T_B02_20m.jp2","X/QI_DATA/MSK_QUALIT_B02.jp2","X/QI_DATA/MSK_CLASSI_B00.jp2","X/QI_DATA/MSK_DETFOO_B02.jp2","X/MTD_TL.xml","X/AUX_DATA/AUX_ECMWFT"]
                plan=dict(pm.native_asset_plan(keys,"L2A",b))
                self.assertEqual(len(plan),4)
                self.assertNotIn(keys[2],plan)
                self.assertEqual(len(plan[keys[3]]),3)
                self.assertNotIn(keys[1],plan);self.assertNotIn(keys[4],plan)
                geoms={"SV-01":box(.1,1.1,1.9,2.9),"SV-02":box(1.1,.1,2.9,1.9)}
                with MemoryFile() as mem:
                    with mem.open(driver="GTiff",width=3,height=3,count=1,dtype="int16",crs="EPSG:4326",transform=from_origin(0,3,1,1),nodata=-999) as ds:
                        ds.write(np.array([[-999,-1,5],[0,7,8],[9,10,11]],dtype="int16"),1)
                        values,sel,positions=pm.native_selection(ds,1,geoms)
                        self.assertEqual(len(values),7);self.assertIn(-999,values);self.assertIn(-1,values);self.assertIn(0,values)
                now="2026-12-13T00:00:00Z"
                db.execute("INSERT INTO sources VALUES ('CDSE','CDSE','ESA','https://dataspace.copernicus.eu','test','1',?)",(now,))
                for ident in geoms:db.execute("INSERT INTO territories VALUES (?,'SV',?,NULL,NULL,?)",(ident,ident,now))
                db.execute("INSERT INTO ingestion_runs(id,started_at,software_version,configuration_hash,status) VALUES ('r',?,'test','hash','test')",(now,))
                p={"Name":"S2A_MSIL2A_20200101T000000_N0510_R001_T15ABC_20200101T000000.SAFE","Id":"test","S3Path":"/eodata/Sentinel-2/test","ContentDate":{"Start":"2020-01-01T00:00:00Z","End":"2020-01-01T00:00:01Z"},"GeoFootprint":{"type":"Polygon","coordinates":[[[0,0],[3,0],[3,3],[0,3],[0,0]]]}}
                aid,version=pm.register_product(db,p,"L2A",now)
                info={"uri":"s3://eodata/Sentinel-2/test/B02","format":"JP2","support":"pixel","grid":[3,3],"crs":"EPSG:4326","nominal_resolution":10}
                args=(db,p,aid,version,"B02","B02","","spectral",values,sel,positions,info,"r","hash",now)
                self.assertEqual(pm.store_native(*args),7)
                self.assertEqual(pm.store_native(*args),0)
                row=db.execute("SELECT payload_blob,native_dtype FROM satellite_observations").fetchone()
                self.assertTrue(np.array_equal(np.frombuffer(row[0],dtype=row[1]),values))
                self.assertEqual(db.execute("SELECT count(*) FROM satellite_observation_territories").fetchone(),(2,))
                self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
                xml=b'<root><Sun_Angles_Grid><Zenith><ROW_STEP>5000</ROW_STEP><COL_STEP>5000</COL_STEP><Values_List><VALUES>1 2</VALUES><VALUES>3 NaN</VALUES></Values_List></Zenith></Sun_Angles_Grid><Mean_Sun_Angle><ZENITH_ANGLE>30</ZENITH_ANGLE></Mean_Sun_Angle><OZONE_SOURCE>CAMS</OZONE_SOURCE></root>'
                fields=list(pm.xml_fields(xml,b))
                self.assertEqual([x[0] for x in fields],["OZONE_SOURCE"])
                self.assertEqual(fields[0][2].tobytes(),b"CAMS")

if __name__=="__main__":
    unittest.main()
