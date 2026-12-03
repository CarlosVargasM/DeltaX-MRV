import sys,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from formula_engine import calculate,value,registry
from pixel_carbon import carbon_change
class FormulaExecution(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(registry()),9)
    def test_conversion(self):
        self.assertAlmostEqual(value("BIOMASA",AGBD=12,area_ha=.04),.48)
        self.assertAlmostEqual(value("CO2",C=value("CARBONO",B=.48)),.48*.47*44/12)
        self.assertAlmostEqual(value("DELTA-CO2",B_t=12,B_0=10),2*.47*44/12)
    def test_missing(self):
        self.assertIsNone(value("BIOMASA",area_ha=.04))
        self.assertIsNone(value("CARBONO",B=float("nan")))
    def test_reference(self):
        with self.assertRaises(ValueError):calculate("ESA-3-6",{"H":2,"p1":3,"p2":2})
        self.assertEqual(calculate("ESA-3-6",{"H":2,"p1":3,"p2":2},reference=True)["value"],12)
        self.assertAlmostEqual(calculate("GEDI-05",{"yhat":2,"k":1.1},reference=True)["value"],4.4)
        self.assertAlmostEqual(calculate("GEDI-06",{"yhat":2,"k":.1},reference=True)["value"],math.exp(2.1))
    def test_existing_pixel(self):
        r=carbon_change(10,.1)
        self.assertAlmostEqual(r["biomass_t"],11)
        self.assertAlmostEqual(r["co2_t"],11*.47*44/12)
        self.assertIsNone(carbon_change(10,None)["co2_t"])
if __name__=="__main__":unittest.main()
