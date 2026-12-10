import sys,sqlite3,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from parameters import initialize
from formula_engine import calculate,registry,value
from formula_inputs import config,estimate
from pixel_carbon import carbon_change
class SingleModel(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:");self.db.execute("PRAGMA foreign_keys=ON");initialize(self.db)
    def tearDown(self):self.db.close()
    def test_only_one_catalogue_entry(self):
        self.assertEqual(self.db.execute("SELECT code,formula FROM formula_catalog").fetchall(),[("DELTAX-LINEAR","beta0+SUM(beta*X)")])
        self.assertNotIn("ESA-3-6",registry(self.db));self.assertNotIn("GEDI-05",registry(self.db))
    def test_missing_coefficients(self):
        self.db.execute("UPDATE biomass_config SET approved=0,intercept=NULL WHERE code='PILOT-10HA'")
        self.db.execute("UPDATE biomass_coefficients SET coefficient=NULL WHERE indicator='NDVI'")
        r=estimate(self.db,{"NDVI":.8},.01);self.assertIsNone(r["biomass_t"]);self.assertIn("beta_NDVI",r["missing"])
    def test_ndvi_source_equation(self):
        cfg=config(self.db)
        self.assertEqual(cfg["version"],"2")
        self.assertEqual(cfg["intercept"],-16)
        self.assertEqual(cfg["predictors"]["NDVI"]["coefficient"],80)
        self.assertTrue(cfg["approved"])
        row=self.db.execute("SELECT ndvi_offset,ndvi_multiplier,carbon_fraction,co2_molar_mass,carbon_molar_mass FROM biomass_model_source_parameters WHERE version='2'").fetchone()
        self.assertEqual(row,(.2,80,.47,44,12))
        r=estimate(self.db,{"NDVI":.8},.01)
        self.assertAlmostEqual(r["agbd_t_ha"],(.8-.2)*80)
        self.assertAlmostEqual(r["carbon_t"],(.8-.2)*80*.01*.47)
        self.assertAlmostEqual(r["co2_t"],(.8-.2)*80*.01*.47*44/12)
    def configure(self):
        # Synthetic in-memory fixtures only; never write these to the operational database.
        self.db.execute("UPDATE biomass_config SET intercept=2,calibration_ref='SYNTHETIC TEST',approved=1 WHERE code='PILOT-10HA'")
        self.db.execute("UPDATE biomass_coefficients SET coefficient=10 WHERE indicator='NDVI'")
    def test_numeric_ndvi(self):
        self.configure()
        r=estimate(self.db,{"NDVI":.8},.01)
        self.assertEqual(r["status"],"calculated");self.assertAlmostEqual(r["agbd_t_ha"],10)
        self.assertAlmostEqual(r["biomass_t"],.1);self.assertAlmostEqual(r["co2_t"],.1*.47*44/12)
        self.assertEqual(estimate(self.db,{"NDVI":-.1},.01)["status"],"excluded_negative")
        self.assertIsNone(estimate(self.db,{},.01)["biomass_t"])
    def test_multiple_predictors(self):
        self.configure()
        self.db.execute("UPDATE biomass_coefficients SET enabled=1,coefficient=4 WHERE indicator='EVI'")
        self.assertAlmostEqual(estimate(self.db,{"NDVI":.8,"EVI":.5},.01)["agbd_t_ha"],12)
        self.assertIsNone(estimate(self.db,{"NDVI":.8},.01)["agbd_t_ha"])
    def test_configuration_persists(self):
        self.configure();initialize(self.db);self.assertEqual(config(self.db)["intercept"],2)
    def test_temporal_co2(self):
        from pilot10_formula_execution import compare_co2
        for run,date in (("a","2026-11-23"),("b","2026-11-26"),("c","2026-12-01")):
            self.db.execute("INSERT INTO biomass_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",(run,"PILOT-10HA",2026,run,date,"same_manifest","DELTAX-LINEAR","2","{}","same_engine",date))
        for run,support,amount,status in (("a","grid:1:1",10,"calculated"),("b","grid:1:1",8,"calculated"),("c","grid:1:1",12,"calculated"),("a","grid:1:2",50,"calculated"),("b","grid:1:2",None,"no_data"),("c","other_grid:1:2",100,"calculated")):
            self.db.execute("INSERT INTO biomass_pixel_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(run,support,1,1,.01,"{}",status,"[]",None,None,None,amount))
        rows=compare_co2(self.db,["a","b","c"])
        self.assertEqual([x["delta_co2_t"] for x in rows],[-2,2,4])
        self.assertEqual([x["comparable_pixels"] for x in rows],[1,1,1])
        self.assertEqual([x["comparable_area_ha"] for x in rows],[.01,.01,.01])
        self.assertEqual(compare_co2(self.db,["a","b","c"]),rows)
        self.db.execute("DELETE FROM biomass_pixel_results WHERE run_id='c'")
        self.assertIsNone(compare_co2(self.db,["a","c"])[0]["delta_co2_t"])
    def test_conversion(self):
        self.assertAlmostEqual(carbon_change(10,.1)["co2_t"],11*.47*44/12)
if __name__=="__main__":unittest.main()
