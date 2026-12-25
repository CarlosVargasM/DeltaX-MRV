"""Regression: candidate, catalogue and radius ceilings must not return."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shapely.geometry import box,mapping
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import ftw_parcels,nearby_fields,parcel_lidar,recent_source_pilot,select_parcels

def field(i,x,y=13.0):
    return {"type":"Feature","id":str(i),"geometry":mapping(box(x,y,x+.001,y+.001)),"properties":{"source":"FTW","year":2025}}

class NoArbitraryLimits(unittest.TestCase):
    def test_ftw_returns_every_candidate(self):
        c=ftw_parcels.db()
        try:
            with tempfile.TemporaryDirectory() as d:
                file=str(Path(d)/"many.parquet")
                c.execute("""CREATE TABLE fields AS SELECT CAST(i AS VARCHAR) id, 1.0 "metrics:area", 80.0 score,
                  ST_AsWKB(ST_MakeEnvelope(i*0.00001,0,i*0.00001+0.000005,0.001)) geometry FROM range(10050) t(i)""")
                c.execute("COPY fields TO ? (FORMAT PARQUET)",[file])
                r=ftw_parcels.query([0,0,.9,.9],connection=c,partitions=[(31,file)])
                self.assertEqual(r["metadata"]["count"],10050);self.assertFalse(r["metadata"]["truncated"])
                r=ftw_parcels.query([0,0,.9,.9],limit=5,connection=c,partitions=[(31,file)])
                self.assertEqual(r["metadata"]["count"],5);self.assertTrue(r["metadata"]["truncated"])
                with self.assertRaises(ValueError):ftw_parcels.query([0,0,1,1],limit=0,connection=c,partitions=[(31,file)])
        finally:c.close()
    def test_nearby_accepts_more_than_50_km_without_clipping(self):
        seen={}
        def lookup(bounds,year,limit):
            seen.update(bounds=bounds,limit=limit)
            return {"features":[field("far",-87.4),field("outside",-86.0)],"metadata":{"truncated":False}}
        r=nearby_fields.nearby(13,-88,80,lookup=lookup)
        self.assertEqual([f["id"] for f in r["features"]],["far"])
        self.assertGreater(r["features"][0]["properties"]["distance_to_field_m"],50000)
        self.assertIsNone(seen["limit"]);self.assertLess(seen["bounds"][0],-88-80/110)
        for bad in (0,-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):nearby_fields.nearby(13,-88,bad,lookup=lookup)
    def test_selection_radius_and_query(self):
        limits=[]
        def lookup(bounds,year,limit):
            limits.append(limit);return {"features":[field("a",-87.4)],"metadata":{"truncated":False}}
        r=select_parcels.select(13,-88,target_ha=1.2,radii=(75,),lookup=lookup,relative_tolerance=.1)
        self.assertEqual(len(r["features"]),1);self.assertEqual(limits,[None])
        with self.assertRaises(ValueError):select_parcels.select(13,-88,radii=(0,),lookup=lookup)
    def test_parcel_lidar_reads_the_complete_catalogue(self):
        granules=[{"id":f"G{i}"} for i in range(150)]
        def discover(geometry,start,end,product,**kwargs):
            self.assertNotIn("limit",kwargs)
            return {"count":150,"query_url":"https://example.org","granules":granules,"truncated":False}
        with patch.object(parcel_lidar,"discover",discover):
            row=parcel_lidar.check({"id":"P","geometry":mapping(box(0,0,1,1)),"properties":{}},"2026-01-01","2026-02-01")
        self.assertTrue(row["products"])
        for product in row["products"].values():
            self.assertEqual(len(product["granule_ids"]),150);self.assertFalse(product["first_page_only"])
    def test_stac_follows_every_page_and_detects_loops(self):
        class Reply:
            def __init__(self,data):self.data=data
            def raise_for_status(self):pass
            def json(self):return self.data
        class Session:
            def __init__(self,loop=False):self.calls=[];self.loop=loop
            def request(self,method,url,json=None,timeout=None):
                self.calls.append((method,url,json));n=len(self.calls)
                links=[{"rel":"next","href":"/search","method":"POST","merge":True,"body":{"token":"same" if self.loop else n}}] if n<4 or self.loop else []
                return Reply({"features":[{"id":f"{n}-{i}"} for i in range(100)],"links":links})
        s=Session();items=recent_source_pilot.stac_items("https://example.org/search",{"limit":100},s)
        self.assertEqual(len(items),400);self.assertEqual(s.calls[-1][2],{"limit":100,"token":3})
        with self.assertRaises(ValueError):recent_source_pilot.stac_items("https://example.org/search",{"limit":100},Session(True))
if __name__=="__main__":unittest.main()
