import sys,unittest,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import numpy as np
from parameters import initialize,load
from coverage_gate import screen_grid,label,summary,require_research_opt_in,verified_product_status
from biomass_cover import assess_cover
class CoverageGate(unittest.TestCase):
    def test_registry(self):
        c=sqlite3.connect(":memory:");initialize(c);initialize(c)
        self.assertEqual(c.execute("pragma integrity_check").fetchone()[0],"ok")
        self.assertFalse(c.execute("pragma foreign_key_check").fetchall())
        d=load()
        self.assertEqual(len(d["coverage_screen_classes"]),12)
        self.assertEqual(len(d["coverage_gate_parameters"]),10)
        self.assertEqual(len(d["biomass_cover_rules"]),15)
        self.assertEqual(len(d["development_governance_requirements"]),10)
        self.assertEqual(d["spatial_resolution_requirements"][0]["max_native_resolution_m"],30)
    def test_all_classes(self):
        a=np.array([list(range(12))+[np.nan]])
        inside=np.ones(a.shape,bool)
        c,b=screen_grid(a,inside)
        s=summary(c,b,inside,20)
        self.assertEqual(sum(s["candidate_counts"].values()),13)
        self.assertEqual(s["verified_biomass_eligible_pixels"],0)
        self.assertIsNone(s["living_agb_t"])
        self.assertEqual(label(c[0,6]),("water_candidate","review_pending"))
        self.assertEqual(label(c[0,12]),("unknown","review_pending"))
    def test_cloud_mask(self):
        a=np.array([[4,5,6,9]]);m=np.ones(a.shape,bool);q=np.array([[False,True,False,False]])
        c,b=screen_grid(a,m,q)
        self.assertEqual(label(c[0,0],b[0,0])[0],"cloud_or_quality_excluded")
        self.assertEqual(label(c[0,2],b[0,2])[0],"water_candidate")
    def test_no_unverified_zero(self):
        for cover in ("water_no_vegetation","bare_soil","building_no_vegetation","parking_unpaved","parking_paved","road_unpaved","road_paved","other_impervious_no_vegetation"):
            self.assertIsNone(assess_cover(cover)["living_agb_t"])
            a=assess_cover(cover,quality_valid=True,surface_verified=True,whole_unit_verified=True,evidence_refs=["synthetic-only"])
            self.assertEqual(a["living_agb_t"],0.)
            self.assertIsNone(a["soil_carbon_t"])
        self.assertIsNone(assess_cover("mixed",quality_valid=True,surface_verified=True,whole_unit_verified=True,evidence_refs=["synthetic-only"])["living_agb_t"])
    def test_evidence_backed_product(self):
        a=assess_cover("bare_soil",quality_valid=True,surface_verified=True,whole_unit_verified=True,evidence_refs=["synthetic-only"])
        self.assertEqual(verified_product_status(a)["biomass_t"],0.)
        self.assertEqual(verified_product_status(a)["status"],"confirmed_zero_living_agb")
        self.assertIsNone(verified_product_status({"status":"validated_estimate","living_agb_t":5,"living_agb_co2_stock_t":8})["biomass_t"])
        self.assertIsNone(verified_product_status({"status":"validated_estimate","living_agb_t":-1,"living_agb_co2_stock_t":8,"evidence_refs":["synthetic-only"]})["biomass_t"])
    def test_block(self):
        require_research_opt_in(False)
        self.assertEqual(next(r for r in load()['coverage_gate_parameters'] if r['code']=='CG-07')['value'],'true')
        require_research_opt_in(True)
        self.assertIsNone(verified_product_status()["co2_stock_t"])
if __name__=="__main__":unittest.main()
