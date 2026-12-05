import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from crop_tree_residual import account_residual
from parameters import load

class ResidualTests(unittest.TestCase):
    def setUp(self):
        self.groups={r['output_class']:r['parent_class'] for r in load()['crop_tree_output_classes']}
    def row(self,c,parent,o,m=0,**kw):
        return dict({'class':c,'parent_class':parent,'area_m2':o+m,'observed_m2':o,'missing_m2':m},**kw)
    def test_positive_residual_both_parents(self):
        rows=[self.row('cafe','cultivated',30,10),self.row(None,'cultivated',20),self.row(None,'noncultivated',25),self.row('bosques','noncultivated',15)]
        _,a,p=account_residual(rows,100,self.groups,'otras_superficies')
        self.assertAlmostEqual(a['otras_superficies']['percent'],45)
        self.assertAlmostEqual(a['no_data']['percent'],10)
        self.assertAlmostEqual(p['cultivated'],.005)
        self.assertAlmostEqual(p['noncultivated'],.004)
    def test_zero_residual(self):
        _,a,_=account_residual([self.row('bosques','noncultivated',100)],100,self.groups,'otras_superficies')
        self.assertEqual(a['otras_superficies']['ha'],0)
    def test_missing_not_residual(self):
        _,a,_=account_residual([self.row('no_data','no_data',0,100)],100,self.groups,'otras_superficies')
        self.assertEqual(a['no_data']['percent'],100)
        self.assertEqual(a['otras_superficies']['percent'],0)
    def test_error_not_residual(self):
        with self.assertRaises(ValueError):account_residual([self.row(None,'noncultivated',100,status='processing_error')],100,self.groups,'otras_superficies')
    def test_cross_parent_selection(self):
        with self.assertRaises(ValueError):account_residual([self.row('cafe','noncultivated',100)],100,self.groups,'otras_superficies')
