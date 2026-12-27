import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from copernicus_credentials import credential_pair

class TestCredentials(unittest.TestCase):
    def test_established_pair_preferred(self):
        env={"COPERNICUS_CLIENT_ID":"legacy-a","COPERNICUS_CLIENT_SECRET":"legacy-b","CDSE_CLIENT_ID":"other-a","CDSE_CLIENT_SECRET":"other-b"}
        self.assertEqual(credential_pair("sentinel_hub",env),("COPERNICUS","legacy-a","legacy-b"))
        self.assertEqual(credential_pair("openeo",env)[0],"COPERNICUS")
    def test_never_mix_half_pairs(self):
        self.assertIsNone(credential_pair("sentinel_hub",{"COPERNICUS_CLIENT_ID":"a","CDSE_CLIENT_SECRET":"b"}))
    def test_dedicated_openeo_first(self):
        env={"COPERNICUS_CLIENT_ID":"a","COPERNICUS_CLIENT_SECRET":"b","CDSE_OPENEO_CLIENT_ID":"c","CDSE_OPENEO_CLIENT_SECRET":"d"}
        self.assertEqual(credential_pair("openeo",env),("CDSE_OPENEO","c","d"))
    def test_legacy_fallback(self):
        self.assertEqual(credential_pair("sentinel_hub",{"CDSE_CLIENT_ID":"c","CDSE_CLIENT_SECRET":"d"}),("CDSE","c","d"))
if __name__=="__main__":unittest.main()
