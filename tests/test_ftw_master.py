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
            self.assertEqual(a["radii_km"],"0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1,1.25,1.5,1.75,2,2.25,2.5,2.75,3,3.25,3.5,3.75,4,4.25,4.5,4.75,5,5.5,6,6.5,7,7.5,8,8.5,9,9.5,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50")
            self.assertEqual(len(a["radii_km"].split(",")),76)
            c.execute("UPDATE ftw_selection_parameters SET value='2,5,10,20,25,30,40,50',version='1.0' WHERE code='radii_km'")
            self.assertEqual(parameters(c)["radii_km"],a["radii_km"])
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

    def test_combination_can_skip_large_field(self):
        from optimize_ftw import optimize
        from pyproj import CRS,Transformer
        from shapely.ops import transform
        local=CRS.from_proj4("+proj=laea +lat_0=13 +lon_0=-88 +datum=WGS84 +units=m")
        inverse=Transformer.from_crs(local,"EPSG:4326",always_xy=True).transform
        areas=[40,35,18,20,5,2]
        fields=[]
        for i,a in enumerate(areas):
            g=transform(inverse,box(i*300,0,i*300+200,a*50))
            fields.append({"type":"Feature","id":str(i),"geometry":mapping(g),"properties":{"source":"FTW","year":2025}})
        def lookup(bounds,year,limit):return {"features":fields,"metadata":{"truncated":False}}
        fc={"features":fields[:3],"metadata":{"selected_radius_km":2,"search_history":[]}}
        result=optimize(13,-88,100,2025,[2],.01,10000,lookup,fc,set())
        self.assertTrue(result["metadata"]["within_tolerance"])
        self.assertAlmostEqual(area_and_validate(result["features"],{"lat":13,"lon":-88},2025),100,places=3)
        self.assertNotEqual({f["id"] for f in result["features"]},{"0","1","2"})
