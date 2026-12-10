import json
import sqlite3
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class CooperativeMonthlyTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript((ROOT / "engine/sql/063_cooperative_monthly.sql").read_text(encoding="utf-8"))
    def tearDown(self):
        self.db.close()
    def test_roster_and_calendar(self):
        registry = json.loads((ROOT / "data/cooperatives-2026.json").read_text(encoding="utf-8"))
        ids = {c["id"] for c in registry["cooperatives"]}
        self.assertEqual(len(ids), 25)
        self.assertEqual(ids, {r[0] for r in self.db.execute("SELECT id FROM cooperative_registry")})
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM cooperative_monthly").fetchone()[0], 300)
        self.assertEqual(set(self.db.execute("SELECT COUNT(*) FROM cooperative_monthly GROUP BY cooperative_id")), {(12,)})
        self.assertEqual(self.db.execute("SELECT COUNT(co2_stock_t) FROM cooperative_monthly").fetchone()[0], 0)
    def test_reject_numeric_without_scope_and_provenance(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE cooperative_monthly SET co2_stock_t=20,status='estimated' WHERE cooperative_id='SV-05' AND month='2026-01'")
    def test_rerun_preserves_results(self):
        self.db.execute("UPDATE cooperative_monthly SET status='no_data' WHERE cooperative_id='SV-05' AND month='2026-01'")
        self.db.executescript((ROOT / "engine/sql/063_cooperative_monthly.sql").read_text(encoding="utf-8"))
        self.assertEqual(self.db.execute("SELECT status FROM cooperative_monthly WHERE cooperative_id='SV-05' AND month='2026-01'").fetchone()[0],"no_data")

if __name__ == "__main__":
    unittest.main()
