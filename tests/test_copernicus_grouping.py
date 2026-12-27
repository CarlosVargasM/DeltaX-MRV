import datetime as dt,json,shutil,subprocess,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import copernicus_candidates as c
D=dt.date(2026,12,1);E=D+dt.timedelta(days=3)
NAMES=list(c.SPECS)
G={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,0]]]}
STATS={"sampleCount":100,"noDataCount":20,"mean":.4,"min":.1,"max":.8,"stDev":.1}
class Fake:
    def __init__(self,fail=None):self.calls=[];self.fail=fail
    def statistical_group(self,b,start,end,names):
        self.calls.append(("stats",start,end,tuple(names)))
        if self.fail:raise self.fail
        return {d:{n:c.numeric_stats(STATS) for n in names} for d in c.date_range(start,end)}
    def process(self,b,day,name):
        self.calls.append(("process",day,name));return c.numeric_stats(STATS)
    def report(self):return {"http_requests_attempted":len(self.calls)}
class GroupTests(unittest.TestCase):
    def run_group(self,store,fake,names=NAMES):
        return c.run_candidates(fake,store,"T",[{"id":"P","geometry":G}],"M",D,E,names,"auto",project=lambda g,r:{"res":r})
    def test_all_34_two_requests_and_no_duplicates(self):
        with tempfile.TemporaryDirectory() as t:
            store=c.CandidateStore(Path(t)/"copernicus_candidates.sqlite")
            fake=Fake();r=self.run_group(store,fake)
            self.assertEqual(len(fake.calls),2)
            self.assertEqual(r["counts"]["candidate"],34*3)
            self.assertEqual(r["previous_per_index_requests_planned"],33)
            self.assertEqual(r["planned_statistical_request_reduction"],31)
            other=Fake();r=self.run_group(store,other)
            self.assertEqual(len(other.calls),0);self.assertEqual(r["counts"]["cached"],34*3)
            store.db.close()
    def test_cached_gaps_do_not_repeat(self):
        days=list(c.date_range(D,E));names=["NDVI","EVI"]
        missing={(D,"NDVI"),(D,"EVI"),(D+dt.timedelta(days=1),"EVI"),(D+dt.timedelta(days=2),"EVI")}
        g=c.plan_groups(days,names,missing)
        self.assertEqual(len(g),2);self.assertEqual(g[0]["names"],tuple(names));self.assertEqual(g[1]["names"],("EVI",))
    def test_429_stops_without_process(self):
        with tempfile.TemporaryDirectory() as t:
            store=c.CandidateStore(Path(t)/"copernicus_candidates.sqlite");fake=Fake(c.ProviderError("http_error",429))
            r=self.run_group(store,fake);self.assertTrue(r["stopped_early"]);self.assertEqual(len(fake.calls),1);store.db.close()
    def test_parse_separate_masks(self):
        data={"status":"OK","data":[{"interval":c.interval(D),"outputs":{"NDVI":{"bands":{"B0":{"stats":STATS}}},"NDWI":{"bands":{"B0":{"stats":{"sampleCount":100,"noDataCount":90,"mean":.4,"min":.1,"max":.8,"stDev":.1}}}}}}]}
        result=c.parse_grouped(data,D,E,["NDVI","NDWI"])
        self.assertEqual(result[D]["NDVI"]["valid_count"],80);self.assertEqual(result[D]["NDWI"]["valid_count"],10)
        with self.assertRaises(c.ProviderError):c.parse_grouped(data,D,E,["NDVI","EVI"])
        with self.assertRaises(ValueError):c.grouped_evalscript(["NDVI","NDMI"])
    @unittest.skipUnless(shutil.which("node"),"Node unavailable")
    def test_grouped_evalscript_exact_parity_with_single(self):
        for res in (10,20):
            names=[n for n in NAMES if c.SPECS[n][0]==res and n!="NDBI"]
            samples=[{"B02":.1,"B03":.2,"B04":.3,"B05":.4,"B06":.5,"B08":.6,"B11":.2,"B12":.1,"SCL":s,"dataMask":1} for s in (4,5,6,9,11)]
            script=f"const samples={json.dumps(samples)};let grouped,setupResult;const singles={{}};\n"
            script+="{"+c.grouped_evalscript(names)+"\ngrouped=samples.map(evaluatePixel);setupResult=setup();}\n"
            for n in names:script+="{"+c.evalscript(n)+f"\nsingles[{json.dumps(n)}]=samples.map(evaluatePixel);}}\n"
            script+="console.log(JSON.stringify({grouped,singles,setupResult}));"
            r=json.loads(subprocess.check_output(["node","-e",script],text=True))
            self.assertEqual(r["setupResult"]["output"][-1]["bands"],names)
            for j,n in enumerate(names):
                for x,y in zip(r["grouped"],r["singles"][n]):
                    self.assertEqual(x[n],y["index"],n);self.assertEqual(x["dataMask"][j],y["dataMask"][0],n)
if __name__=="__main__":unittest.main()
