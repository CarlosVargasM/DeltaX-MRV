import io,json,sqlite3,sys,tempfile,unittest
from datetime import date
from pathlib import Path
import numpy as np
import rasterio,h5py
from rasterio.transform import from_origin
from shapely.geometry import box,mapping
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import geospatial_adapters as a
import geospatial_hdf5 as h
from http_range_reader import HTTPRangeReader
from geospatial_sql_preflight import ArchiveUnavailable,inventory
AOI=mapping(box(0,0,2,2))

class AdapterTests(unittest.TestCase):
    def test_window(self):
        self.assertEqual(a.window(today=date(2026,12,27)),("2020-01-01","2026-12-27"))
        for start,end in [("2019-01-01","2020-01-01"),("2020-01-01","2026-12-28")]:
            with self.assertRaises(ValueError):a.window(start,end,date(2026,12,27))
    def test_static_and_stac_pagination(self):
        calls=[]
        def req(url,params,method,body):
            calls.append((url,params,method,body))
            f={"collection":"cop-dem-glo-30","id":str(len(calls)),"geometry":AOI}
            return ({"features":[f],"links":[{"rel":"next","href":"?next=2"}] if len(calls)==1 else []},{})
        self.assertEqual(len(list(a.stac("glo30_direct",AOI,request=req))),2)
        self.assertNotIn("datetime",calls[0][1]);self.assertIsNone(calls[1][1])
    def test_cmr_pages_version(self):
        calls=[]
        def req(url,params,headers):
            calls.append((params,headers))
            return {"feed":{"entry":[{"id":str(len(calls))}]}},{"CMR-Hits":"2","CMR-Search-After":"token"}
        self.assertEqual(len(list(a.cmr("gedi_l2a_v3",AOI,"2020-01-01","2021-01-01",request=req))),2)
        self.assertEqual(calls[0][0]["version"],"003");self.assertEqual(calls[1][1]["CMR-Search-After"],"token")
    def test_cmr_incomplete_errors(self):
        def req(url,params,headers):return {"feed":{"entry":[{"id":"one"}]}},{"CMR-Hits":"2"}
        with self.assertRaises(RuntimeError):list(a.cmr("atl03_v7",AOI,"2020-01-01","2021-01-01",request=req))
    def test_asf_product_selectors_and_exact_geometry(self):
        from unittest.mock import Mock,patch
        from types import SimpleNamespace
        good=Mock();good.geojson.return_value={"geometry":AOI,"properties":{"fileID":"good"}}
        other=Mock();other.geojson.return_value={"geometry":mapping(box(10,10,11,11)),"properties":{"fileID":"other"}}
        client=SimpleNamespace(ASFSession=Mock(),geo_search=Mock(return_value=[good,other]))
        with patch.dict(sys.modules,{"asf_search":client}):
            for key,selector,value in [("opera_rtc_s1","dataset","OPERA-S1"),("asf_s1_grd","platform","SENTINEL-1")]:
                result=list(a.discover(key,AOI,"2026-11-01","2026-11-02"))
                self.assertEqual([c["candidate_id"] for c in result],["good"])
                self.assertEqual(client.geo_search.call_args.kwargs[selector],[value])
                self.assertEqual(client.geo_search.call_args.kwargs["processingLevel"],[a.REGISTRY[key]["level"]])
    def test_registry_not_equivalent(self):
        for k in ("gedi_l2a_v2","gedi_l2a_v3","asf_s1_grd","opera_rtc_s1","nisar_gcov"):self.assertIn(k,a.REGISTRY)
        self.assertNotEqual(a.REGISTRY["asf_s1_grd"]["radiometry"],a.REGISTRY["opera_rtc_s1"]["radiometry"])
        self.assertNotEqual(a.REGISTRY["gedi_l2a_v2"]["version"],a.REGISTRY["gedi_l2a_v3"]["version"])
    def test_dedup_candidate_distinct_versions(self):
        v={"candidate_id":"a","collection":"GEDI02_A","item":{}}
        self.assertNotEqual(a.official_identity({**v,"source_key":"gedi_l2a_v2","version":"002"}),a.official_identity({**v,"source_key":"gedi_l2a_v3","version":"003"}))
        self.assertEqual(len(list(a._dedup([{"id":"a"},{"id":"a"}],lambda x:x["id"]))),1)
    def test_native_raster_scale_flags_and_grid(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sample.tif"
            with rasterio.open(p,"w",driver="GTiff",width=2,height=2,count=1,dtype="uint16",crs="EPSG:4326",transform=from_origin(0,2,1,1),nodata=0) as ds:
                ds.write(np.array([[1000,0],[2000,3000]],dtype="uint16"),1)
            asset={"href":"https://example.test/original.tif","raster:bands":[{"scale":0.0001,"offset":-0.1,"nodata":0}]}
            rows=list(a.native_pixels("s2_earthsearch","red",asset,AOI,href=str(p)))
            self.assertEqual(len(rows),4);self.assertEqual(len({r["grid_id"] for r in rows}),1)
            self.assertEqual(sum(x["source_valid"] for x in rows),3)
            self.assertEqual(rows[1]["raw"],0);self.assertIsNone(rows[1]["physical"])
            self.assertAlmostEqual(rows[2]["physical"],.1)
            qa=list(a.native_pixels("s2_earthsearch","scl",{"href":asset["href"]},AOI,href=str(p)))
            self.assertTrue(all(x["physical"] is None for x in qa))
    def test_hdf_gedi_version_and_fields(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"GEDI02_A_fixture_V003.h5"
            with h5py.File(p,"w") as f:
                g=f.create_group("BEAM0000")
                g["lat_lowestmode"]=[1.,9.];g["lon_lowestmode"]=[1.,9.];g["shot_number"]=np.array([123,456],dtype="uint64")
                g["rh"]=[[1.,2.],[3.,4.]];g["rh"].attrs["units"]="m";g["quality_flag"]=[0,1]
            rows=list(h.lidar_records(p,"gedi_l2a_v3",p.name,AOI))
            self.assertEqual(len(rows),1);self.assertEqual(rows[0]["fields"]["rh"]["raw"],[1.,2.])
            self.assertEqual(rows[0]["fields"]["quality_flag"]["raw"],0)
            with self.assertRaises(ValueError):list(h.lidar_records(p,"gedi_l2a_v2",p.name,AOI))
    def test_hdf_atl03_atl08(self):
        with tempfile.TemporaryDirectory() as d:
            for k,prod,group,lat,lon,var in [("atl03_v7","ATL03","heights","lat_ph","lon_ph","h_ph"),("atl08_v7","ATL08","land_segments","latitude","longitude","canopy/h_canopy")]:
                p=Path(d)/(prod+"_fixture_007_01.h5")
                with h5py.File(p,"w") as f:
                    g=f.create_group("gt1l/"+group);g[lat]=[1.];g[lon]=[1.];g[var]=[5.]
                r=list(h.lidar_records(p,k,p.name,AOI))
                self.assertEqual(r[0]["fields"][var]["raw"],5.)
    def test_gcov_separate_complex(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"NISAR_TEST_GCOV_fixture.h5"
            with h5py.File(p,"w") as f:
                for freq in ("frequencyA","frequencyB"):
                    g=f.create_group("science/LSAR/GCOV/grids/"+freq)
                    g["xCoordinates"]=[.5,1.5];g["yCoordinates"]=[1.5,.5];g["projection"]=4326
                    g["HHHH"]=np.ones((2,2),dtype="float32")
                    g["HHHV"]=np.ones((2,2),dtype="complex64")*(1+2j)
                    g["mask"]=np.ones((2,2),dtype="uint8")
            rows=list(h.gcov_records(p,p.name,AOI))
            self.assertEqual(len(rows),8);self.assertEqual({r["frequency"] for r in rows},{"frequencyA","frequencyB"})
            self.assertEqual(rows[0]["fields"]["HHHV"]["raw"],{"real":1.,"imag":2.})
    def test_missing_central_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"missing.sqlite"
            with self.assertRaises(ArchiveUnavailable):inventory([p],[p])
            self.assertFalse(p.exists())
    def test_range_no_full_response(self):
        class Response(io.BytesIO):
            status=200
            headers={}
        with self.assertRaises(OSError):HTTPRangeReader("https://example.test/file",opener=lambda *a,**k:Response(b"not a byte range"))
    def test_range_seek(self):
        data=b"0123456789"
        class Response(io.BytesIO):status=206
        def open_mock(req,timeout):
            start,end=map(int,req.headers["Range"][6:].split("-"))
            r=Response(data[start:end+1]);r.headers={"Content-Range":f"bytes {start}-{end}/{len(data)}","ETag":'"fixture"'}
            return r
        with HTTPRangeReader("https://example.test/file",block_size=4,opener=open_mock) as f:
            f.seek(3);self.assertEqual(f.read(5),b"34567")
            f.seek(-2,2);self.assertEqual(f.read(2),b"89")
            with self.assertRaises(OSError):f.read()
if __name__=="__main__":unittest.main()
