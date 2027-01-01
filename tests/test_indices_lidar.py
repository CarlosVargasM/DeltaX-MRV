import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import numpy as np
from sentinel_indices import calculate, SPECS
from lidar import discover
class TestIndices(unittest.TestCase):
    def test_formulas(self):
        b={k:np.array([v,v,v]) for k,v in {"nir":.6,"red":.2,"blue":.1,"rededge1":.3,"swir16":.4,"swir22":.2}.items()}
        expected={"NDVI":.5,"EVI":1/2.05,"SAVI":.6/1.3,"NDRE":1/3,"NDMI":.2,"NBR":.5}
        for k,v in expected.items():
            r=calculate(k,b,np.array([4,9,5]),np.array([True,True,False]))
            self.assertEqual(r["valid_pixels"],1);self.assertAlmostEqual(r["mean"],v);self.assertEqual(r["quality"],"insufficient")
    def test_empty(self):
        r=calculate("NDVI",{"nir":np.array([.6]),"red":np.array([.2])},np.array([9]),np.array([True]))
        self.assertIsNone(r["mean"])
    def test_lidar_catalog_fixture(self):
        a={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}
        class Response:
            url="https://example.invalid"
            def raise_for_status(self):pass
            def json(self):return {"feed":{"entry":[{"id":"fixture"}]}}
        class Session:
            def get(self,url,**kwargs):
                assert kwargs["params"]["short_name"]=="ATL08"
                return Response()
        self.assertEqual(discover(a,"2025-01-01","2025-04-30","ATL08_V7",session=Session())["count"],1)
    def test_lidar_catalog_pagination(self):
        a={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}
        class Response:
            url="https://example.invalid"
            def __init__(self,n):self.n=n;self.headers={"CMR-Hits":"2","CMR-Search-After":"next"} if n==1 else {"CMR-Hits":"2"}
            def raise_for_status(self):pass
            def json(self):return {"feed":{"entry":[{"id":str(self.n)}]}}
        class Session:
            def get(self,url,**kw):
                return Response(2 if kw.get("headers",{}).get("CMR-Search-After")=="next" else 1)
        report=discover(a,"2025-01-01","2025-04-30","ATL08_V7",session=Session())
        self.assertEqual(report["count"],2)
        self.assertFalse(report["truncated"])
if __name__=="__main__":unittest.main()
