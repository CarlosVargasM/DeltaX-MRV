import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import numpy as np
from affine import Affine
from shapely.geometry import box,mapping,LineString
from territorial_surfaces import summarize,reference_polygon_areas

class TestTerritorialSurfaces(unittest.TestCase):
    def test_crop_water_unknown(self):
        tr=Affine(10,0,500000,0,-10,1500020)
        g=mapping(box(500000,1500000,500020,1500020))
        r=summarize(g,"EPSG:32616",tr,np.array([[4,6],[8,4]]),np.ones((2,2),bool),
                    np.zeros((2,2),bool),wc=np.array([[40,80],[40,10]]),observation_year=2026)
        self.assertEqual(r["total"]["m2"],400)
        self.assertEqual(r["cultivation_groups"]["crop_candidate"]["m2"],100)
        self.assertEqual(r["cultivation_groups"]["noncrop_nonvegetated_candidate"]["m2"],100)
        self.assertEqual(r["cultivation_groups"]["undetermined"]["m2"],200)
        self.assertIsNone(r["verified_crop_area_m2"])
        self.assertAlmostEqual(sum(x["percent"] for x in r["cultivation_groups"].values()),100)

    def test_boundary_not_classified(self):
        tr=Affine(10,0,500000,0,-10,1500010)
        g=mapping(box(500005,1500000,500015,1500010))
        r=summarize(g,"EPSG:32616",tr,np.array([[4,4]]),np.array([[True,False]]),
                    np.zeros((1,2),bool),wc=np.array([[40,40]]),observation_year=2026)
        self.assertEqual(r["total"]["m2"],100)
        self.assertEqual(r["unclassified_boundary_m2"],50)
        self.assertEqual(r["cultivation_groups"]["crop_candidate"]["m2"],50)

    def test_future_reference_not_used(self):
        tr=Affine(10,0,500000,0,-10,1500010)
        g=mapping(box(500000,1500000,500010,1500010))
        r=summarize(g,"EPSG:32616",tr,np.array([[4]]),np.array([[True]]),
                    np.array([[False]]),wc=np.array([[40]]),observation_year=2020)
        self.assertEqual(r["cultivation_groups"]["undetermined"]["m2"],100)

    def test_reference_overlap_and_road_line(self):
        g=mapping(box(0,0,10,10))
        fs=[{"geometry":mapping(box(0,0,6,10)),"properties":{"surface_class":"roof_building"}},
            {"geometry":mapping(box(4,0,8,10)),"properties":{"surface_class":"parking"}},
            {"geometry":mapping(LineString([(0,0),(10,10)])),"properties":{"surface_class":"road_paved"}}]
        r=reference_polygon_areas(g,"EPSG:32616",fs,"2025-01-01","2026-01-01","synthetic test only")
        self.assertEqual(r["classes_m2"],{"roof_building":40,"parking":20})
        self.assertEqual(r["overlap_unresolved_m2"],20)
        self.assertEqual(r["outside_reference_m2"],20)
        self.assertEqual(r["rejected_features"],1)
        with self.assertRaises(ValueError):
            reference_polygon_areas(g,"EPSG:32616",fs,"2027-01-01","2026-01-01","synthetic")

if __name__=="__main__":unittest.main()
