import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from osm_context import query,parse
class TestOSM(unittest.TestCase):
    def test_bounds(self):
        self.assertIn("out geom",query((-88.2,13.7,-88.19,13.71)))
        with self.assertRaises(ValueError):query((-88,13,-87,14))
    def test_context(self):
        bbox=(0,0,.01,.01)
        def geom(coords):return [{"lon":x,"lat":y} for x,y in coords]
        data={"osm3s":{"timestamp_osm_base":"2026-11-30T00:00:00Z"},"elements":[
            {"type":"way","id":1,"tags":{"building":"yes"},"geometry":geom([(0,0),(.005,0),(.005,.005),(0,0)])},
            {"type":"way","id":2,"tags":{"highway":"track"},"geometry":geom([(0,0),(.01,.01)])},
            {"type":"relation","id":3,"tags":{"landuse":"farmland"}}]}
        result=parse(data,bbox)
        self.assertEqual(result["feature_counts"],{"building_candidate":1,"road_candidate":1})
        self.assertEqual(result["features"][1]["geometry"]["type"],"LineString")
        self.assertFalse(result["features"][1]["properties"]["width_inferred"])
        self.assertEqual(result["skipped"]["relation_requires_topology"],1)
        self.assertIsNone(result["verified_crop_area_m2"])
        self.assertIsNone(result["verified_biomass_t"])
        self.assertFalse(result["historical_evidence"])
        with self.assertRaises(ValueError):parse({**data,"remark":"timeout"},bbox)
if __name__=="__main__":unittest.main()
