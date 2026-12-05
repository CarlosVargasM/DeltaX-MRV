import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from missing_data import summarize,status,policy
class MissingDataTests(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(len(policy()),8)
        self.assertFalse(status()["missing_data_blocks_stage_closure"])
    def test_partial_and_total_missing(self):
        r=[dict(area_m2=100,observed_m2=80,missing_m2=20,**{"class":"cultivated"}),dict(area_m2=100,observed_m2=0,missing_m2=100,**{"class":"no_data"})]
        a=summarize(r,200,("cultivated","noncultivated"))
        self.assertEqual(a["no_data"]["percent"],60)
        self.assertEqual(a["cultivated"]["percent"],40)
        self.assertEqual(summarize(r[1:],100,("cultivated","noncultivated"))["no_data"]["percent"],100)
    def test_error_not_missing(self):
        r=dict(area_m2=100,observed_m2=0,missing_m2=100,status="processing_error",**{"class":"no_data"})
        with self.assertRaises(ValueError):summarize([r],100,("cultivated","noncultivated"))
    def test_no_reclassify_observed_missing(self):
        r=dict(area_m2=100,observed_m2=50,missing_m2=50,**{"class":"no_data"})
        with self.assertRaises(ValueError):summarize([r],100,("cultivated","noncultivated"))
    def test_no_unaccounted_area(self):
        with self.assertRaises(ValueError):summarize([],100,("cultivated","noncultivated"))
