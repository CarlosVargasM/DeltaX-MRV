import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from lidar_biomass import carbon_density,estimate

COLUMNS=["lon","lat","ground_m","canopy_mean_m","canopy_p95_m","measured_fraction"]

class LidarBiomass(unittest.TestCase):
    def test_equation_matches_the_published_coefficients(self):
        # Worked by hand from the published coefficients: 7.320*6.414*0.4414 and 10.803*24.69*0.4153.
        low,high=carbon_density([10,40]);self.assertAlmostEqual(low,20.7,delta=.2);self.assertAlmostEqual(high,110.8,delta=.5)
        self.assertEqual(carbon_density(0),0)

    def test_heights_are_averaged_per_hectare_and_small_blocks_are_left_out(self):
        from pyproj import Transformer
        back=Transformer.from_crs(32617,4326,always_xy=True)
        cell=lambda i,j,h:[*back.transform(600005+10*i,990005+10*j),0,h,h,1]
        full=[cell(i,j,20 if i<5 else 30) for i in range(10) for j in range(10)]
        r=estimate({"cells":full+[cell(i,15,90) for i in range(10)],"crs":"EPSG:32617","cell_m":10,"columns":COLUMNS})
        self.assertEqual((r["hectares_used"],r["mean_canopy_m"]),(1,25.0));self.assertAlmostEqual(r["biomass_t_ha"],float(carbon_density(25))/.47,places=1)

    def test_no_measured_hectare_is_an_error(self):
        with self.assertRaises(ValueError):estimate({"cells":[[-79.5,8.9,0,20,20,1]],"crs":"EPSG:32617","cell_m":10,"columns":COLUMNS})

if __name__=="__main__":unittest.main()
