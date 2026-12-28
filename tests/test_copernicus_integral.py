import io,json,os,sqlite3,sys,tempfile,time,unittest
from argparse import Namespace
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import numpy as np
import rasterio
from affine import Affine
from rasterio.crs import CRS
from rasterio.io import MemoryFile
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_geom
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"engine"))
import copernicus_integral as ci
import s2_biophysical as bio
from copernicus_native import BAND_IDS
from parameters import spectral_configuration
from spectral_catalog import INDICES

UTM=CRS.from_epsg(32616);X0,Y0=300000,1500000
NAME="S2A_MSIL2A_20220110T161641_N0510_R140_T16PCV_20240430T193033.SAFE"
SAFE_PATH="/eodata/Sentinel-2/MSI/L2A/2022/01/10/"+NAME
def square(x,y,size):
    ring=[[x,y],[x+size,y],[x+size,y-size],[x,y-size],[x,y]]
    return transform_geom(UTM,"EPSG:4326",{"type":"Polygon","coordinates":[ring]})

def raster(values,transform,crs,driver="GTiff",**options):
    with MemoryFile() as m:
        with m.open(driver=driver,width=values.shape[1],height=values.shape[0],count=1,dtype=values.dtype,crs=crs,transform=transform,**options) as d:d.write(values,1)
        return m.read()

class FakeS3:
    def __init__(self,objects):self.objects=objects
    def list_objects_v2(self,Bucket,Prefix,**_):
        return {"Contents":[{"Key":k,"Size":len(v),"ETag":"e"} for k,v in self.objects.items() if k.startswith(Prefix)],"IsTruncated":False}
    def get_object(self,Bucket,Key,Range,IfMatch):
        a,b=map(int,Range[6:].split("-"));return {"Body":io.BytesIO(self.objects[Key][a:b+1])}

def safe(cloud=False):
    """A small product with the names, metadata and radiometry of a Copernicus one."""
    rng=np.random.default_rng(1);prefix=SAFE_PATH[len("/eodata/"):]+"/";granule=prefix+"GRANULE/L2A_T16PCV/";files={}
    offsets="".join(f'<BOA_ADD_OFFSET band_id="{i}">-1000</BOA_ADD_OFFSET>' for i in BAND_IDS.values())
    files[prefix+"MTD_MSIL2A.xml"]=f"<r><PRODUCT_URI>{NAME}</PRODUCT_URI><PROCESSING_BASELINE>05.10</PROCESSING_BASELINE><BOA_QUANTIFICATION_VALUE>10000</BOA_QUANTIFICATION_VALUE>{offsets}</r>".encode()
    def grid(v):return "<Values_List>"+"".join("<VALUES>"+" ".join([str(v)]*23)+"</VALUES>" for _ in range(23))+"</Values_List>"
    def angle(z,a):return "".join(f"<{k}><COL_STEP>5000</COL_STEP><ROW_STEP>5000</ROW_STEP>{grid(v)}</{k}>" for k,v in (("Zenith",z),("Azimuth",a)))
    files[granule+"MTD_TL.xml"]=(f"<r><SENSING_TIME>2022-01-10T16:20:00.000Z</SENSING_TIME><Sun_Angles_Grid>{angle(40,150)}</Sun_Angles_Grid>"
        f'<Viewing_Incidence_Angles_Grids bandId="3" detectorId="1">{angle(5,100)}</Viewing_Incidence_Angles_Grids></r>').encode()
    for band in ci.ASSETS:
        res=10 if band in ci.FINE else 20;n=1200//res;level={"B08":4000,"B8A":4200,"B07":3800,"B06":3200,"B11":2800,"B12":2000,"B05":2100}.get(band,1500)
        values=rng.integers(level-60,level+60,(n,n)).astype("uint16")
        if band=="SCL":values=np.full((n,n),9 if cloud else 4,"uint8");values[:3]=0
        files[granule+f"IMG_DATA/R{res}m/T_{band}_{res}m.jp2"]=raster(values,Affine(res,0,X0,0,-res,Y0),UTM,"JP2OpenJPEG",CODEC="JP2",QUALITY="100",REVERSIBLE="YES")
    return files

