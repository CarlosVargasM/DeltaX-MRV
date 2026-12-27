import datetime as dt
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import spectral_catalog as cat
import copernicus_candidates as c

class TestCatalog(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(cat.CORE),6)
        self.assertEqual(len(cat.INDICES),34)
        self.assertEqual(len(cat.CATALOG["indices"]),len(cat.INDICES))
        for name,row in cat.INDICES.items():
            self.assertEqual(row["resolution_m"],max(cat.BAND_RESOLUTION[b] for b in row["bands"]))
            self.assertEqual(len(row["bands"]),len(set(row["bands"])))
            self.assertTrue(row["reference"].startswith("https://"))
        self.assertEqual(cat.resolve("NDII"),"NDMI")
        self.assertEqual(cat.resolve("NDTI"),"NBR2")
    def test_domains_and_formula(self):
        b={"B08":.6,"B04":.2,"B03":.3,"B02":.1,"B05":.4,"B06":.5,"B11":.25,"B12":.2}
        self.assertAlmostEqual(cat.evaluate("EVI2",b,4),2.5*.4/(.6+2.4*.2+1))
        self.assertAlmostEqual(cat.evaluate("NDVI",b,4),.5)
        self.assertIsNone(cat.evaluate("NDVI",b,6))
        self.assertIsNotNone(cat.evaluate("NDWI",b,6))
        self.assertIsNone(cat.evaluate("NDWI",b,9))
        self.assertIsNotNone(cat.evaluate("NDSI_SNOW",b,11))
        self.assertIsNone(cat.evaluate("MNDWI",b,11))
        self.assertAlmostEqual(cat.evaluate("NDBI",b,4),-cat.evaluate("NDMI",b,4))
        self.assertIsNone(cat.evaluate("GCI",{**b,"B03":0},4))
        self.assertIsNone(cat.evaluate("NDVI",{**b,"B08":-0.01},4))
    @unittest.skipUnless(shutil.which("node"),"Node unavailable")
    def test_python_javascript_parity(self):
        samples=[
          {"B08":.6,"B04":.2,"B03":.3,"B02":.1,"B05":.4,"B06":.5,"B11":.25,"B12":.2,"SCL":4,"dataMask":1},
          {"B08":.2,"B04":.6,"B03":.3,"B02":.1,"B05":.4,"B06":.2,"B11":.25,"B12":.2,"SCL":4,"dataMask":1},
          {"B08":.6,"B04":.2,"B03":.3,"B02":.1,"B05":.4,"B06":.5,"B11":.25,"B12":.2,"SCL":6,"dataMask":1},
          {"B08":.6,"B04":.2,"B03":.3,"B02":.1,"B05":.4,"B06":.5,"B11":.25,"B12":.2,"SCL":11,"dataMask":1},
          {"B08":0,"B04":0,"B03":0,"B02":0,"B05":0,"B06":0,"B11":0,"B12":0,"SCL":4,"dataMask":0},
        ]
        script="const samples="+json.dumps(samples)+";\nconst result={};\n"
        for name in cat.INDICES:
            script+="{\n"+c.evalscript(name)+f'\nresult[{json.dumps(name)}]=samples.map(s=>{{const r=evaluatePixel(s);return r.dataMask[0] ? r.index[0]:null;}});\n}}\n'
        script+="console.log(JSON.stringify(result));"
        actual=json.loads(subprocess.check_output(["node","-e",script],text=True))
        for name in cat.INDICES:
            for sample,js in zip(samples,actual[name]):
                py=cat.evaluate(name,sample,sample["SCL"],bool(sample["dataMask"]))
                if py is None:self.assertIsNone(js,name)
                else:self.assertAlmostEqual(py,js,places=10,msg=name)
    def test_derived_ndbi_uses_existing_ndmi(self):
        d=dt.date(2026,12,1)
        with tempfile.TemporaryDirectory() as tmp:
            store=c.CandidateStore(Path(tmp)/"copernicus_candidates.sqlite")
            g={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,0]]]}
            gh=c.digest(g)
            stats={"sample_count":5,"valid_count":5,"mean":.2,"min":.1,"max":.3,"std":.05}
            store.put("T","P","M",gh,"NDMI",d,"statistical",stats)
            class NoNetwork:
                def report(self):return {"http_requests_attempted":0}
            out=c.run_candidates(NoNetwork(),store,"T",[{"id":"P","geometry":g}],"M",d,d+dt.timedelta(days=1),["NDBI"],"auto")
            result=store.get("T","P","M",gh,"NDBI",d,"statistical")
            self.assertEqual(result["mean"],-.2);self.assertEqual(result["min"],-.3);self.assertEqual(result["max"],-.1)
            self.assertEqual(out["counts"]["candidate"],1)
            store.db.close()
if __name__=="__main__":unittest.main()
