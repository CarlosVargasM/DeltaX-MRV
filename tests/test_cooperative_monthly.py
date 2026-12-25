import json
import sqlite3
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0,str(ROOT / "engine"))
from cooperative_master import cooperative_rows, load_cooperatives, read_master_bytes, seed_cooperatives

class CooperativeMonthlyTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript((ROOT / "engine/sql/063_cooperative_monthly.sql").read_text(encoding="utf-8"))
        seed_cooperatives(self.db)
    def tearDown(self):
        self.db.close()
    def test_roster_and_calendar(self):
        registry = load_cooperatives()
        ids = {c["id"] for c in registry}
        self.assertEqual({r["id"]:r["name"] for r in registry},dict(self.db.execute("SELECT id,name FROM cooperative_registry")))
        self.assertAlmostEqual(sum(r["reported_area_ha"] for r in registry),self.db.execute("SELECT SUM(reported_area_ha) FROM cooperative_registry").fetchone()[0])
        self.assertEqual(len(ids), len(registry))
        self.assertEqual(ids, {r[0] for r in self.db.execute("SELECT id FROM cooperative_registry")})
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM cooperative_monthly").fetchone()[0], 12 * len(ids))
        self.assertEqual(set(self.db.execute("SELECT COUNT(*) FROM cooperative_monthly GROUP BY cooperative_id")), {(12,)})
        self.assertEqual(self.db.execute("SELECT COUNT(co2_stock_t) FROM cooperative_monthly").fetchone()[0], 0)
    def test_any_number_of_cooperatives(self):
        master = json.loads(read_master_bytes())
        sites = [r for r in master if r.get("entity_type") == "monitoring_site"]
        cooperatives = cooperative_rows(json.dumps(master))
        self.assertEqual(len(cooperatives), len(master) - len(sites))
        added = dict(cooperatives[0], id="TEST-NEW")
        self.assertEqual(len(cooperative_rows(json.dumps(master + [added]))), len(cooperatives) + 1)
        for invalid in ([], {}, master + [master[0]]):
            with self.assertRaises(ValueError):
                cooperative_rows(json.dumps(invalid))
    def test_reject_numeric_without_scope_and_provenance(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE cooperative_monthly SET co2_stock_t=20,status='estimated' WHERE cooperative_id='SV-05' AND month='2026-01'")
    def test_rerun_preserves_results(self):
        self.db.execute("UPDATE cooperative_monthly SET status='no_data' WHERE cooperative_id='SV-05' AND month='2026-01'")
        self.db.executescript((ROOT / "engine/sql/063_cooperative_monthly.sql").read_text(encoding="utf-8"))
        seed_cooperatives(self.db)
        self.assertEqual(self.db.execute("SELECT status FROM cooperative_monthly WHERE cooperative_id='SV-05' AND month='2026-01'").fetchone()[0],"no_data")

if __name__ == "__main__":
    unittest.main()