def clms(code="LAI",layers=("LAI","RMSE","QFLAG","NOBS","LAFTER","LBEFORE")):
    name=f"c_gls_{code}300-RT6_202201100000_GLOBE_OLCI_V2.0.1_cog";prefix=f"CLMS/{name}/";t=Affine(1/336,0,-90,0,-1/336,14);files={}
    for i,k in enumerate(layers):
        values=(np.arange(1000*1200)%240+i).reshape(1000,1200).astype("uint8");values[::7]=255
        files[prefix+f"c_gls_{code}300-{k}-RT6_202201100000_GLOBE_OLCI_V2.0.1.tiff"]=raster(values,t,CRS.from_epsg(4326),tiled=True,blockxsize=256,blockysize=256)
    return {"name":name,"provider":"CDSE","path":"/eodata/"+prefix,"variable":code,"start":"2022-01-10T00:00:00Z","end":"2022-01-20T00:00:00Z","published":"2022-03-20T00:00:00Z"},files

class RegistryTests(unittest.TestCase):
    def test_the_registry_has_every_variable_and_the_monthly_flow_keeps_its_own(self):
        r=ci.registry();families=[v["family"] for v in r.values()]
        self.assertEqual({k:families.count(k) for k in set(families)},{"spectral_index":34,"clms_product":5,"s2_biophysical_network":2})
        for code,spec in INDICES.items():
            for a,b in (("bands","bands"),("scl","scl"),("numerator","numerator"),("denominator","denominator"),("denominator_policy","denominator_policy"),("resolution_m","resolution_m")):
                self.assertEqual(r[code][a],spec[b],(code,a))
        specs,allowed=spectral_configuration()
        self.assertTrue({"NDVI","EVI","SAVI","NDRE","NDMI","NBR"}<=set(specs));self.assertEqual(allowed,(4,5))

    def test_the_networks_reproduce_the_official_cases(self):
        for platform,models in bio.coefficients()["models"].items():
            for code,m in models.items():
                cases=np.array(m["test_cases"]);value,_=bio.network(platform,code,cases[:,:11])
                np.testing.assert_allclose(value,cases[:,11],atol=.03 if code=="CCC" else 3e-5,err_msg=platform+code)
        with self.assertRaises(ValueError):bio.network("S2D","CCC",np.zeros((1,11)))

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory(ignore_cleanup_errors=True);self.addCleanup(self.dir.cleanup);self.root=Path(self.dir.name)
        rows=json.loads((ci.ROOT/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))
        self.a,self.b=rows[0]["id"],rows[1]["id"]
        self.parcels={self.a:{"p1":square(X0+100,Y0-100,215),"p2":square(X0+300,Y0-100,100)},self.b:{"p3":square(X0+610,Y0-610,95)}}

    def delta(self,name,products,files,run):
        out=self.root/name;out.mkdir();writer=ci.Writer(out/"delta.sqlite","0"*64,{"test":name});errors=[]
        done=run(products,writer,self.parcels,"0"*64,ci.S3(FakeS3(files)),time.time()+600,errors);writer.close(errors,{})
        partition="clms" if run is ci.measure_clms else "s2-2022-01"
        (out/"delta.json").write_text(json.dumps({"partition":partition,"geometry_hash":"0"*64,"products":done}))
        return out/"delta.sqlite",done,errors

    def rows(self,path):
        with closing(sqlite3.connect(path)) as db:
            db.row_factory=sqlite3.Row
            return {(r["indicator"],int(r["resolution_m"])):r for r in db.execute("SELECT o.*,v.scale_factor,v.fill_value_json FROM satellite_observations o JOIN product_variables v ON v.id=o.variable_id")}

    def test_a_copernicus_product_gives_every_variable_at_native_resolution(self):
        product={"name":NAME,"provider":"CDSE","path":SAFE_PATH};path,done,errors=self.delta("a",[product],safe(),ci.measure_sentinel)
        self.assertEqual((done,errors),([NAME],[]));rows=self.rows(path)
        wanted={(k,int(v["resolution_m"])) for k,v in ci.registry().items() if v["product"]=="MSIL2A" and not ci.derived(v)};self.assertLessEqual(wanted,set(rows))
        self.assertFalse({k for k,_ in rows}&set(INDICES),"the indices are not stored")
        read=lambda *k:ci.decode(rows[k]["payload_blob"],rows[k]["native_dtype"],rows[k]["encoding_json"])
        red,nir=(read(b,10)/1e4-.1 for b in ("B04","B08"))
        with closing(sqlite3.connect(path)) as db:again=ci.recalculate(db,rows["B04",10]["acquisition_id"])
        self.assertEqual(set(again),set(INDICES));np.testing.assert_allclose(again["NDVI"],((nir-red)/(nir+red)).astype("float32"),rtol=1e-6)
        self.assertTrue(np.isfinite(read("CCC",20)).all() and (read("CCC",20)>0).all())
        with closing(sqlite3.connect(path)) as db:
            db.row_factory=sqlite3.Row
            support=next(r for r in db.execute("SELECT * FROM pixel_supports") if r["resolution_m"]==20)
            index,centre,members=ci.read_support(support);self.assertEqual(index.size,again["NDMI"].size);self.assertEqual(centre.size,index.size)
            self.assertEqual({k:sorted(v) for k,v in members.items()},{self.a:["p1","p2"],self.b:["p3"]})
            self.assertEqual({r[0] for r in db.execute("SELECT DISTINCT territory_id FROM satellite_observation_territories")},{self.a,self.b})
        # The 10 m number of a 20 m pixel is the one that GDAL takes with its nearest rule.
        key=next(k for k in safe() if "_B04_" in k)
        with MemoryFile(safe()[key]) as m,m.open() as d,WarpedVRT(d,crs=UTM,transform=Affine(20,0,X0,0,-20,Y0),width=60,height=60,resampling=rasterio.enums.Resampling.nearest) as v:
            np.testing.assert_array_equal(v.read(1).ravel()[index],read("B04",20))

    def test_a_cloudy_product_is_recorded_as_missing_and_never_as_zero(self):
        path,done,_=self.delta("a",[{"name":NAME,"provider":"CDSE","path":SAFE_PATH}],safe(True),ci.measure_sentinel);rows=self.rows(path)
        self.assertEqual(done,[NAME]);self.assertEqual({rows[k,int(v["resolution_m"])]["storage_kind"] for k,v in ci.registry().items() if v["product"]=="MSIL2A" and not ci.derived(v)},{"missing"})
        with closing(sqlite3.connect(path)) as db:self.assertEqual(set(ci.recalculate(db,rows["SCL",20]["acquisition_id"]).values()),{None})
        self.assertIsNone(rows["CCC",20]["payload_blob"]);self.assertEqual(rows["SCL",20]["storage_kind"],"block")

    def old_partition(self,change=False,cloud=False):
        """A partition as it was stored until 2026-12, with the 34 indices."""
        from copernicus_native import vector_index
        path,_,_=self.delta("old",[{"name":NAME,"provider":"CDSE","path":SAFE_PATH}],safe(cloud),ci.measure_sentinel);writer=ci.Writer(path,"0"*64,{"test":"old"})
        writer.db.row_factory=None;aid,vid,start=writer.db.execute("SELECT a.id,a.product_version_id,a.observed_start FROM acquisitions a").fetchone()
        uri=writer.db.execute("SELECT original_uri FROM acquisitions").fetchone()[0];writer.current=dict(aid=aid,vid=vid,source="CDSE",start=start,product=NAME,uri=uri)
        engine=ci.Sentinel(writer,self.parcels,"0"*64,ci.S3(FakeS3(safe(cloud))));p=engine.open({"name":NAME,"provider":"CDSE","path":SAFE_PATH});grids=engine.grids("16PCV",p["source"])
        for code,values in ci.recalculate(writer.db,aid).items():
            v=ci.registry()[code];support=grids[0 if v["resolution_m"]==10 else 1]
            if change and code=="NDVI":values=values.copy();values[np.flatnonzero(np.isfinite(values))[0]]+=1e-6
            writer.store(code,np.empty(0,"float32") if values is None else values,support,v["unit"],0 if values is None else int(np.isfinite(values).sum()),v["family"],path=f"{code}@{v['version']}",missing="no pixel" if values is None else None)
        writer.close([],{});return path

    def test_stored_indices_are_removed_only_when_all_are_recalculated_exactly(self):
        path=self.old_partition();before=ci.verify(path);self.assertLessEqual(set(INDICES),set(before["variables"]))
        result=ci.drop_indices(path);after=ci.verify(path)
        self.assertEqual((result["identical"],result["removed"]),(34,34))
        self.assertEqual(after["variables"],{k:v for k,v in before["variables"].items() if k not in INDICES});self.assertEqual(after["products"],before["products"])

    def test_one_different_number_stops_the_removal(self):
        path=self.old_partition(change=True);before=ci.verify(path)
        with self.assertRaisesRegex(RuntimeError,"nothing was removed"):ci.drop_indices(path)
        self.assertEqual(ci.verify(path),before)

    def test_a_cloudy_stored_product_is_also_reduced(self):
        path=self.old_partition(cloud=True);self.assertEqual({k:v for k,v in ci.drop_indices(path).items() if v},{"without_valid_pixels":34,"removed":34})

    def test_a_partition_is_compacted_without_asking_for_its_products_again(self):
        release=self.root/"release";release.mkdir();group=self.root/"g";group.mkdir()
        def gh(*a):
            if a[1]=="upload":
                for f in a[3:-1]:(release/Path(f).name).write_bytes(Path(f).read_bytes())
            elif a[1]=="download":(Path(a[6])/a[4]).write_bytes((release/a[4]).read_bytes())
            return ""
        source=self.old_partition();source.parent.rename(group/"d")
        with patch.object(ci,"gh",gh),patch.object(ci,"INDEX",self.root/"index"):
            ci.publish(Namespace(partition="s2-2022-01",deltas=group,work=self.root));index=self.root/"index/s2-2022-01.json";old=json.loads(index.read_text())
            old["registry"]=sorted(old["registry"]+[f"{k}:{ci.registry()[k]['version']}" for k in INDICES]);index.write_text(json.dumps(old))
            self.assertEqual(ci.stored("s2-2022-01","0"*64),{NAME},"a month that still has its indices is complete")
            ci.compact(Namespace(partition="s2-2022-01",work=self.root));new=json.loads(index.read_text())
            self.assertEqual(ci.stored("s2-2022-01","0"*64),{NAME});self.assertFalse(set(INDICES)&set(new["variables"]));self.assertEqual(new["registry"],ci.required("s2-2022-01"))
            self.assertNotEqual(new["asset"],old["asset"]);self.assertTrue((release/(old["asset"]+".sqlite.gz")).exists(),"the old file stays until clean")

    def test_clms_keeps_the_original_numbers_and_one_failure_does_not_stop_the_rest(self):
        good,files=clms();bad={**good,"name":good["name"].replace("RT6","RT2"),"path":"/eodata/CLMS/none/"}
        path,done,errors=self.delta("a",[bad,good],files,ci.measure_clms);rows=self.rows(path)
        self.assertEqual(done,[good["name"]]);self.assertEqual([e["product"] for e in errors],[bad["name"]])
        lai=rows["LAI",300];values=ci.decode(lai["payload_blob"],lai["native_dtype"],lai["encoding_json"])
        self.assertEqual((values.dtype,lai["scale_factor"],lai["fill_value_json"]),(np.dtype("uint8"),.0333333333,"255.0"));self.assertEqual(len(rows),6)
        with closing(sqlite3.connect(path)) as db:db.row_factory=sqlite3.Row;index=ci.read_support(db.execute("SELECT * FROM pixel_supports").fetchone())[0]
        with MemoryFile(next(v for k,v in files.items() if "-LAI-" in k)) as m,m.open() as d:np.testing.assert_array_equal(d.read(1).ravel()[index],values)

    def test_a_partition_grows_without_duplicates_or_replacements(self):
        good,files=clms();first,_,_=self.delta("a",[good],files,ci.measure_clms);again,_,_=self.delta("b",[good],files,ci.measure_clms)
        target=self.root/"p.sqlite";ci.create(target)
        self.assertEqual((ci.merge(first,target),ci.merge(again,target)),(6,0));before=ci.verify(target)
        changed={k:(raster(np.full((1000,1200),9,"uint8"),Affine(1/336,0,-90,0,-1/336,14),CRS.from_epsg(4326)) if "-LAI-" in k else v) for k,v in files.items()}
        other,_,_=self.delta("c",[good],changed,ci.measure_clms)
        with self.assertRaisesRegex(RuntimeError,"other numbers"):ci.merge(other,target)
        self.assertEqual(ci.verify(target),before)

    def test_the_previous_file_stays_until_the_new_one_is_verified_and_indexed(self):
        release=self.root/"release";release.mkdir()
        def gh(*a):
            if a[1]=="upload":
                for f in a[3:-1]:(release/Path(f).name).write_bytes(Path(f).read_bytes())
            elif a[1]=="download":(Path(a[6])/a[4]).write_bytes((release/a[4]).read_bytes())
            elif a[1]=="delete-asset":(release/a[3]).unlink()
            elif a[1]=="view":return json.dumps({"assets":[{"name":p.name} for p in release.iterdir()]})
            return ""
        lai,files=clms();dmp,more=clms("FAPAR",("FAPAR","RMSE","QFLAG","NOBS","LAFTER","LBEFORE"))
        with patch.object(ci,"gh",gh),patch.object(ci,"INDEX",self.root/"index"):
            stored=[]
            for i,(product,objects) in enumerate(((lai,files),(dmp,more))):
                group=self.root/f"g{i}";group.mkdir();path,_,_=self.delta(f"g{i}/d",[product],objects,ci.measure_clms)
                ci.publish(Namespace(partition="clms",deltas=group,work=self.root));stored.append(json.loads((self.root/"index/clms.json").read_text()))
                self.assertEqual(len(list(release.iterdir())),2*(i+1))
            ci.publish(Namespace(partition="clms",deltas=self.root/"g1",work=self.root))
            self.assertEqual(json.loads((self.root/"index/clms.json").read_text()),stored[1],"a repeated delta changes nothing")
            ci.clean(Namespace(partition="clms"))
            self.assertEqual({p.name.split(".sqlite")[0].removesuffix(".json") for p in release.iterdir()},{stored[1]["asset"]})
            self.assertEqual([s["observations"] for s in stored],[6,12]);self.assertEqual(ci.stored("clms","0"*64),{lai["name"],dmp["name"]})
            self.assertEqual(ci.stored("clms","1"*64),set(),"another geometry asks for the products again")

