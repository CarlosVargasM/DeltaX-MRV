import base64,copy,gzip,hashlib,json,sqlite3,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
from ftw_coordinate_registry import APPROVED_STATUS,STATUS,populate,scope_approvals,unlinked_territories
MASTER=ROOT/"engine/DeltaX-Master-Cooperatives.json"
GEOMETRY=ROOT/"engine/DeltaX-Master-Geometries.json"

class ScopeApprovalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=json.loads(MASTER.read_text(encoding="utf-8"))
        cls.geometry=json.loads(GEOMETRY.read_text(encoding="utf-8"))
        cls.cooperatives=[r for r in cls.rows if r.get("entity_type")!="monitoring_site"]

    def test_every_cooperative_has_an_approved_scope_and_no_legal_claim(self):
        for row in self.cooperatives:
            rec=self.geometry["cooperatives"][row["id"]]
            self.assertEqual(row["territory_status"],APPROVED_STATUS)
            self.assertIs(rec["scope_approval"]["legal_boundary_verified"],False)
            raw=gzip.decompress(base64.b64decode(rec["geometry_gzip"],validate=True))
            self.assertEqual(hashlib.sha256(raw).hexdigest(),rec["scope_approval"]["geometry_sha256"])
        self.assertEqual(len(scope_approvals(self.rows,self.geometry)),len(self.cooperatives))
        self.assertIn("not cooperative ownership or boundary",self.geometry["scope"])

    def test_approval_does_not_survive_a_changed_geometry(self):
        changed=copy.deepcopy(self.geometry)
        changed["cooperatives"][self.cooperatives[0]["id"]]["sha256"]="0"*64
        self.assertEqual([x[0] for x in scope_approvals(self.rows,changed)],[r["id"] for r in self.cooperatives[1:]])

    def test_both_masters_must_state_the_approval(self):
        rows=copy.deepcopy(self.rows)
        next(r for r in rows if r["id"]==self.cooperatives[0]["id"])["territory_status"]="boundary_pending"
        self.assertEqual([x[0] for x in scope_approvals(rows,self.geometry)],[r["id"] for r in self.cooperatives[1:]])

    def test_geometry_link_depends_on_the_extraction_inputs_only(self):
        self.assertEqual(unlinked_territories(self.rows,self.geometry),[])
        first=self.cooperatives[0]["id"]
        rows=copy.deepcopy(self.rows);next(r for r in rows if r["id"]==first)["name"]="Nombre corregido"
        self.assertEqual(unlinked_territories(rows,self.geometry),[])
        next(r for r in rows if r["id"]==first)["reported_area_ha"]+=1
        self.assertEqual(unlinked_territories(rows,self.geometry),[first])
        self.assertEqual(unlinked_territories([r for r in self.rows if r["id"]!=first],self.geometry),[first])

    def test_changed_area_leaves_only_that_territory_pending(self):
        first=self.cooperatives[0]["id"]
        rows=copy.deepcopy(self.rows);next(r for r in rows if r["id"]==first)["reported_area_ha"]+=1
        with tempfile.TemporaryDirectory() as tmp:
            engine=Path(tmp)/"engine";engine.mkdir();(Path(tmp)/"docs/territories").mkdir(parents=True)
            (Path(tmp)/"docs/territories/additional-sites.json").write_bytes((ROOT/"docs/territories/additional-sites.json").read_bytes())
            path=engine/"master.json";path.write_text(json.dumps(rows),encoding="utf-8")
            c=sqlite3.connect(":memory:")
            try:
                populate(c,path,GEOMETRY)
                pending=c.execute("SELECT cooperative_id,candidate_area_ha FROM ftw_coordinate_registry WHERE status='geometry_reference_pending'").fetchall()
            finally:c.close()
        self.assertEqual(pending,[(first,None)])

    def test_no_operation_reads_a_backup(self):
        for path in (ROOT/"engine").glob("*.py"):
            self.assertNotIn("backups/",path.read_text(encoding="utf-8"),path.name)
        self.assertFalse((ROOT/"backups").exists())

    def test_shared_parcels_are_counted_once(self):
        ids=[]
        for rec in self.geometry["cooperatives"].values():
            ids+=[f["id"] for f in json.loads(gzip.decompress(base64.b64decode(rec["geometry_gzip"])))["features"]]
        totals=self.geometry["scope_approval"]
        self.assertEqual((totals["parcel_records"],totals["unique_parcels"]),(len(ids),len(set(ids))))
        self.assertLess(totals["area_without_shared_parcels_ha"],totals["area_sum_ha"])

    def test_sql_registry(self):
        c=sqlite3.connect(":memory:")
        try:
            for _ in range(2):populate(c,MASTER,GEOMETRY)
            n=len(self.cooperatives)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM territorial_scope_approval WHERE legal_boundary_verified=0").fetchone()[0],n)
            self.assertEqual(c.execute("SELECT COUNT(*) FROM ftw_coordinate_registry WHERE status=?",(STATUS,)).fetchone()[0],n)
            self.assertEqual(c.execute("SELECT area_without_shared_parcels_ha FROM territorial_scope_totals").fetchone()[0],self.geometry["scope_approval"]["area_without_shared_parcels_ha"])
        finally:
            c.close()

if __name__=="__main__":unittest.main()
