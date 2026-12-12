import sys,unittest,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from rebuild_master_geometries import validate_master,parameters,select_cooperative,area_and_validate
from shapely.geometry import box,mapping

class FTWMasterTests(unittest.TestCase):
    def test_dynamic_ids_and_sql(self):
        rows=[{"id":f"SV-{i:02d}"} for i in range(1,27)]
        self.assertEqual(len(validate_master(rows)),26)
        with self.assertRaises(ValueError):validate_master(rows+[rows[0]])
        with sqlite3.connect(":memory:") as c:
            a=parameters(c);b=parameters(c)
            self.assertEqual(a,b)
            self.assertEqual(a["radii_km"],"2,5,10,20,25,30,40,50")
            self.assertEqual(a["relative_tolerance"],"0.01")
    def test_master_target_passed_to_existing_selector(self):
        with sqlite3.connect(":memory:") as c:p=parameters(c)
        rows=[]
        for i in range(4):
            g=box(-88.0+i*.001,13.0,-88.0+i*.001+.0006,13.0006)
            rows.append({"type":"Feature","id":str(i),"geometry":mapping(g),"properties":{"source":"FTW","year":2025}})
        calls=[]
        def lookup(bounds,year,limit):
            calls.append((year,limit))
            return {"features":rows,"metadata":{"truncated":False}}
        row={"id":"SV-26","reference":{"lat":13.0,"lon":-88.0},"reported_area_ha":8}
        result=select_cooperative(row,p,lookup)
        self.assertEqual(result["metadata"]["target_area_ha"],8)
        self.assertEqual(result["metadata"]["scope"],"SV-26-FTW-CANDIDATES")
        self.assertEqual(calls[0],(2025,10000))
        self.assertTrue(result["features"])
        self.assertAlmostEqual(area_and_validate(result["features"],row["reference"],2025),result["metadata"]["union_area_ha"],places=3)
