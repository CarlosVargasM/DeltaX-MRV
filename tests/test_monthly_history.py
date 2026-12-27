import json,sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest import mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from month_period import months
from monthly_queue import pending
from consolidate_monthly import merge
import monthly_h3

TODAY=date(2026,12,26)
def archive(rows,sha="a",cells=None):
    return {"geometry_sha256":sha,"monthly":[{"month":m,"status":s,"totals":t} for m,s,t in rows],"cells_month":cells,"cells":{cells:1} if cells else {}}

class MonthlyHistoryTests(unittest.TestCase):
    def test_period_is_not_written_in_the_code(self):
        default=months(today=TODAY)
        self.assertEqual((len(default),default[0],default[-1]),(60,"2021-12","2026-11"))
        self.assertEqual(months("2025-11","2026-02",TODAY),["2025-11","2025-12","2026-01","2026-02"])
        for bad in (("2026-02","2026-01"),("2026-01","2027-01")):
            with self.assertRaises(ValueError):months(*bad,TODAY)

    def test_a_month_waits_for_its_last_scenes(self):
        for day,last in ((date(2027,1,1),"2026-11"),(date(2027,1,5),"2026-11"),(date(2027,1,6),"2026-12"),(date(2027,3,2),"2027-01")):
            self.assertEqual((months(today=day)[-1],len(months(today=day))),(last,60))
        self.assertEqual(months("2026-12","2026-12",date(2027,1,1)),["2026-12"])

    def test_queue_covers_the_master_and_skips_complete_months(self):
        with tempfile.TemporaryDirectory() as folder:
            queue=pending(folder,start="2026-10",end="2026-11",today=TODAY);ids={q["territory"] for q in queue}
            self.assertEqual(len(queue),2*len(ids));self.assertEqual({q["month"] for q in queue[:len(ids)]},{"2026-11"})
            ident=queue[0]["territory"];from_master=__import__("master_aoi").parcel_collection(ident)["metadata"]["geometry_sha256"]
            for sha,left in ((from_master,1),("other geometry",2)):
                Path(folder,ident+".json").write_text(json.dumps(archive([("2026-11","complete",1),("2026-10","incomplete",1)],sha)))
                self.assertEqual(len(pending(folder,[ident],"2026-10","2026-11",today=TODAY)),left)
            with self.assertRaises(ValueError):pending(folder,["NOT-HERE"])

    def test_published_months_are_not_lost_or_worsened(self):
        old=archive([("2026-09","complete",1),("2026-10","complete",1)],cells="2026-10")
        new=merge(old,archive([("2026-10","incomplete",2),("2026-11","complete",2)],cells="2026-11"))
        self.assertEqual([(m["month"],m["totals"]) for m in new["monthly"]],[("2026-09",1),("2026-10",1),("2026-11",2)])
        self.assertEqual((new["complete_months"],new["cells_month"]),(3,"2026-11"))
        self.assertEqual(len(merge(old,archive([("2026-11","complete",2)],"b"))["monthly"]),1)

    def test_a_repeated_scene_is_recorded_once(self):
        tries=[]
        def analyse(item,group,on_pixels,vegetation):
            self.assertFalse(vegetation);tries.append(1);on_pixels("NDVI")
            if len(tries)>1:on_pixels("NDMI")
            return None,[] if len(tries)>1 else ["cut"]
        with mock.patch.object(monthly_h3,"analyse_scene",analyse),mock.patch.object(monthly_h3.time,"sleep"):
            saved=[];self.assertFalse(monthly_h3.read_scene({},[],lambda n:n,saved.append))
        self.assertEqual((len(tries),saved),(2,["NDVI","NDMI"]))

    def test_scenes_measured_together_keep_the_catalogue_order(self):
        import gzip,time
        from master_aoi import parcel_collection
        features=parcel_collection("SV-01")["features"][:1]
        items=[{"id":f"S{i}","properties":{"datetime":f"2026-11-{i+1:02d}T16:00:00Z"}} for i in range(9)]
        def read(item,group,capture,commit):
            number=int(item["id"][1:]);time.sleep(.01*(9-number))
            commit({"parcel_id":str(group[0]["id"]),"indicator":"NDVI","scene":item["id"],"datetime":item["properties"]["datetime"],"hexagons":{},
                "parcel":{"quality":"insufficient","valid_pixels":0,"valid_fraction":0}})
            return ["cut"] if number==4 else []
        with tempfile.TemporaryDirectory() as folder,mock.patch.object(monthly_h3,"discover_all",return_value=items),mock.patch.object(monthly_h3,"read_scene",read):
            with self.assertRaises(SystemExit):monthly_h3.run(features,"2026-11",Path(folder))
            with gzip.open(Path(folder,"observations.jsonl.gz"),"rt") as log:self.assertEqual([json.loads(l)["scene"] for l in log],[i["id"] for i in items])
            self.assertEqual([e["scene"] for e in json.loads(Path(folder,"month.json").read_text())["summary"]["errors"]],["S4"])

    def test_publication_distinguishes_incomplete_months_from_failures(self):
        import os,subprocess
        text=(Path(__file__).resolve().parents[1]/".github/workflows/monthly-history.yml").read_text(encoding="utf-8")
        block=text.split("        id: join\n        run: |\n")[1].split("      - name:")[0]
        script="\n".join(line[10:] for line in block.splitlines())
        for codes,failed in (({"A":0,"B":75,"C":0},""),({"A":1,"B":0,"C":75}," A")):
            with tempfile.TemporaryDirectory() as folder:
                root=Path(folder)
                for t in codes:(root/"monthly"/t/"2026-11").mkdir(parents=True)
                (root/"python").write_text("#!/bin/bash\n[[ $1 == *consolidate* ]] || exit 0\necho \"$3\" >> seen\ncase $3 in "+" ".join(f"monthly/{t}/) exit {c};;" for t,c in codes.items())+" esac\n")
                (root/"python").chmod(0o755)
                r=subprocess.run(["bash","--noprofile","--norc","-eo","pipefail","-c",script],cwd=root,env={**os.environ,"PATH":folder+":"+os.environ["PATH"],"GITHUB_OUTPUT":str(root/"out")},capture_output=True,text=True)
                self.assertEqual(r.returncode,0,r.stderr);self.assertEqual((root/"out").read_text(),"failed="+failed+"\n")
                self.assertEqual(len((root/"seen").read_text().split()),3)

if __name__=="__main__":unittest.main()
