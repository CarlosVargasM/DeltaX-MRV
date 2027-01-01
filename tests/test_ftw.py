import sys, unittest, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import ftw_parcels as f
class TestFTW(unittest.TestCase):
    def test_zone(self):
        self.assertEqual(f.zones([-88.21,13.76,-88.19,13.79]),[16])
        self.assertEqual(f.zones([-90.01,13,-89.99,14]),[15,16])
    def test_source(self):
        self.assertTrue(f.urls(2025,[-88.21,13.76,-88.19,13.79])[0][1].endswith("/2025/zone=16/utm16.parquet"))
        with self.assertRaises(ValueError):f.urls(2026,[-88.21,13.76,-88.19,13.79])
    def test_id(self):
        self.assertEqual(f.candidate_id(2025,16,"a"),f.candidate_id(2025,16,"a"))
        self.assertNotEqual(f.candidate_id(2024,16,"a"),f.candidate_id(2025,16,"a"))
    def test_spatial_lookup(self):
        c=f.db()
        try:
            with tempfile.TemporaryDirectory() as d:
                file=str(Path(d)/"test.parquet")
                c.execute("""CREATE TABLE fields AS SELECT 'inside' id, 10000.0 "metrics:area", 80.0 score, ST_AsWKB(ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 1,0 0))')) geometry UNION ALL SELECT 'outside',20000.0,90.0,ST_AsWKB(ST_GeomFromText('POLYGON((2 2,3 2,3 3,2 3,2 2))'))""")
                c.execute("COPY fields TO ? (FORMAT PARQUET)",[file])
                result=f.query([.1,.1,.9,.9],connection=c,partitions=[(31,file)])
                self.assertEqual(result["metadata"]["count"],1)
                p=result["features"][0]["properties"]
                self.assertEqual(p["area_ha"],1)
                self.assertIsNone(p["deltax_parcel_id"])
        finally:c.close()
if __name__=="__main__":unittest.main()
