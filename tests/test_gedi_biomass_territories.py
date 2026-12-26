import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
from shapely.geometry import box
from gedi_biomass_territories import run

def shot(n,value,date="2024-05-01"):
    return {"acquisition_datetime":date+"T00:00:00","lon":-88.1,"lat":13.5,"agbd_Mg_ha":value,"prediction_se_Mg_ha":2.0,"beam":"BEAM0000","shot_number":str(n)}

class GediBiomassTerritories(unittest.TestCase):
    def setUp(self):
        self.territories={"A":(box(0,0,1,1),"a1"),"B":(box(5,5,6,6),"b1")};self.downloads=[]
        self.granules={"A":[{"id":"g1"},{"id":"g2"}],"B":[{"id":"g1"}]}
    def find(self,aoi):return self.granules["A" if aoi.bounds[0]==0 else "B"]
    def download(self,granules,folder,hosts):
        for g in granules:
            self.downloads.append(g["id"]);yield (g,[g["id"]],None) if g["id"]!="bad" else (g,[],OSError("x"))
    def extract(self,file,aoi,version):
        inside=aoi["coordinates"][0][0][0]<2
        return {"footprints":[shot(1,10.0),shot(2,30.0,"2024-08-01")] if file=="g1" and inside else []}

    def test_every_file_is_read_once_for_all_the_territories(self):
        done,failed,total=run(self.territories,{},self.find,self.download,self.extract)
        self.assertEqual((sorted(self.downloads),failed,total),(["g1","g2"],{},2))
        self.assertEqual({k:done["A"][k] for k in ("footprints_count","passes","biomass_t_ha","sd_t_ha")},{"footprints_count":2,"passes":2,"biomass_t_ha":20.0,"sd_t_ha":14.1})
        self.assertEqual(done["B"]["status"],"no_footprints")

    def test_only_new_files_are_downloaded_and_failures_are_tried_again(self):
        first,_,_=run(self.territories,{},self.find,self.download,self.extract);self.downloads.clear();self.granules["A"].append({"id":"bad"})
        second,failed,_=run(self.territories,first,self.find,self.download,self.extract)
        self.assertEqual((self.downloads,failed,second["A"]["footprints_count"]),(["bad"],{"bad":"OSError"},2));self.assertNotIn("bad",second["A"]["granules_read"])

    def test_a_new_geometry_starts_again(self):
        first,_,_=run(self.territories,{},self.find,self.download,self.extract);self.downloads.clear();self.territories["B"]=(box(5,5,7,7),"b2")
        run(self.territories,first,self.find,self.download,self.extract);self.assertEqual(self.downloads,["g1"])

if __name__=="__main__":unittest.main()
