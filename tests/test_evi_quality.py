import json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import evi_quality
from consolidate_monthly import compact
from monthly_h3 import monthly_evi,monthly_values,obs_rank
from parameters import load
from sentinel_indices import calculate

def scene(nir,red,blue,n=10):
    """Uniform 1 x n image of vegetation (SCL 4)."""
    return {"nir":np.full((1,n),nir),"red":np.full((1,n),red),"blue":np.full((1,n),blue)},np.full((1,n),4.),np.ones((1,n),bool)
# Near infrared, red and blue of clear coffee, haze over it and dense forest with an index above 1.
CLEAR=(.34,.05,.04);HAZE=(.50,.27,.36);DENSE=(.62,.02,.035)

class EviQualityTests(unittest.TestCase):
    def test_criteria_come_from_sql(self):
        rows={r["code"]:r for r in load()["evi_quality_parameters"]}
        self.assertEqual(len(rows),5);self.assertTrue(all(r["basis"] and r["source_url"].startswith("https://") for r in rows.values()))
        self.assertEqual({r["flag"] for r in rows.values() if r["effect"]=="review"},{"outside_reference"})
        self.assertEqual(evi_quality.INVALID,3)

    def test_original_values_are_never_changed(self):
        for bands in (CLEAR,HAZE,DENSE):
            b,scl,inside=scene(*bands);r,pixels=calculate("EVI",b,scl,inside,return_pixels=True);n,red,blue=bands
            expected=2.5*(n-red)/(n+6*red-7.5*blue+1)
            self.assertTrue(np.allclose(pixels,expected,rtol=1e-6));self.assertAlmostEqual(r["mean"],expected,5);self.assertEqual(r["valid_pixels"],10)

    def test_haze_is_invalid_and_dense_vegetation_is_kept(self):
        result=lambda bands:calculate("EVI",*scene(*bands))
        clear,haze,dense=map(result,(CLEAR,HAZE,DENSE))
        self.assertEqual((clear["evi_quality"]["valid_pixels"],sum(clear["evi_quality"]["flagged_pixels"].values())),(10,0))
        self.assertEqual((haze["evi_quality"]["valid_pixels"],haze["evi_quality"]["mean"],haze["evi_quality"]["quality"]),(0,None,"insufficient"))
        self.assertGreater(dense["mean"],1)
        self.assertEqual((dense["evi_quality"]["valid_pixels"],dense["evi_quality"]["flagged_pixels"]["outside_reference"]),(10,10))
        self.assertAlmostEqual(dense["evi_quality"]["mean"],dense["mean"],6)

    def test_other_indices_are_untouched(self):
        for name in ("NDVI","SAVI"):self.assertNotIn("evi_quality",calculate(name,*scene(*HAZE)))
        self.assertEqual(evi_quality.controlled("NDVI",{"mean":1,"evi_quality":{"mean":2}})["mean"],1)
        self.assertEqual(evi_quality.controlled("EVI",{"mean":1})["mean"],1)  # files written before this control

    def test_coverage_rule_counts_only_valid_pixels(self):
        b,scl,inside=scene(*CLEAR)
        for k,v in zip(("nir","red","blue"),HAZE):b[k][0,:4]=v
        r=calculate("EVI",b,scl,inside)
        self.assertEqual((r["quality"],r["evi_quality"]["quality"],r["evi_quality"]["valid_pixels"]),("passes_coverage_screen","insufficient",6))

    def observation(self,day,bands):
        b,scl,inside=scene(*bands);r,p=calculate("EVI",b,scl,inside,return_pixels=True)
        from hexagon_indices import summarize
        unit={**summarize(10,10,float(p.astype("float64").sum())),"evi_quality":evi_quality.summary(p[inside],evi_quality.flags(b,p)[inside],10)}
        return {"indicator":"EVI","scene":day,"datetime":day+"T16:00:00Z","parcel":unit,"hexagons":{"c":unit}}

    def test_month_keeps_both_results(self):
        days=[self.observation("2024-05-05",CLEAR),self.observation("2024-05-20",HAZE)]
        for unit in (None,"c"):
            m=monthly_evi(days,days,unit);self.assertEqual(m["original"],monthly_values(days,unit))
            self.assertEqual((m["accepted_days"],m["original"]["accepted_days"]),(1,2));self.assertGreater(m["original"]["mean"],m["mean"]+.3)
        self.assertGreater(obs_rank(days[0],True),obs_rank(days[1],True))

    def test_published_history_names_the_original(self):
        days=[self.observation("2024-05-05",CLEAR),self.observation("2024-05-20",HAZE)];evi=monthly_evi(days,days)
        report={"parcels":[{"parcel_id":"p","indices":{"EVI":evi}}],"hexagons":[{"parcel_id":"p","h3_id":"c","area_ha":1,"indices":{"EVI":evi}}]}
        total={"accepted_parcels":1,"reported_parcels":1,"accepted_area_ha":1.,"area_coverage_fraction":1.,"area_weighted_mean":evi["mean"],"unique_scenes":2}
        archive={"expected_months":1,"complete_months":1,"expected_parcels":1,"area_ha":1.,"note":"","monthly":[{"month":"2024-05","status":"complete","totals":{"EVI":{**total,"original":{"accepted_parcels":1,"accepted_area_ha":1.,"area_coverage_fraction":1.,"area_weighted_mean":evi["original"]["mean"]}}}}]}
        h=json.loads(json.dumps(compact(archive,"X",{"2024-05":[report]},"s")))
        t=h["monthly"][0]["totals"]["EVI"];self.assertGreater(t["original"]["area_weighted_mean"],t["area_weighted_mean"]+.3)
        cell=h["cells"]["c"][0];self.assertEqual((cell["indices"]["EVI"][1],cell["evi_original"][1],h["parcels_evi_original"]["p"][1]),(1,2,2))

if __name__=="__main__":unittest.main()
