import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from cultivation_satellite import classify,contrast
from parameters import load
class CultivationRule(unittest.TestCase):
    def model(self):
        return dict(code="synthetic",status="approved",scope_code="PILOT-10HA",valid_from="2026-01-01",valid_to="2026-12-31",
            min_observations=3,min_span_days=20,features_json='["NDVI_mean"]',coefficients_json='[20]',intercept=-10,
            lower_probability=.2,upper_probability=.8,calibration_evidence="synthetic test",independent_validation_evidence="synthetic test")
    def test_no_production_model(self):
        self.assertEqual(classify({"NDVI_mean":.9},load()["cultivation_satellite_models"],"PILOT-10HA","2026-02-01","2026-03-01",3)[0],"undetermined")
    def test_independent_of_reference(self):
        for x,expected in [(.9,"cultivated"),(.1,"noncultivated"),(.5,"undetermined")]:
            label,_,_=classify({"NDVI_mean":x},[self.model()],"PILOT-10HA","2026-02-01","2026-03-01",3)
            self.assertEqual(label,expected)
            for ref in (None,"cultivated","noncultivated"):
                contrast(label,ref)
                self.assertEqual(label,expected)
        self.assertEqual(contrast("cultivated","noncultivated"),"disagreement")
        self.assertEqual(contrast("cultivated",None),"reference_missing_or_ambiguous")
    def test_insufficient_or_unapproved(self):
        m=self.model()
        self.assertEqual(classify({},[m],"PILOT-10HA","2026-02-01","2026-03-01",3)[0],"undetermined")
        self.assertEqual(classify({"NDVI_mean":.9},[m],"PILOT-10HA","2026-02-01","2026-02-05",3)[0],"undetermined")
        m["status"]="draft"
        self.assertEqual(classify({"NDVI_mean":.9},[m],"PILOT-10HA","2026-02-01","2026-03-01",3)[0],"undetermined")
