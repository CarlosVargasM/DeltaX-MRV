"""SQL064 CDSE numeric pixel extraction; no full scenes or raster files on disk.

All overlapping catalog acquisitions per month; no monthly aggregation is implied.
All scopes are loaded exclusively from task7_areas. The older generic
COG acquisition paths must not be used.
"""
import argparse, calendar, hashlib, io, json, math, re, sqlite3, tarfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
from pyproj import Transformer
from shapely.geometry import shape, box, mapping
from shapely.ops import transform
from rasterio.io import MemoryFile
from rasterio.features import geometry_mask
from task7_policy import policy, prepare, token, catalog, process_response
from parameters import initialize
from sentinel_indices import calculate

def dumps(x):
    return json.dumps(x, ensure_ascii=False, allow_nan=False, sort_keys=True)

def number(x):
    return float(x) if math.isfinite(float(x)) else None

def product_tile(item):
    match=re.search(r"_T(\d{2}[A-Z]{3})(?:_|$)",item["id"])
    if not match:
        raise ValueError("Catalog product has no identifiable MGRS tile")
    return match.group(1)

def acquire(access, p, item, geo, resolution):
    tile=product_tile(item)
    when=item["properties"]["datetime"]
    # The native Sentinel-2 tile UTM zone; align both grids to multiples of 20 m.
    epsg=(32600 if tile[2]>="N" else 32700)+int(tile[:2])
    poly=transform(Transformer.from_crs(4326,epsg,always_xy=True).transform,shape(geo))
    w,s,e,n=poly.bounds
    w,s,e,n=math.floor(w/20)*20,math.floor(s/20)*20,math.ceil(e/20)*20,math.ceil(n/20)*20
    width,height=round((e-w)/resolution),round((n-s)/resolution)
    if width*height>5_000_000:
        raise ValueError("Area exceeds existing pixel safety limit")
    keys=["B02","B04","B08"] if resolution==10 else ["B05","B08","B11","B12"]
    # 10 m SCL is nearest-neighbor alignment of the native 20 m categorical band.
    names=keys+["SCL","dataMask"]
    units=["REFLECTANCE"]*len(keys)+["DN","DN"]
    script="//VERSION=3\n"+"""
function setup() {
  return {input:[{bands:BANDS,units:UNITS}],output:{id:"default",bands:COUNT,sampleType:"FLOAT32"},mosaicking:"TILE"};
}
var candidates=[];
function productMatches(t) {
  // Exact SAFE identity is mandatory; normalize the API date as a Date or ISO string.
  let parts=String(t.dataPath||"").split("/").map(s=>s.toUpperCase().endsWith(".SAFE")?s.slice(0,-5):s);
  let d=new Date(t.date);
  return parts.includes(PRODUCT) && !isNaN(d.getTime()) && d.toISOString().slice(0,10)===DAY;
}
function preProcessScenes(c) {
  candidates=c.scenes.tiles.map(t=>({date:t.date,dataPath:t.dataPath,shId:t.shId}));
  c.scenes.tiles=c.scenes.tiles.filter(productMatches);
  return c;
}
function evaluatePixel(samples) {
  if(samples.length!==1 || !samples[0].dataMask) return EMPTY;
  let s=samples[0];
  return VALUES;
}
function updateOutputMetadata(scenes,inputMetadata,outputMetadata) {
  outputMetadata.userData={tiles:scenes.tiles,candidates:candidates};
}
""".replace("BANDS",dumps(names)).replace("UNITS",dumps(units)).replace("COUNT",str(len(names))).replace("PRODUCT",dumps(re.sub(r"\.SAFE$","",item["id"],flags=re.I))).replace("DAY",dumps(when[:10])).replace("EMPTY",dumps([0]*len(names))).replace("VALUES","["+ ",".join("s."+k for k in names)+"]")
    # Request only the actual analysis circle, never a complete Sentinel tile.
    payload={"input":{"bounds":{"bbox":[w,s,e,n],"geometry":mapping(poly),"properties":{"crs":f"http://www.opengis.net/def/crs/EPSG/0/{epsg}"}},
        "data":[{"type":p["collection"],"dataFilter":{"timeRange":{"from":when[:10]+"T00:00:00Z","to":when[:10]+"T23:59:59Z"}},
        "processing":{"upsampling":"NEAREST","downsampling":"NEAREST","harmonizeValues":False}}]},
        "output":{"width":width,"height":height,"responses":[{"identifier":"default","format":{"type":"image/tiff"}},{"identifier":"userdata","format":{"type":"application/json"}}]},"evalscript":script}
    # A narrow acquisition window avoids adjacent MGRS tiles acquired seconds
    # apart on the same day. The exact product/path provenance gate below
    # remains mandatory; never accept a substitute or an unverified raster.
    instant=datetime.fromisoformat(when.replace("Z","+00:00"))
    def iso(t): return t.isoformat(timespec="milliseconds").replace("+00:00","Z")
    if item.get("properties",{}).get("datetime"):
        payload["input"]["data"][0]["dataFilter"]["timeRange"]={"from":iso(instant-timedelta(seconds=2)),"to":iso(instant+timedelta(seconds=2))}
    raw=process_response(access,payload,p)
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        meta=json.load(tar.extractfile("userdata.json"))
        tiles=meta.get("tiles",[])
        expected=re.sub(r"\.SAFE$","",item["id"],flags=re.I)
        if len(tiles)!=1 or expected not in [re.sub(r"\.SAFE$","",part,flags=re.I) for part in str(tiles[0].get("dataPath","")).split("/")] or str(tiles[0].get("date",""))[:10]!=when[:10]:
            raise ValueError("CDSE provenance mismatch: "+dumps({"catalog_product":item["id"],"catalog_date":when,"process_candidates":meta.get("candidates",[]),"matched_tiles":tiles}))
        raster=tar.extractfile("default.tif").read()
    with MemoryFile(raster) as mem, mem.open() as ds:
        if ds.crs.to_epsg()!=epsg or ds.width!=width or ds.height!=height or ds.count!=len(names):
            raise ValueError("Unexpected numeric output grid")
        if abs(ds.transform.a-resolution)>1e-6 or abs(ds.transform.e+resolution)>1e-6 or abs(ds.transform.b)>1e-8 or abs(ds.transform.d)>1e-8:
            raise ValueError("Native resolution mismatch")
        arr=ds.read(); tr=ds.transform
    inside=geometry_mask([mapping(poly)],out_shape=arr.shape[1:],transform=tr,invert=True)
    layers=dict(zip(names,arr))
    scl=layers["SCL"]; mask=layers["dataMask"]
    if not np.isin(scl[inside],range(12)).all() or not np.isin(mask[inside],[0,1]).all():
        raise ValueError("Invalid SCL or dataMask")
    if not (inside & (mask==1)).any(): raise ValueError("No actual pixels for selected acquisition")
    aliases={"B02":"blue","B04":"red","B05":"rededge1","B08":"nir","B11":"swir16","B12":"swir22"}
    bands={aliases[k]:layers[k] for k in keys}
    indicators=["NDVI","EVI","SAVI"] if resolution==10 else ["NDRE","NDMI","NBR"]
    results={}; raw_indices={}; valid_indices={}
    for name in indicators:
        results[name],valid_indices[name],raw_indices[name]=calculate(name,bands,scl,inside,return_raw=True,additional_valid=(scl==4)&(mask==1))
    # Record the source tile separately, and coordinates and numeric values per pixel.
    xy=Transformer.from_crs(epsg,4326,always_xy=True)
    rows=[]; counts={str(k):0 for k in range(12)}; areas={str(k):0.0 for k in range(12)}
    for rr,cc in np.argwhere(inside):
        rr,cc=int(rr),int(cc); x,y=tr*(cc+.5,rr+.5); lon,lat=xy.transform(x,y)
        area=poly.intersection(box(x-resolution/2,y-resolution/2,x+resolution/2,y+resolution/2)).area/10000
        if area<=0:continue
        code=int(scl[rr,cc]); available=int(mask[rr,cc]);counts[str(code)]+=1;areas[str(code)]+=area
        rows.append((lat,lon,code,available,area,dumps({k:number(layers[k][rr,cc]) if available else None for k in keys}),dumps({k:number(v[rr,cc]) for k,v in raw_indices.items()}),dumps({k:number(v[rr,cc]) for k,v in valid_indices.items()})))
    total=sum(areas.values())
    cloud=sum(areas[str(k)] for k in [8,9,10])/total*100 if total else None
    water=areas["6"]/total*100 if total else None
    meta.update({"catalog_product":item["id"],"observed_at":when,"resolution_m":resolution,"crs":epsg,"alignment":"20m aligned UTM; nearest categorical alignment at 10m; B08 aligned nearest at 20m",
        "scl_counts":counts,"scl_area_ha":areas,"cloud_percent":cloud,"water_percent":water,"desert_percent":None,
        "cloud_alert":cloud is not None and cloud>float(p["cloud_alert_percent"]),"water_alert":water is not None and water>float(p["water_alert_percent"]),"desert_alert":None,"indicators":results,
        "response_sha256":hashlib.sha256(raw).hexdigest(),"pixel_count":len(rows)})
    return rows,meta

