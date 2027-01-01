import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import numpy as np
from vegetation_types import candidate,default_references,reference_tiles,type_summary,RULES,MAP
from marn_vegetation import mapped_type
class VegetationType(unittest.TestCase):
    def test_tree_not_coffee(self):
        self.assertEqual(candidate(4,False,10,2,2025,2026)[0],"tree_cover_unspecified")
        self.assertEqual(candidate(4,False,40,5,2025,2026)[0],"crop_unspecified")
    def test_conflicts(self):
        self.assertEqual(candidate(4,False,10,5,2025,2026)[0],"vegetation_unresolved")
        self.assertEqual(candidate(5,False,30,11,2025,2026)[0],"vegetation_unresolved")
        self.assertEqual(candidate(4,False,30,11,2025,2026)[0],"grassland")
    def test_temporal(self):
        self.assertEqual(candidate(4,False,10,2,2025,2020)[0],"vegetation_unresolved")
        self.assertEqual(candidate(4,False,None,5,2025,2025)[0],"vegetation_unresolved")
    def test_mixed_and_missing(self):
        a=np.array([[4,5,9,6]])
        s=type_summary(a,np.ones(a.shape,bool),wc=np.array([[10,30,10,80]]),observation_year=2026,mixed=np.array([[True,False,False,False]]))
        self.assertEqual(sum(s["candidate_counts"].values()),4)
        self.assertEqual(s["candidate_counts"]["vegetation_unresolved"],2)
        self.assertIsNone(s["living_agb_t"])
        self.assertEqual(s["verified_type_pixels"],0)
    def test_rules(self):
        self.assertEqual(len(RULES),24)
        self.assertIn("coffee_shade",RULES)
        self.assertIn("coffee_sun",RULES)
    def test_reference_tiles_follow_the_location(self):
        self.assertEqual(reference_tiles(-88.2,13.77),("N12W090","16P"))
        self.assertEqual(reference_tiles(-79.55,8.95),("N06W081","17P"))
        self.assertEqual(reference_tiles(-75.0,-9.2),("S12W075","18L"))
        self.assertEqual(reference_tiles(-70.1,18.9),("N18W072","19Q"))
        self.assertTrue(default_references(-79.55,8.95)["IO"]["href"].endswith("/17P_20230101-20240101.tif"))
        with self.assertRaises(ValueError):reference_tiles(0,-70)
    def test_marn_exact_labels(self):
        self.assertEqual(mapped_type("Cafetal (media altura)"),"coffee_unspecified")
        self.assertEqual(mapped_type("Cultivos anuales"),"annual_crop")
        self.assertEqual(mapped_type("Caña de azucar"),"sugarcane")
        self.assertEqual(mapped_type("Bosque de galeria"),"natural_forest")
        self.assertEqual(mapped_type("Tejido edificado discontinuo"),"vegetation_unresolved")
        self.assertEqual(mapped_type("unknown"),"vegetation_unresolved")
if __name__=="__main__":unittest.main()