class CatalogueTests(unittest.TestCase):
    def test_the_public_copy_is_preferred_and_the_newest_baseline_is_used_otherwise(self):
        bounds={"X":("SV",[-89.1,13.4,-89.,13.5])};shape={"type":"Polygon","coordinates":[[[-90,13],[-88,13],[-88,14],[-90,14],[-90,13]]]}
        name="S2A_MSIL2A_2022011{}T161641_N0{}_R140_T16PCV_20240430T193033.SAFE"
        listed=[{"Name":name.format(d,b),"S3Path":"/eodata/x","GeoFootprint":shape} for d,b in ((0,"301"),(0,"510"),(5,"510"))]
        public=[{"id":"s","geometry":shape,"properties":{"s2:product_uri":name.format(5,"509")}}]
        with patch.object(ci,"odata",return_value=listed),patch.object(ci,"stac",return_value=public):
            found=ci.sentinel_products(2022,1,bounds,"2020-01-01","2026-12-31")
        self.assertEqual([(p["name"],p["provider"]) for p in found],[(name.format(0,"510"),"CDSE"),(name.format(5,"509"),"ELEMENT84")])

    def test_the_most_consolidated_period_is_used(self):
        date={"Start":"2022-01-10T00:00:00Z","End":"2022-01-20T00:00:00Z"}
        rows=[{"Name":f"c_gls_LAI300-RT{n}_202201100000_GLOBE_OLCI_V2.0.1_cog","S3Path":"/eodata/x","ContentDate":date,"PublicationDate":"x"} for n in (0,6,2)]
        with patch.object(ci,"odata",return_value=rows):self.assertEqual([p["name"][:19] for p in ci.clms_products(["LAI"],"2022-01-01","2022-02-01")],["c_gls_LAI300-RT6_20"])

if __name__=="__main__":unittest.main()
