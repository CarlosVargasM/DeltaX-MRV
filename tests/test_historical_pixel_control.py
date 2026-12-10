import sys,sqlite3,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from historical_pixel_control import setup,summary
class History(unittest.TestCase):
    def test_same_pixel_season_signed_and_invalid(self):
        db=sqlite3.connect(":memory:");setup(db)
        for scene,day,support,value,status in [
          ("a","2024-05-01","x",.8,"observed"),("b","2025-05-03","x",.7,"observed"),
          ("c","2025-06-03","x",.9,"observed"),("d","2025-05-03","y",.9,"observed"),
          ("e","2026-05-03","x",None,"excluded_negative")]:
            db.execute("INSERT INTO history_scene VALUES (?,?,?,?,?)",(scene,day,"NDVI","arithmetic_audit_passed","hash"))
            db.execute("INSERT INTO history_pixel VALUES (?,?,?,?,?,?,?,?,?,?)",(scene,day,"NDVI",support,0,0,4,value,value,status))
        rows=db.execute("SELECT initial_scene,final_scene,delta FROM history_seasonal_pairs").fetchall()
        self.assertEqual(len(rows),1);self.assertEqual(rows[0][:2],("a","b"));self.assertAlmostEqual(rows[0][2],-.1)
        self.assertEqual(summary(db)["valid_observations"],4)
if __name__=="__main__":unittest.main()
