import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'engine'))
from territorial_context import context_model

class ContextTests(unittest.TestCase):
    def setUp(self):
        self.reg=[dict(feature='elevation',source='DEM'),dict(feature='water_occurrence',source='JRC')]
        self.train=[dict(id=1,properties={'original_label':'a'}),dict(id=2,properties={'original_label':'b'})]
        self.protos={'a':{},'b':{}}
        self.data={'sources':{f['feature']:{'source':f['source'],'version':'test','sha256':'a'*64,'authorized_use':'synthetic','support':'polygon'} for f in self.reg},'references':{'1':{'elevation':10,'water_occurrence':0},'2':{'elevation':30,'water_occurrence':None}},'pilot':{'elevation':28,'water_occurrence':0}}
    def test_common_features_and_no_imputation(self):
        d,r,p,info=context_model(self.reg,self.data,self.train,self.protos)
        self.assertEqual(info()['trained_features'],['elevation'])
        self.assertLess(d('b',p),d('a',p))
        self.assertEqual(d('a',{}),0)
        self.assertEqual(d('b',{}),0)
    def test_bad_provenance(self):
        self.data['sources']['elevation']['sha256']=''
        with self.assertRaises(ValueError):context_model(self.reg,self.data,self.train,self.protos)
    def test_no_training_variance(self):
        self.data['references']['2']['elevation']=10
        d,r,p,info=context_model(self.reg,self.data,self.train,self.protos)
        self.assertEqual(info()['trained_features'],[])
    def test_invalid_water_range(self):
        self.data['pilot']['water_occurrence']=101
        with self.assertRaises(ValueError):context_model(self.reg,self.data,self.train,self.protos)
