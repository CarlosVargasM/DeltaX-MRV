"""Every territory of the master yields the parcels that the parcel engines read."""
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
from shapely.geometry import shape
from master_aoi import parcel_collection


class MasterParcels(unittest.TestCase):
    def test_every_territory_of_the_master(self):
        for row in json.loads((ROOT / "engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8")):
            with self.subTest(territory=row["id"]):
                data = parcel_collection(row["id"])
                self.assertEqual(data["metadata"]["territory"], row["id"])
                self.assertGreater(data["metadata"]["union_area_ha"], 0)
                ids = [str(f["id"]) for f in data["features"]]
                self.assertTrue(ids)
                self.assertEqual(len(ids), len(set(ids)))
                for f in data["features"]:
                    self.assertGreater(shape(f["geometry"]).area, 0)
                    self.assertLessEqual({"selection_order", "computed_area_ha", "distance_to_field_m"}, set(f["properties"]))

    def test_workflows_do_not_fix_a_parcel_selection(self):
        for path in (ROOT / ".github/workflows").glob("*.yml"):
            self.assertNotIn("selected-parcels-200ha", path.read_text(encoding="utf-8"), path.name)


if __name__ == "__main__":
    unittest.main()
