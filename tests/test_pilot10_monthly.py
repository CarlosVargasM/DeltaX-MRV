import sys,sqlite3,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from parameters import initialize
from pilot10_monthly import periods,summarize
from pilot10_formula_execution import compare_co2
class Monthly(unittest.TestCase):
    def test_period(self):
        p=list(periods("2025-12","2026-12"))
        self.assertEqual(len(p),13)
        self.assertEqual(str(p[0][0]),"2025-12-01")
        self.assertEqual(str(p[-1][1]),"2026-12-31")
    def test_cross_year_and_missing_month(self):
        db=sqlite3.connect(":memory:")
        initialize(db)
        for run,day,amount in (("a","2025-12-20",10),("b","2026-01-20",8),("c","2026-03-20",12)):
            db.execute("INSERT INTO biomass_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",(run,"PILOT-10HA",int(day[:4]),run,day,"same_manifest","DELTAX-LINEAR","2","{}","same_engine",day))
            db.execute("INSERT INTO biomass_pixel_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(run,"grid:1:1",1,1,.01,"{}","calculated","[]",amount,amount,amount*.47,amount*.47*44/12))
        compare_co2(db,["a","b","c"])
        months=[{"month":m,"partial":False,"status":"no_data" if m=="2026-02" else "selected"} for m in ("2025-12","2026-01","2026-02","2026-03")]
        result=summarize(db,months,10)
        self.assertAlmostEqual(result[1]["delta_biomass_t"],-2)
        self.assertAlmostEqual(result[1]["delta_co2_t"],-2*.47*44/12)
        self.assertAlmostEqual(result[1]["delta_biomass_pct"],-20)
        self.assertIsNone(result[2]["biomass_t"])
        self.assertIsNone(result[3]["delta_co2_t"])
        db.close()
if __name__=="__main__":unittest.main()
