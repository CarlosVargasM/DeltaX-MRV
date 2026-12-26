import json,os,sqlite3,sys,tempfile,unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
import task7_policy
from cooperative_master import cooperative_rows,read_master_bytes
from parameters import initialize

class Task7ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.master=read_master_bytes();cls.geometry=task7_policy.read_geometry_bytes()
        cls.tmp=tempfile.TemporaryDirectory();folder=Path(cls.tmp.name)
        cls.paths={"DELTAX_MASTER_COOPERATIVES_PATH":str(folder/"c.json"),"DELTAX_MASTER_GEOMETRIES_PATH":str(folder/"g.json")}
        (folder/"c.json").write_bytes(cls.master);(folder/"g.json").write_bytes(cls.geometry)
        cls.env=mock.patch.dict(os.environ,cls.paths);cls.env.start()
    @classmethod
    def tearDownClass(cls):
        cls.env.stop();cls.tmp.cleanup()
    def setUp(self):
        self.db=sqlite3.connect(":memory:");initialize(self.db)
    def tearDown(self):
        self.db.close()

    def test_every_cooperative_gets_its_reference_point(self):
        rows=cooperative_rows(self.master);records=json.loads(self.geometry)["cooperatives"]
        with mock.patch.object(task7_policy,"post",side_effect=AssertionError("No satellite request allowed")):
            self.assertEqual(task7_policy.prepare(self.db),{"ready":len(rows)})
            self.assertEqual(task7_policy.prepare(self.db),{"ready":len(rows)})
        for ident,lat,lon,ha,scope in self.db.execute("SELECT cooperative_id,lat,lon,area_ha,reference_scope FROM task7_areas"):
            ref=records[ident]["reference"]
            self.assertEqual((lat,lon,ha,scope),(ref["lat"],ref["lon"],records[ident]["target_ha"],ref["scope"]))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM task7_pixels").fetchone()[0],0)
        self.assertEqual({r[0] for r in self.db.execute("SELECT status FROM task7_monthly")},{"pending_processing"})

    def test_policy_version_is_migrated_once_and_stays_protected(self):
        initialize(self.db);p=task7_policy.policy(self.db)
        self.assertEqual((p["version"],p["reference_registry"]),("2026-12-26-v3",task7_policy.GEOMETRY_URL))
        self.assertEqual((p["source"],p["start_month"],p["end_month"],p["count"],p["paid_services"]),("CDSE","2024-12","2026-12","25","forbidden"))
        with self.assertRaises(sqlite3.IntegrityError):self.db.execute("UPDATE task7_policy SET value='x' WHERE parameter='version'")

    def test_changed_reference_is_not_mixed_with_a_prepared_scope(self):
        task7_policy.prepare(self.db)
        with mock.patch.object(task7_policy,"read_geometry_bytes",return_value=self.geometry+b"\n"):
            with self.assertRaises(ValueError):task7_policy.prepare(self.db)

    def test_area_mismatch_between_masters_is_rejected(self):
        changed=json.loads(self.geometry);changed["cooperatives"]["SV-05"]["target_ha"]+=1
        with mock.patch.object(task7_policy,"read_geometry_bytes",return_value=json.dumps(changed).encode()):
            with self.assertRaises(ValueError):task7_policy.prepare(self.db)

    def test_missing_reference_does_not_block_the_others(self):
        changed=json.loads(self.geometry);del changed["cooperatives"]["SV-05"]["reference"]
        with mock.patch.object(task7_policy,"read_geometry_bytes",return_value=json.dumps(changed).encode()):
            result=task7_policy.prepare(self.db)
        self.assertEqual(result,{"missing_coordinates":1,"ready":len(cooperative_rows(self.master))-1})

if __name__=="__main__":unittest.main()
