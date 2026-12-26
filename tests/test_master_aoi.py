import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"engine"))
from master_aoi import area_of_interest,territory_polygons
ROWS=json.loads((ROOT/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))

class MasterAoi(unittest.TestCase):
    def test_every_territory_of_the_master_has_an_area(self):
        for row in ROWS:
            ident,polygons=territory_polygons(row["id"])
            self.assertEqual(ident,row["id"]);self.assertTrue(all(p.is_valid and not p.is_empty for p in polygons))
    def test_default_and_subset_come_from_the_master(self):
        ident,area=area_of_interest(parcels=5)
        self.assertEqual(ident,next(r["id"] for r in ROWS if r.get("entity_type")!="monitoring_site"))
        self.assertTrue(area.within(area_of_interest(ident)[1].buffer(1e-9)))
    def test_unknown_territory_is_rejected(self):
        with self.assertRaises(ValueError):area_of_interest("PILOT-10HA")
if __name__=="__main__":unittest.main()
