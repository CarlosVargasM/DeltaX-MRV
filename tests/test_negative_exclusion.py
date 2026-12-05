import sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from sentinel_indices import calculate,SPECS
from negative_review import negative_rate
from sentinel_ndvi import ndvi_stats
import pixel_audit
from rasterio.transform import from_origin

class NegativeExclusionTest(unittest.TestCase):
    def test_threshold_informational(self):
        self.assertFalse(negative_rate(1,100)["negative_alert"])
        self.assertTrue(negative_rate(2,100)["negative_alert"])
        self.assertEqual(negative_rate(2,100)["negative_rate_status"],"continue_with_email_alert")
        self.assertIsNone(negative_rate(0,0)["negative_percent"])
    def test_all_six_exclude_negatives_preserve_zero_and_evidence(self):
        for name in SPECS:
            keys=SPECS[name][2]
            b={"nir":np.array([[.2,.4,.6]],dtype=float),keys[1]:np.array([[.4,.4,.2]],dtype=float)}
            if "blue" in keys:b["blue"]=np.array([[.1,.1,.1]])
            scl=np.full((1,3),4)
            inside=np.ones((1,3),bool)
            report,op,raw=calculate(name,b,scl,inside,min_coverage=0,return_raw=True)
            self.assertLess(raw[0,0],0,name)
            self.assertTrue(np.isnan(op[0,0]),name)
            self.assertEqual(op[0,1],0,name)
            self.assertEqual(report["valid_pixels"],2,name)
            self.assertEqual(report["excluded_negative_pixels"],1,name)
            self.assertEqual(report["negative_review"]["valid_measurements"],3,name)
            self.assertTrue(report["negative_review"]["negative_alert"],name)
            self.assertAlmostEqual(report["mean"],float(np.nanmean(op)),places=6)
            with tempfile.TemporaryDirectory() as d:
                a=pixel_audit.save(d,"test",name,b,b,scl,inside,raw,from_origin(0,10,10,10),"EPSG:32616",calculation_pixels=op)
                self.assertEqual(a["status"],"passed")
                with np.load(Path(d)/a["file"]) as f:
                    self.assertLess(f["actual"][0,0],0)
                    self.assertTrue(np.isnan(f["operational"][0,0]))
    def test_no_operational_data_is_null(self):
        b={"nir":np.array([[.1]]),"red":np.array([[.4]])}
        r,op,raw=calculate("NDVI",b,np.array([[4]]),np.array([[True]]),return_raw=True)
        self.assertIsNone(r["mean"])
        self.assertEqual(r["valid_pixels"],0)
        self.assertTrue(np.isnan(op[0,0]))
        self.assertLess(raw[0,0],0)
    def test_standalone_ndvi(self):
        r=ndvi_stats(np.array([[.4,.2]]),np.array([[.2,.6]]),np.array([[4,4]]),np.array([[True,True]]))
        self.assertEqual(r["valid_pixels"],1)
        self.assertEqual(r["excluded_negative_pixels"],1)
        self.assertAlmostEqual(r["ndvi_mean"],.5)

if __name__=="__main__":unittest.main()
