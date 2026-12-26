import sys, unittest, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import numpy as np
import h5py
from sentinel_ndvi import ndvi_stats,physical,geometry
from gedi_l4a import extract
AOI={"type":"Polygon","coordinates":[[[0,0],[1,0],[1,1],[0,1],[0,0]]]}
class TestProcessing(unittest.TestCase):
    def test_mask(self):
        r=ndvi_stats(np.array([.2,.2,.2,.2]),np.array([.6,.6,.6,.2]),np.array([4,9,4,5]),np.array([True,True,False,True]))
        self.assertEqual(r["valid_pixels"],2)
        self.assertAlmostEqual(r["ndvi_mean"],.25)
    def test_no_pixels(self):
        self.assertIsNone(ndvi_stats(np.array([.2]),np.array([.6]),np.array([9]),np.array([True]))["ndvi_mean"])
    def test_scale_offset(self):
        self.assertAlmostEqual(physical(np.array([2000]),{"raster:bands":[{"scale":.0001,"offset":-.1}]})[0],.1)
    def test_invalid_geometry(self):
        with self.assertRaises(ValueError):
            geometry({"type":"Polygon","coordinates":[[[0,0],[1,1],[0,1],[1,0],[0,0]]]})
    def test_gedi(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"fixture.h5"
            with h5py.File(path,"w") as h:
                b=h.create_group("BEAM0000")
                for k,v in {"lat_lowestmode":[.5,.5,2],"lon_lowestmode":[.5,.5,2],"agbd":[100,200,300],"agbd_se":[10,20,30],"l4_quality_flag":[1,0,1],"degrade_flag":[0,0,0],"shot_number":[1,2,3]}.items():
                    b.create_dataset(k,data=v)
            r=extract(path,AOI)
            self.assertEqual(r["count"],1);self.assertEqual(r["sample_mean_Mg_ha"],100)
    def test_gedi_version_2_keeps_the_forest_with_its_date(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"fixture.h5"
            with h5py.File(path,"w") as h:
                b=h.create_group("BEAM0000")
                for k,v in {"lat_lowestmode":[.5],"lon_lowestmode":[.5],"agbd":[180.],"agbd_se":[17.],"l4_quality_flag":[1],"degrade_flag":[0],"shot_number":[1],"delta_time":[86400.],"predict_stratum":[b"EBT_SAm"]}.items():
                    b.create_dataset(k,data=v)
            r=extract(path,AOI,version=2)["footprints"]
            self.assertEqual([(x["agbd_Mg_ha"],x["acquisition_datetime"][:10]) for x in r],[(180.0,"2018-01-02")])
if __name__=="__main__":unittest.main()
