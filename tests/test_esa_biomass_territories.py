import json,math,sys,unittest
from pathlib import Path
import numpy as np
from affine import Affine
from rasterio.windows import Window
from shapely.geometry import box
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"engine"))
from esa_biomass_territories import CARBON_FRACTION,YEARS,change,groups,pixel_hectares,year_total
from hexagon_indices import area
from master_aoi import geometry_sha256

def part(hectares):return {"source":lambda year,kind:kind,"window":None,"hectares":np.array(hectares,float)}

class EsaBiomassTests(unittest.TestCase):
    def test_pixels_add_up_to_the_geometry(self):
        g=box(-88.0013,13.5007,-87.9981,13.5031);t=Affine(.001,0,-88.002,0,-.001,13.504)
        self.assertAlmostEqual(pixel_hectares(g,t,Window(0,0,5,5)).sum(),area(g),places=6)

    def test_shared_land_is_counted_once(self):
        a,b=box(0,0,.01,.01),box(.005,0,.015,.01)
        self.assertAlmostEqual(sum(area(g) for g in groups([a,b])),area(box(0,0,.015,.01)),places=4)  # Geodesic edges change slightly with extra vertices

    def test_stock_uncertainty_and_missing_pixels(self):
        maps={"AGB":np.array([[10.,20.,np.nan]]),"AGB_SD":np.array([[5.,8.,np.nan]])}
        row=year_total([part([[2,2,1]])],2024,lambda source,window:maps[source])
        self.assertEqual((row["status"],row["coverage_pct"],row["biomass_t"],row["biomass_t_ha"],row["biomass_sd_t_ha"]),("calculated",80,60,15,6.5))
        self.assertAlmostEqual(row["co2_t"],60*CARBON_FRACTION*44/12,places=2)
        low=year_total([part([[1,1,2]])],2024,lambda source,window:maps[source])
        self.assertEqual((low["status"],low["biomass_t"]),("no_data",None))

    def test_change_smaller_than_the_uncertainty_is_not_reported_as_real(self):
        rows=lambda b,sd:[{"year":y,"status":"calculated","biomass_t_ha":v,"biomass_sd_t_ha":sd} for y,v in ((2015,10.),(2024,b))]
        self.assertFalse(change(rows(12,5))["distinguishable"]);self.assertTrue(change(rows(40,5))["distinguishable"])
        self.assertIsNone(change(rows(12,5)[:1]))

    def test_published_file_matches_the_master(self):
        data=json.loads((ROOT/"data/esa-biomass/territories.json").read_text(encoding="utf-8"))
        rows=json.loads((ROOT/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"));master=json.loads((ROOT/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data["territories"]),{r["id"] for r in rows})
        for r in rows:
            t=data["territories"][r["id"]]
            self.assertEqual((t["geometry_sha256"],[y["year"] for y in t["years"]]),(geometry_sha256(r["id"],master),list(YEARS)))
            for y in t["years"]:
                if y["status"]=="calculated":self.assertTrue(math.isclose(y["co2_t"],y["biomass_t"]*CARBON_FRACTION*44/12,rel_tol=1e-3,abs_tol=.01))

if __name__=="__main__":unittest.main()
