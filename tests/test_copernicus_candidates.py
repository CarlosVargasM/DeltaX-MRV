import datetime as dt
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import copernicus_candidates as c
import copernicus_secondary as secondary

D=dt.date(2026,12,1)
E=D+dt.timedelta(days=2)
STATS={"sampleCount":100,"noDataCount":20,"mean":0.4,"min":0.1,"max":0.8,"stDev":0.1}
GEOM={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,0]]]}
BOUNDS={"geometry":GEOM,"bbox":[0,0,100,100],"properties":{"crs":"http://www.opengis.net/def/crs/EPSG/0/32631"}}
FEATURES=[{"id":"TEST","geometry":GEOM}]
def row(day,stats=STATS):
    return {"interval":c.interval(day),"outputs":{"index":{"bands":{"B0":{"stats":stats}}}}}
class Fake:
    def __init__(self,fail=None): self.fail=fail;self.calls=[]
    def statistical(self,b,start,end,n):
        self.calls.append(("statistical",start,end,n))
        if self.fail: raise self.fail
        return {d:c.numeric_stats(STATS) for d in c.date_range(start,end)}
    def process(self,b,day,n):
        self.calls.append(("process",day,n))
        return c.numeric_stats(STATS)
    def report(self):return {"http_requests_attempted":len(self.calls)}
class Test(unittest.TestCase):
    def test_evalscript(self):
        for name in c.SPECS:
            x=c.evalscript(name)
            self.assertIn("s.SCL===4 || s.SCL===5",x)
            self.assertIn("denominator>0.000001",x)
            self.assertIn("REFLECTANCE",x)
            self.assertIn("dataMask",x)
            self.assertIn("valid ? 1 : 0",c.evalscript(name,True))
    def test_registry_resolution_and_bands(self):
        path=Path(__file__).resolve().parents[1]/"engine/sql/001_parameters.sql"
        db=sqlite3.connect(":memory:"); db.executescript(path.read_text())
        for name,res,bands in db.execute("SELECT indicator,resolution_m,bands FROM indicator_parameters"):
            bandmap={"nir":"B08","red":"B04","blue":"B02","rededge1":"B05","swir16":"B11","swir22":"B12"}
            self.assertEqual(c.SPECS[name][:2],(res,tuple(bandmap[b] for b in bands.split(","))))
    def test_stats_missing_and_zero(self):
        data=c.parse_statistics({"status":"OK","data":[row(D)]},D,E)
        self.assertEqual(data[D]["valid_count"],80)
        self.assertNotIn(D+dt.timedelta(days=1),data)
        self.assertIsNone(c.numeric_stats({"sampleCount":100,"noDataCount":100})["mean"])
    def test_reject_bad_values_and_intervals(self):
        for stats in ({**STATS,"noDataCount":101},{**STATS,"mean":float("nan")},{**STATS,"mean":2}):
            with self.assertRaises(c.ProviderError):c.numeric_stats(stats)
        with self.assertRaises(c.ProviderError):c.parse_statistics({"data":[row(D),row(D)]},D,E)
        with self.assertRaises(c.ProviderError):c.parse_statistics({"data":[row(E)]},D,E)
    def test_payload(self):
        p=c.statistics_payload(BOUNDS,D,E,"NDRE")
        self.assertEqual(p["aggregation"]["resx"],20)
        self.assertFalse(p["input"]["data"][0]["processing"]["harmonizeValues"])
        self.assertEqual(c.process_payload(BOUNDS,D,"NDVI")["output"]["width"],10)
    def run_fake(self,store,client,provider="auto"):
        return c.run_candidates(client,store,"T",FEATURES,"master",D,E,["NDVI"],provider,project=lambda g,r:BOUNDS)
    def test_dedup_and_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            store=c.CandidateStore(Path(temp)/"copernicus_candidates.sqlite")
            fake=Fake(c.ProviderError("http_error",503))
            r=self.run_fake(store,fake)
            self.assertEqual(r["counts"]["candidate"],2)
            self.assertEqual(len(fake.calls),3)
            self.assertEqual(r["canonical_native_writes"],0)
            other=Fake(); r=self.run_fake(store,other)
            self.assertEqual(r["counts"]["cached"],2)
            self.assertEqual(other.calls,[])
            self.assertEqual(store.db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0],2)
            store.db.close()
    def test_quota_does_not_cascade(self):
        for status in (401,403,429):
            with tempfile.TemporaryDirectory() as temp:
                store=c.CandidateStore(Path(temp)/"copernicus_candidates.sqlite")
                fake=Fake(c.ProviderError("http_error",status))
                r=self.run_fake(store,fake)
                self.assertTrue(r["stopped_early"]);self.assertEqual(len(fake.calls),1)
                store.db.close()
    def test_complete_native_month_skips_paid_requests(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            (folder/"T.json").write_text(json.dumps({"geometry_sha256":"master","monthly":[{"month":"2026-12","status":"complete"}]}))
            completed=c.complete_months(folder,"T","master")
            self.assertEqual(completed,{"2026-12"})
            self.assertEqual(c.complete_months(folder,"T","different"),set())
            store=c.CandidateStore(folder/"copernicus_candidates.sqlite"); fake=Fake()
            r=c.run_candidates(fake,store,"T",FEATURES,"master",D,E,["NDVI"],"auto",project=lambda g,r:BOUNDS,completed=completed)
            self.assertEqual(r["counts"]["native_month_complete"],2)
            self.assertEqual(fake.calls,[])
            store.db.close()
    def test_no_native_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"canonical.sqlite"
            with self.assertRaises(ValueError):c.CandidateStore(path)
            self.assertFalse(path.exists())
    def test_missing_credentials_and_budget(self):
        with patch.dict("os.environ",{},clear=True):
            client=c.Client(5)
            with self.assertRaisesRegex(c.ProviderError,"missing_cdse_credentials"):client.login()
            self.assertEqual(client.requests,0)
        with self.assertRaisesRegex(c.ProviderError,"request_budget_exhausted"):c.Client(0).call(c.ODATA)
    def test_s3_inventory(self):
        path="/eodata/Sentinel-2/test.SAFE"
        class S3:
            def list_objects_v2(self,**kwargs):
                return {"Contents":[{"Key":kwargs["Prefix"]+"MTD_MSIL2A.xml","Size":10}],"IsTruncated":False}
        self.assertEqual(len(secondary.s3_objects(S3(),path,1)),1)
        with self.assertRaises(ValueError):secondary.s3_objects(S3(),"/eodata/",1)
if __name__=="__main__":unittest.main()
