import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import numpy as np
from ndvi_change import ndvi,classify
class ChangeTests(unittest.TestCase):
    def test_area_and_missing(self):
        b=np.array([[.1,.4,.2],[.3,np.nan,.1]])
        a=np.array([[.4,.1,.2],[.31,.2,.8]])
        m=np.array([[1,1,1],[1,1,0]],dtype=bool)
        c,r=classify(b,a,m,.01,.05)
        self.assertEqual(c.tolist(),[[3,1,2],[2,0,255]])
        self.assertEqual(r["pixel_counts"],{"not_comparable":1,"decrease":1,"stable_within_tolerance":2,"increase":1})
        self.assertAlmostEqual(r["sampled_aoi_ha"],.05)
        self.assertAlmostEqual(r["comparable_ha"],.04)
    def test_same_mask(self):
        red=np.array([.1,.1,.1,-.1]);nir=np.array([.3,.3,.3,.2])
        v=ndvi(red,nir,np.array([4,8,6,5]),np.ones(4,dtype=bool))
        self.assertAlmostEqual(v[0],.5);self.assertTrue(np.isnan(v[1:]).all())
    def test_no_implicit_threshold(self):
        with self.assertRaises(ValueError):classify(np.ones(1),np.ones(1),np.ones(1,dtype=bool),1,-.1)
