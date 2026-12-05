import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from osm_context import query,parse,parse_map_xml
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
    def test_xml_public_map_fallback(self):
        xml=b'<osm version="0.6"><node id="1" lat="0" lon="0"/><node id="2" lat="0.005" lon="0.005"/><way id="3"><nd ref="1"/><nd ref="2"/><tag k="highway" v="track"/></way><way id="4"><nd ref="999"/><tag k="building" v="yes"/></way></osm>'
        r=parse_map_xml(xml,(0,0,.01,.01))
        self.assertEqual(r["feature_counts"],{"road_candidate":1})
        self.assertEqual(r["skipped"]["invalid_geometry"],1)
        self.assertIsNone(r["snapshot_utc"])
        self.assertFalse(r["historical_evidence"])
        self.assertFalse(r["features"][0]["properties"]["width_inferred"])
if __name__=="__main__":unittest.main()
