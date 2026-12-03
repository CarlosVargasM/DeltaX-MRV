import sys,unittest,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from formula_engine import calculate,value,registry
from pixel_carbon import carbon_change

class FormulaExecution(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(registry()),92)
    def test_all_numeric_and_missing(self):
        # Synthetic arithmetic fixtures, never pilot observations.
        overrides={"IPCC-25":{"t1":1,"t2":2},"NOAA-VCI":{"NDVI_min":0.1,"NDVI_max":.9},"NOAA-TCI":{"BT_min":280,"BT_max":310,"BT":295},"ESA-4-5":{"sigma_m":2,"sigma_v":1,"sigma_g":3},"VM0047-A7":{"SE_wp":.2,"SE_control":.3},"GEDI-07":{"alpha":.05,"dof":10},"NBR":{"B08":.8,"B12":.2},"NDMI":{"B08":.8,"B11":.2},"NDRE":{"B08":.8,"B05":.2},"NDVI":{"B08":.8,"B04":.2},"EVI":{"B08":.8,"B04":.2,"B02":.1},"SAVI":{"B08":.8,"B04":.2},"USGS-MSAVI":{"NIR":.8,"R":.2},"USGS-NBR2":{"SWIR1":.8,"SWIR2":.2}}
        for code,spec in registry().items():
            with self.subTest(code=code):
                vals={k:([.4,.6] if k in spec["vector_inputs"] else .5) for k in json.loads(spec["inputs_json"])}
                vals.update(overrides.get(code,{}))
                r=calculate(code,vals,reference=True)
                self.assertEqual(r["status"],"calculated",r)
                self.assertEqual(calculate(code,{},reference=True)["status"],"no_data")
    def test_special(self):
        self.assertAlmostEqual(calculate("AQUACROP-B",{"WPstar":2,"Tr":[1,3],"ETo":[2,6]},reference=True)["value"],2)
        self.assertAlmostEqual(calculate("GEDI-04",{"p0":1,"p_j":[2,3],"z_j":[4,5]},reference=True)["value"],24)
        self.assertAlmostEqual(calculate("VR-20",{"M_SF":[2,4],"NC_SF":[.1,.2]},reference=True)["value"],1)
        self.assertEqual(calculate("TOTAL",{"B_i":[1,2,3]},reference=True)["value"],6)
        self.assertEqual(calculate("EXACT-V7-ANNUAL-MAX",{"M_practice":[1,4,2]},reference=True)["value"],4)
        interval=calculate("GEDI-07",{"yhat":10,"alpha":.05,"dof":10,"SE":1},reference=True)["value"]
        self.assertAlmostEqual(interval[0],7.771861148,places=6);self.assertAlmostEqual(interval[1],12.228138852,places=6)
        self.assertAlmostEqual(calculate("VA-03",{"M_sample":10,"D":2,"N":1,"OC":1},reference=True)["value"],100000/math.pi)
        self.assertAlmostEqual(calculate("WAPOR-FPAR",{"NDVI":.8},reference=True)["value"],.8446)
        with self.assertRaises(ValueError):calculate("VR-20",{"M_SF":[2,4],"NC_SF":[.1]},reference=True)
        with self.assertRaises(ValueError):calculate("IPCC-25",{"C_t2":2,"C_t1":1,"t1":1,"t2":1},reference=True)
        self.assertIsNone(calculate("WAPOR-FPAR",{"NDVI":-.1},reference=True)["value"])
    def test_existing(self):
        self.assertAlmostEqual(value("BIOMASA",AGBD=12,area_ha=.04),.48)
        self.assertAlmostEqual(value("CO2",C=value("CARBONO",B=.48)),.48*.47*44/12)
        self.assertAlmostEqual(value("DELTA-CO2",B_t=12,B_0=10),2*.47*44/12)
        self.assertIsNone(value("BIOMASA",area_ha=.04))
        with self.assertRaises(ValueError):calculate("ESA-3-6",{"H":2,"p1":3,"p2":2})
        self.assertAlmostEqual(carbon_change(10,.1)["co2_t"],11*.47*44/12)
        self.assertIsNone(carbon_change(10,None)["co2_t"])
if __name__=="__main__":unittest.main()
