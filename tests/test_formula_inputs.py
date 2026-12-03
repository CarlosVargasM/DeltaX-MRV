import sys,sqlite3,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from parameters import initialize
from formula_inputs import bindings,ingest,resolve
class InputBindings(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:");self.db.execute("PRAGMA foreign_keys=ON");initialize(self.db)
        self.db.execute("INSERT INTO formula_execution_runs VALUES (?,?,?,?,?,?)",("test","PILOT-10HA",2026,"a"*64,"catalogue_reference","test"))
    def tearDown(self):self.db.close()
    def test_all(self):
        self.assertEqual(len(bindings(self.db)),92)
    def test_chain(self):
        ingest(self.db,"test","EXACT-V7-10","unit",{"ROA":2,"CFOA":.3},"synthetic")
        ingest(self.db,"test","EXACT-V7-09","unit",{"EFbaseline":1.3,"EFbefore":1,"EFduring":1},"synthetic")
        ingest(self.db,"test","EXACT-V7-08","unit",{"t_i":100},"synthetic")
        r,*_=resolve(self.db,"test","EXACT-V7-08","unit")
        self.assertAlmostEqual(r["value"],130*1.6**.59)
    def test_scope(self):
        ingest(self.db,"test","EXACT-V7-10","other",{"ROA":2,"CFOA":.3},"synthetic")
        self.assertIsNone(resolve(self.db,"test","EXACT-V7-09","unit")[0]["value"])
        with self.assertRaises(ValueError):ingest(self.db,"test","BIOMASA","unit",{"AGBD":12},"external")
if __name__=="__main__":unittest.main()
