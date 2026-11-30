import unittest, math,json
from pathlib import Path
from uncertainty import *
class Tests(unittest.TestCase):
    def test_gold_example(self):
        self.assertAlmostEqual(adjust(100,.23,.20)["adjusted"],97)
        self.assertAlmostEqual(adjust(100,.23,.10)["adjusted"],87)
    def test_thresholds(self):
        for e,v in [(.0,100),(.1,100),(.25,85),(1,10),(1.01,0)]:
            self.assertAlmostEqual(adjust(100,e,.10,True)["adjusted"],v)
    def test_no_loss_suppression(self):
        self.assertEqual(adjust(-12,.5,.10,True)["adjusted"],-12)
        self.assertIsNone(adjust(100,None,.10)["adjusted"])
    def test_correlation(self):
        self.assertAlmostEqual(propagated_se([-1,1],[3,4]),7)
        self.assertAlmostEqual(propagated_se([-1,1],[3,4],[[9,0],[0,16]]),5)
        self.assertAlmostEqual(propagated_se([-1,1],[3,4],[[9,12],[12,16]]),1)
        with self.assertRaises(ValueError):propagated_se([1,1],[3,4],[[9,13],[13,16]])
    def test_no_false_precision_from_split(self):
        direct=aggregate([100],[20],[1],12)
        split=aggregate([40,60],[8,12],[1,1],12,[[64,96],[96,144]])
        self.assertAlmostEqual(direct["half_width"],split["half_width"])
    def test_temporal_telescoping(self):
        a=propagated_se([-1,0,1],[10,20,30])
        self.assertEqual(a,40)
    def test_policy(self):
        v=stock_change(100,130,2,3,12,0)
        self.assertAlmostEqual(v["standard_error"],math.sqrt(13))
        self.assertEqual(v["deltax"],v["verra_equation28"])
        g=inventory_parameter(100,12,12)
        self.assertLessEqual(g["deltax"]["adjusted"],g["gold_standard_3_11_5"]["adjusted"])
    def test_real_esa(self):
        p=Path("data/demo/carbon-summary.json")
        self.assertTrue(p.exists())
        d=esa_diagnostic(json.loads(p.read_text()))
        self.assertGreater(d["estimate_tco2"],0)
        self.assertIsNone(d["confidence_interval"])
        print(json.dumps(d,ensure_ascii=False))
if __name__=="__main__":unittest.main()