def main():
    a=argparse.ArgumentParser();a.add_argument("--db",required=True);a.add_argument("--cooperative",required=True);a.add_argument("--month",required=True);a.add_argument("--out",required=True);args=a.parse_args()
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    report={"source":"CDSE","cooperative":args.cooperative,"month":args.month,"status":"processing_error","monthly_aggregation":False}
    try:
        with sqlite3.connect(args.db) as db:
            initialize(db);prepare(db);p=policy(db)
            row=db.execute("SELECT geometry_json,status FROM task7_areas WHERE cooperative_id=?",(args.cooperative,)).fetchone()
            if not row or row[1]!="ready":raise ValueError("No approved analysis area")
            if not p["start_month"]<=args.month<=p["end_month"]:raise ValueError("Month outside SQL064")
            geo=json.loads(row[0]);y,m=map(int,args.month.split("-"));start=date(y,m,1);end=min(date(y,m,calendar.monthrange(y,m)[1]),datetime.now(timezone.utc).date())
            access=token(p)
            report["oauth_verified"]=True
            items=catalog(access,geo,start.isoformat()+"T00:00:00Z",end.isoformat()+"T23:59:59Z",p)
            report["catalog_count"]=len(items)
            report["catalog_products"]=[{"id":i["id"],"datetime":i["properties"]["datetime"]} for i in items]
            if not items:
                report["status"]="no_data"
                db.execute("UPDATE task7_monthly SET status='no_data' WHERE cooperative_id=? AND month=?",(args.cooperative,args.month))
            else:
                # Extract every catalog product intersecting the registered circle.
                # Each product remains an independent observation at both resolutions.
                area=shape(geo)
                products=sorted({i["id"]:i for i in items if i.get("geometry") and shape(i["geometry"]).intersection(area).area>0}.values(),key=lambda i:(i["properties"]["datetime"],i["id"]))
                if not products:raise ValueError("No catalog product overlaps the analysis circle")
                report["selected_product_count"]=len(products)
                report["skipped_catalog_products"]=[i["id"] for i in items if i["id"] not in {j["id"] for j in products}]
                evidence=[]; stored=0
                for item in products:
                    for res in (10,20):
                        rows,meta=acquire(access,p,item,geo,res);evidence.append(meta)
                        db.executemany("INSERT OR REPLACE INTO task7_pixels VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            [(args.cooperative,args.month,item["id"],item["properties"]["datetime"],"CDSE",res,*r) for r in rows])
                        stored+=len(rows)
                report["acquisitions"]=evidence
                report["status"]="numeric_pixels_stored"
                report["stored_pixels"]=stored
                report["stored_product_count"]=len(products)
                # Raw acquisitions only; do not publish them as a monthly aggregate.
                db.execute("UPDATE task7_monthly SET status='pending_processing',product_ids_json=?,observation_dates_json=?,evidence_sha256=?,summary_json=? WHERE cooperative_id=? AND month=?",(dumps([i["id"] for i in products]),dumps([i["properties"]["datetime"] for i in products]),hashlib.sha256(dumps(evidence).encode()).hexdigest(),dumps(report),args.cooperative,args.month))
    except Exception as ex:
        report["error"]=str(ex)
    finally:
        (out/"extraction.json").write_text(dumps(report),encoding="utf-8")
        print(dumps({k:v for k,v in report.items() if k not in ("acquisitions","catalog_products")}),flush=True)
    return 0 if report["status"]=="numeric_pixels_stored" else 1

if __name__=="__main__":
    raise SystemExit(main())
