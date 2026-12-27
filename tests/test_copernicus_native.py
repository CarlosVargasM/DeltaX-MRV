import io,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import copernicus_native as n
import spectral_catalog as c
NAME="S2A_MSIL2A_20261201T155631_N0511_R097_T16PCA_20261201T230000.SAFE"
PREFIX="Sentinel-2/MSI/L2A/2026/12/01/"+NAME+"/"
def xml(offset=True,base="05.11",name=NAME):
    tags="".join(f'<BOA_ADD_OFFSET band_id="{idx}">-1000</BOA_ADD_OFFSET>' for idx in (1,2,3,4,5,7,11,12)) if offset else ""
    return f"<root><PRODUCT_URI>{name}</PRODUCT_URI><PROCESSING_BASELINE>{base}</PROCESSING_BASELINE><BOA_QUANTIFICATION_VALUE>10000</BOA_QUANTIFICATION_VALUE>{tags}<Special_Values><SPECIAL_VALUE_TEXT>NODATA</SPECIAL_VALUE_TEXT><SPECIAL_VALUE_INDEX>0</SPECIAL_VALUE_INDEX></Special_Values></root>".encode()
class FakeS3:
    def __init__(self,data=b"0123456789"):self.data=data;self.calls=[]
    def get_object(self,**kw):
        self.calls.append(kw)
        first,last=map(int,kw["Range"].removeprefix("bytes=").split("-"))
        chunk=self.data[first:last+1]
        return {"Body":io.BytesIO(chunk),"ContentRange":f"bytes {first}-{last}/{len(self.data)}","ContentLength":len(chunk),"ETag":'"etag"'}
class TestNative(unittest.TestCase):
    def test_safe_radiometry(self):
        meta=n.parse_metadata(xml(),NAME,["B04","B08","B11"])
        self.assertAlmostEqual(meta["bands"]["B04"]["scale"],.0001)
        self.assertAlmostEqual(meta["bands"]["B11"]["offset"],-.1)
        with self.assertRaisesRegex(n.ProviderError,"missing_required_boa_offset"):n.parse_metadata(xml(False),NAME,["B04"])
        with self.assertRaisesRegex(n.ProviderError,"safe_product_name_mismatch"):n.parse_metadata(xml(name="different"),NAME,["B04"])
        with self.assertRaises(n.ProviderError):n.parse_metadata(xml(base="05.10"),NAME,["B04"])
    def test_assets_granule_and_path(self):
        self.assertEqual(n.safe_prefix({"Name":NAME,"S3Path":"/eodata/"+PREFIX.rstrip("/")}),PREFIX)
        objects={PREFIX+"MTD_MSIL2A.xml":{},PREFIX+"GRANULE/TILE/IMG_DATA/R10m/P_B04_10m.jp2":{},PREFIX+"GRANULE/TILE/IMG_DATA/R20m/P_SCL_20m.jp2":{}}
        m,b=n.locate_assets(PREFIX,objects,["B04"]);self.assertIn("B04",b);self.assertIn("SCL",b)
        with self.assertRaises(n.ProviderError):n.locate_assets(PREFIX,objects,["B08"])
    def test_range_cache_and_budget(self):
        s3=FakeS3();budget=n.Budget(2,8)
        with n.RangeReader(s3,"k",{"size":10,"etag":'"etag"'},budget,block_size=4) as f:
            self.assertEqual(f.read(2),b"01")
            f.seek(1);self.assertEqual(f.read(3),b"123");self.assertEqual(len(s3.calls),1)
            self.assertEqual(f.read(4),b"4567")
            with self.assertRaisesRegex(n.ProviderError,"s3_budget_exhausted"):f.read(2)
        self.assertEqual(budget.received_bytes,8);self.assertEqual(budget.requests,2)
        self.assertTrue(all(k["IfMatch"]=='"etag"' for k in s3.calls))
    def test_vector_vs_scalar_all_indices(self):
        reflectance={"B08":.6,"B04":.2,"B03":.3,"B02":.1,"B05":.4,"B06":.5,"B11":.25,"B12":.2}
        bands={k:np.array([[v,v,v,v]]) for k,v in reflectance.items()}
        scl=np.array([[4,6,11,9]]);inside=np.array([[True,True,True,True]])
        for name in c.INDICES:
            output=n.vector_index(name,bands,scl,inside)
            for j,s in enumerate(scl[0]):
                expected=c.evaluate(name,reflectance,int(s))
                if expected is None:self.assertTrue(np.isnan(output[0,j]),name)
                else:self.assertAlmostEqual(float(output[0,j]),expected,places=5,msg=name)
    def test_pixel_identity_requires_exact_grid_and_product(self):
        inside=np.array([[True,True]]);grid=[1,0,0,0,-1,2]
        a=n.pixel_digest(np.array([[.5,np.nan]]),inside,grid,"EPSG:32616");b=n.pixel_digest(np.array([[.5,0.]]),inside,grid,"EPSG:32616")
        self.assertNotEqual(a,b)
        x={"product_name":NAME,"geometry_sha":"g","master_sha":"m","numerical_candidates":{"NDVI":{"grid":grid,"pixel_sha256":a,"parcel":{"valid_pixels":1}}}}
        self.assertEqual(n.compare_native_reports(x,x)["NDVI"]["status"],"exact_pixel_match")
        with self.assertRaises(n.ProviderError):n.compare_native_reports(x,{**x,"product_name":"other"})
    def test_independent_scalar_e84_expanded(self):
        from copernicus_element84_compare import scalar_pixels
        reflectance={"B08":.6,"B04":.2,"B03":.3,"B02":.1,"B05":.4,"B06":.5,"B11":.25,"B12":.2}
        bands={k:np.array([[v,v,v,v]]) for k,v in reflectance.items()}
        scl=np.array([[4,6,11,9]]);inside=np.array([[True,True,True,True]])
        for name in c.INDICES:
            expected=n.vector_index(name,bands,scl,inside)
            actual=scalar_pixels(name,bands,scl,inside)
            np.testing.assert_array_equal(actual,expected,err_msg=name)
    def test_empty_hash_match_is_not_measurement(self):
        template={"product_name":NAME,"geometry_sha":"g","master_sha":"m",
          "numerical_candidates":{"NDVI":{"grid":[1],"pixel_sha256":"same","parcel":{"valid_pixels":0}}}}
        self.assertEqual(n.compare_native_reports(template,template)["NDVI"]["status"],"no_valid_pixels")
    def test_rasterio_opener_synthetic(self):
        # Installed-dependency CI verifies the range opener against a real raster decoder, no remote calls.
        try:
            import rasterio
            from rasterio.io import MemoryFile
            from rasterio.transform import from_origin
        except ImportError:self.skipTest("rasterio not installed")
        with MemoryFile() as mem:
            with mem.open(driver="GTiff",height=10,width=10,count=1,dtype="uint16",crs="EPSG:32616",transform=from_origin(100,200,10,10)) as ds:
                ds.write(np.arange(100,dtype="uint16").reshape(10,10),1)
            mem.seek(0);data=mem.read()
        fake=FakeS3(data);budget=n.Budget(30,2*len(data))
        def opener(path,mode="rb"):
            if str(path).lstrip("/")!="sample.tif":raise FileNotFoundError(path)
            return n.RangeReader(fake,"sample.tif",{"size":len(data),"etag":'"etag"'},budget)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_PAM_ENABLED="NO"):
            with rasterio.open("sample.tif",opener=opener) as ds:self.assertEqual(int(ds.read(1)[9,9]),99)
if __name__=="__main__":unittest.main()
