import json,sqlite3,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from parameters import initialize
from own_carbon_provenance import replay,check_publication
class Provenance(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:");self.db.execute("PRAGMA foreign_keys=ON");initialize(self.db)
    def tearDown(self):self.db.close()
    def test_sql_reject_external_model(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO own_carbon_models VALUES (?,?,?,?,?)",("ESA","7","esa.py","a"*64,"external_reference_only"))
    def test_sql_reject_external_input(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO own_carbon_inputs VALUES (?,?,?,?,?,?)",("ESA","PILOT-10HA",2026,"esa.json","a"*64,"external_reference_only"))
    def test_sql_reject_wrong_period(self):
        self.db.execute("INSERT INTO own_carbon_models VALUES (?,?,?,?,?)",("test","1","test.py","a"*64,"deltax_own_model"))
        self.db.execute("INSERT INTO own_carbon_inputs VALUES (?,?,?,?,?,?)",("test","PILOT-10HA",2024,"test.json","b"*64,"deltax_processed_observations"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO own_carbon_runs VALUES (?,?,?,?,?,?,?)",("test","test","test","PILOT-10HA",2026,"deltax_own_model","c"*64))
    def test_engine_reject_external(self):
        with self.assertRaises(ValueError):replay({"origin":"external_reference_only"},self.db)
    def test_engine_reject_relabel(self):
        with self.assertRaises(ValueError):replay({"origin":"deltax_own_model","pilot":"PILOT-10HA","period_year":2026,"model_version":"ESA"},self.db)
    def test_publish_reject_relabel(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data/pilot10/deltax-carbon-2026.json";p.parent.mkdir(parents=True)
            p.write_text(json.dumps({"origin":"deltax_own_model","pilot":"PILOT-10HA","period_year":2026,"model_version":"fake","stock":{"2026":{"biomass_t":1440.67}}}))
            with self.assertRaises(ValueError):check_publication(Path(d))
    def test_publish_reject_old_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data/pilot10/carbon.json";p.parent.mkdir(parents=True);p.write_text("{}")
            with self.assertRaises(ValueError):check_publication(Path(d))
    def test_absence_nonblocking(self):
        with tempfile.TemporaryDirectory() as d:self.assertEqual(check_publication(Path(d)),"Sin estimación propia publicada")
if __name__=="__main__":unittest.main()
