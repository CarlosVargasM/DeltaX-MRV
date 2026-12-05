import sys,sqlite3,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from parameters import initialize
from formula_inputs import config,estimate
class MissingData(unittest.TestCase):
    def test_unapproved_calibration(self):
        db=sqlite3.connect(":memory:");initialize(db)
        db.execute("UPDATE biomass_config SET intercept=2,approved=0 WHERE code='PILOT-10HA'")
        db.execute("UPDATE biomass_coefficients SET coefficient=10 WHERE indicator='NDVI'")
        self.assertIn("approved_calibration",estimate(db,{"NDVI":.8},.01)["missing"])
        db.close()
if __name__=="__main__":unittest.main()
