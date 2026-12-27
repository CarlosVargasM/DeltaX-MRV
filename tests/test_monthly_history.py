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
        def analyse(item,group,on_pixels):
            tries.append(1);on_pixels("NDVI")
            if len(tries)>1:on_pixels("NDMI")
            return None,[] if len(tries)>1 else ["cut"]
        with mock.patch.object(monthly_h3,"analyse_scene",analyse),mock.patch.object(monthly_h3.time,"sleep"):
            saved=[];self.assertFalse(monthly_h3.read_scene({},[],lambda n:n,saved.append))
        self.assertEqual((len(tries),saved),(2,["NDVI","NDMI"]))

if __name__=="__main__":unittest.main()
