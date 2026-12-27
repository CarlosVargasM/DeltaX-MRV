import copy,json,re,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
from geometry_candidate import OFFICIAL,compare,isolated

class MasterProtectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.official=json.loads(OFFICIAL.read_text(encoding="utf-8"))

    def test_no_workflow_can_publish_the_masters(self):
        for path in sorted((ROOT/".github/workflows").glob("*.y*ml")):
            text=path.read_text(encoding="utf-8")
            head,_,body=text.partition("\njobs:\n")
            self.assertNotRegex(head,r"contents:\s*write|write-all",path.name)
            for job in re.split(r"\n(?=  [\w-]+:\n)","\n"+body):
                if not re.search(r"contents:\s*write|write-all|git push",job):continue
                with self.subTest(path.name):
                    release_jobs = {
                        "preserve-historical-sql.yml": {"preserve"},
                        "preserve-native-monthly.yml": {"preserve"},
                        "preserve-territorial-sql.yml": {"prepare", "preserve"},
                        "remove-historical-2015-2016.yml": {"remove"},
                        "restore-recovered-regression.yml": {"verify"},
                    }
                    name = re.match(r"\n  ([\w-]+):", job)
                    if name and name.group(1) in release_jobs.get(path.name, set()):
                        self.assertNotRegex(job, r"git\s+(push|add|commit)|write-all|gh\s+(repo|pr)\s|/git/(refs|trees|commits)|/contents/")
                        if "actions/checkout@" in job:
                            self.assertIn("persist-credentials: false", job)
                        self.assertIn("workflow_dispatch:", head)
                        self.assertIn("contents: read", head)
                        continue
                    self.assertIn("git diff --exit-code -- engine/",job,"the masters must be verified before publishing")
                    added=re.findall(r"git add ([^\n]+)",job)
                    self.assertTrue(added and all(a.startswith("data/") for a in added),added)
                    self.assertNotRegex(job,r"git commit [^\n]*-\w*a")

    def test_experiments_cannot_write_next_to_the_masters(self):
        for path in (ROOT,ROOT/"engine",ROOT/"engine/x",ROOT/"results/../engine"):
            with self.subTest(str(path)),self.assertRaises(ValueError):isolated(path)
        self.assertEqual(isolated(ROOT/"results"),ROOT/"results")

    def test_comparison_reports_every_change_and_never_replaces(self):
        same=compare(self.official,self.official);total=len(self.official["cooperatives"])
        self.assertEqual((same["identical"],same["territories"],same["replaces_master"]),(total,total,False))
        self.assertTrue(all(r["approved_by_owner"] for r in same["rows"]))
        changed=copy.deepcopy(self.official);first,second,*_=sorted(changed["cooperatives"])
        changed["cooperatives"][first]["sha256"]="0"*64
        changed["cooperatives"][second].update(status="error",error="source unavailable")
        report=compare(self.official,changed)
        self.assertEqual((report["different"],report["not_rebuilt"],report["identical"]),(1,1,total-2))
        self.assertEqual(report["rows"][1]["error"],"source unavailable")

if __name__=="__main__":unittest.main()
