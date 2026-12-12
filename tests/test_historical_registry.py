import copy
import unittest
from engine.historical_registry import connect, ingest, select

def sample():
    return {"country":"SV","provider":"ESA","dataset":"sentinel-2-c1-l2a","product_version":"test",
            "source_id":"synthetic-test-only","source_uri":"https://example.invalid/test","sensor":"S2A",
            "acquired_at":"2025-05-31T18:00:00Z","support":{"id":"p1","type":"pixel","crs":"EPSG:32616","grid_id":"test","row":1,"col":2,"resolution_m":10},
            "variable":"NDMI","unit":"1","method_version":"test","kind":"derived","value":-0.1,"quality":{"status":"synthetic"},"uncertainty":None}

class RegistryTest(unittest.TestCase):
    def test_deduplicate_and_keep_negatives(self):
        c=connect(":memory:")
        self.assertEqual(ingest(c,[sample(),sample()]),{"inserted":1,"identical_duplicates":1})
        r=list(select(c))[0]
        self.assertEqual(r["period"],"baseline")
        self.assertEqual(r["value"],-0.1)
    def test_sensor_and_dates_stay_separate(self):
        c=connect(":memory:");a=sample();b=copy.deepcopy(a)
        b.update(sensor="L8",dataset="landsat-c2",acquired_at="2025-06-01T00:00:00Z")
        b["support"].update(grid_id="landsat",resolution_m=30)
        ingest(c,[a,b])
        self.assertEqual([x["period"] for x in select(c)],["baseline","monitoring"])
    def test_conflicting_record_cannot_replace(self):
        c=connect(":memory:");a=sample();ingest(c,[a]);a["value"]=0.3
        with self.assertRaises(ValueError):ingest(c,[a])
        self.assertEqual(list(select(c))[0]["value"],-0.1)
    def test_missing_is_not_zero(self):
        c=connect(":memory:");a=sample();a["value"]=None
        with self.assertRaises(ValueError):ingest(c,[a])
        a["quality"]["missing_reason"]="cloud"
        ingest(c,[a]);self.assertIsNone(list(select(c))[0]["value"])
    def test_prebaseline_rejected(self):
        a=sample();a["acquired_at"]="2015-05-31T23:59:59Z"
        with self.assertRaises(ValueError):ingest(connect(":memory:"),[a])
