"""Public CSR GRACE-FO product sample: native product values, no interpolation.
Only GRACE-FO epochs (June 2018 to May 2025); GRACE predecessor excluded.
CSR is a separate provider/product, not a replacement for JPL or Copernicus.
"""
import argparse, base64, datetime, hashlib, json, re, sqlite3, tempfile
from pathlib import Path
from urllib.parse import urljoin,urlparse
import requests
import numpy as np
from netCDF4 import Dataset,num2date
from shapely.geometry import mapping,box
from shapely.prepared import prep
from step13_cdse_catalogue import get_geometries,canonical,sha
from migrate_satellite_storage_v2 import migrate_copy,CORE

PAGE="https://www2.csr.utexas.edu/grace/RL0603_mascons.html"
FILENAME="CSR_GRACE_GRACE-FO_RL0603_Mascons_all-corrections.nc"
def attr(value):
    if isinstance(value,np.ndarray) or isinstance(value,np.generic):
        a=np.asarray(value)
        if a.dtype.kind=="O":raise TypeError("Unsupported object attribute")
        return {"dtype":a.dtype.str,"shape":list(a.shape),"bytes_b64":base64.b64encode(a.tobytes()).decode()}
    if isinstance(value,bytes):return {"bytes_b64":base64.b64encode(value).decode()}
    if isinstance(value,(str,int,float)) or value is None:return value
    raise TypeError(type(value).__name__)
def attrs(v):return {k:attr(v.getncattr(k)) for k in v.ncattrs()}
def download(path):
    from html.parser import HTMLParser
    class Links(HTMLParser):
        def __init__(self):super().__init__();self.urls=[]
        def handle_starttag(self,tag,attributes):
            if tag=="a":
                u=dict(attributes).get("href","")
                if FILENAME in u:self.urls.append(urljoin(PAGE,u))
    p=Links();r=requests.get(PAGE,timeout=60);r.raise_for_status();p.feed(r.text)
    urls={u for u in p.urls if urlparse(u).scheme=="https" and urlparse(u).hostname=="download.csr.utexas.edu"}
    if len(urls)!=1:raise RuntimeError("Official CSR data link could not be resolved uniquely")
    uri=urls.pop();h=hashlib.sha256()
    with requests.get(uri,stream=True,timeout=180) as r:
        r.raise_for_status()
        with path.open("wb") as f:
            for b in r.iter_content(1024*1024):
                if b:h.update(b);f.write(b)
    return uri,h.hexdigest()

def execute(out):
    master_hash,geoms=get_geometries()
    with tempfile.TemporaryDirectory() as d:
        source=Path(d)/FILENAME
        uri,checksum=download(source)
        with Dataset(source) as ds:
            ds.set_auto_maskandscale(False)
            if ds.groups:raise RuntimeError("Unexpected groups; inspect before loading")
            for k in ("lat","lon","time","lwe_thickness"):
                if k not in ds.variables:raise RuntimeError("Missing expected native field: "+k)
            lat=np.asarray(ds["lat"][:]);lon=np.asarray(ds["lon"][:]);t=np.asarray(ds["time"][:])
            if lat.ndim!=1 or lon.ndim!=1 or t.ndim!=1:raise RuntimeError("Unexpected coordinate layout")
            dlat=float(abs(np.diff(lat)[0]));dlon=float(abs(np.diff(lon)[0]))
            if not np.allclose(abs(np.diff(lat)),dlat) or not np.allclose(abs(np.diff(lon)),dlon):
                raise RuntimeError("Nonuniform grid needs native bounds")
            # CSR uses capitalized Units, unlike CF convention. Preserve original attributes.
            time_attrs={k.lower():ds["time"].getncattr(k) for k in ds["time"].ncattrs()}
            global_attrs={k.lower():ds.getncattr(k) for k in ds.ncattrs()}
            units=str(time_attrs.get("units",""))
            if " since " not in units.lower():
                epoch=str(time_attrs.get("time_epoch",global_attrs.get("time_epoch","")))
                if units.strip().lower() not in ("day","days","d") or not re.search(r"2002[-/]01[-/]01",epoch):
                    raise RuntimeError("Unresolved native time convention: "+repr({"units":units,"time_epoch":epoch}))
                units="days since 2002-01-01 00:00:00"
            dates=num2date(t,units,calendar=str(time_attrs.get("calendar","standard")))
            date_strings=[x.strftime("%Y-%m-%d") for x in dates]
            ti=[i for i,x in enumerate(date_strings) if "2018-06-01"<=x<"2025-06-01"]
            if not ti:raise RuntimeError("No GRACE-FO epochs found")
            cells=[];members={i:[] for i in geoms}
            for i,y in enumerate(lat):
                if not 12<float(y)<16:continue
                for j,x in enumerate(lon):
                    xw=(float(x)+180)%360-180
                    if not -91<xw<-86:continue
                    g=box(xw-dlon/2,float(y)-dlat/2,xw+dlon/2,float(y)+dlat/2)
                    ids=[k for k,p in geoms.items() if p.intersects(g)]
                    if ids:
                        pos=len(cells);cells.append((i,j))
                        for k in ids:members[k].append(pos)
            if not cells or any(not v for v in members.values()):raise RuntimeError("Missing territorial grid intersections")
            initial=out/"initial.sqlite";dbpath=out/"grace-fo-csr.sqlite"
            with sqlite3.connect(initial) as c:c.executescript(CORE.read_text())
            migrate_copy(initial,dbpath);initial.unlink()
            now=datetime.datetime.now(datetime.timezone.utc).isoformat()
            manifest={"source":uri,"source_sha256":checksum,"source_bytes":source.stat().st_size,
                      "global_attributes":attrs(ds),"native_dimensions":{k:len(v) for k,v in ds.dimensions.items()},
                      "variables":{},"grid_cells":cells,"territory_cells":members,"time_indices":ti,
                      "dates":[date_strings[i] for i in ti],"geometry_master_sha256":master_hash,
                      "warning":"CSR published 0.25-degree representation; effective resolution is regional, not parcel scale. No DeltaX aggregation or interpolation."}
            with sqlite3.connect(dbpath) as c:
                c.execute("PRAGMA foreign_keys=ON")
                for k,g in geoms.items():c.execute("INSERT INTO territories VALUES (?,?,?,?,?,?)",(k,"SV",k,None,canonical(mapping(g)),now))
                c.execute("INSERT INTO sources VALUES (?,?,?,?,?,?,?)",("CSR","Center for Space Research","University of Texas at Austin",PAGE,"provider release","RL06.3",now))
                for sid in ("GRACEFO1","GRACEFO2"):
                    c.execute("INSERT INTO sensors(id,platform_id,official_code,official_name,technology) VALUES (?,?,?,?,?)",(sid+"-MWI",sid,"MWI","Microwave ranging instrument","gravimetry"))
                pv="CSR-RL0603-"+checksum[:16]
                c.execute("INSERT INTO product_versions(id,source_id,official_code,version,processing_level,format,documentation_url,metadata_json) VALUES (?,?,?,?,?,?,?,?)",
                          (pv,"CSR","CSR_GRACE_GRACE-FO_RL0603_Mascons_all-corrections","RL06.3+"+checksum[:16],"provider mascon grid","NetCDF",PAGE,canonical({"release":"RL06.3","combined_source":True,"retained_period":"GRACE-FO only"})))
                for sid in ("GRACEFO1","GRACEFO2"):c.execute("INSERT INTO product_sensors VALUES (?,?,?)",(pv,sid+"-MWI","joint"))
                c.execute("INSERT INTO acquisitions(id,product_version_id,provider_product_id,observed_start,observed_end,retrieved_at,original_uri,metadata_json) VALUES (?,?,?,?,?,?,?,?)",
                          ("a",pv,FILENAME+":"+checksum,date_strings[ti[0]],date_strings[ti[-1]],now,uri,canonical({"native_time_indices":ti,"source_file_multi_epoch":True,"dates":manifest["dates"]})))
                for sid in ("GRACEFO1","GRACEFO2"):c.execute("INSERT INTO acquisition_sensors VALUES (?,?,?)",("a",sid+"-MWI","joint"))
                c.execute("INSERT INTO acquisition_assets(id,acquisition_id,original_filename,original_uri,format,asset_role,byte_count,source_checksum,attributes_json) VALUES (?,?,?,?,?,?,?,?,?)",
                          ("asset","a",FILENAME,uri,"NetCDF","original product",source.stat().st_size,checksum,canonical(manifest["global_attributes"])))
                c.execute("INSERT INTO spatial_supports(id,acquisition_id,support_type,native_grid_id,crs,dimensions_json,resolution_x,resolution_y,native_index_json) VALUES (?,?,?,?,?,?,?,?,?)",
                          ("grid","a","grid_cell",pv,"provider geographic ellipsoidal grid",canonical([len(lat),len(lon)]),dlon,dlat,canonical(cells)))
                c.execute("INSERT INTO ingestion_runs(id,started_at,finished_at,software_version,configuration_hash,status) VALUES (?,?,?,?,?,?)",("run",now,now,"csr-native-v1",master_hash,"sample"))
                for name,v in ds.variables.items():
                    dims=list(v.dimensions); va=attrs(v)
                    if np.dtype(v.dtype).kind not in "biufcS":raise RuntimeError("Unsupported variable dtype "+name)
                    # Keep every source variable, preserving raw data type and original indices.
                    if "lat" in dims and "lon" in dims:
                        parts=[]
                        for i,j in cells:
                            ix=tuple(i if k=="lat" else j if k=="lon" else ti if k=="time" else slice(None) for k in dims)
                            parts.append(np.asarray(v[ix]))
                        a=np.ascontiguousarray(np.stack(parts,axis=0))
                        selection={"cell_indices":cells,"time_indices":ti if "time" in dims else None,"source_dimensions":dims,"stored_order":["cell"]+[k for k in dims if k not in ("lat","lon")]}
                        mapping_mode="cell"
                    else:
                        ix=tuple(sorted({i for i,j in cells}) if k=="lat" else sorted({j for i,j in cells}) if k=="lon" else ti if k=="time" else slice(None) for k in dims)
                        a=np.ascontiguousarray(np.asarray(v[ix]))
                        selection={"source_dimensions":dims,"indices":{k:list(x) for k,x in zip(dims,ix) if isinstance(x,list)}}
                        mapping_mode="coordinate_or_metadata"
                    payload=a.tobytes()
                    if not payload:raise RuntimeError("Unexpected empty selection: "+name)
                    enc={"dtype":a.dtype.str,"shape":list(a.shape),"source_attributes":va,"selection":selection}
                    varid="v:"+name
                    unit=str(next((v.getncattr(k) for k in v.ncattrs() if k.lower()=="units"),"1"))
                    c.execute("INSERT INTO product_variables(id,product_version_id,native_code,native_path,official_name,variable_role,native_dtype,dimensions_json,unit,attributes_json,documentation_url) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                              (varid,pv,name,"/"+name,str(getattr(v,"long_name",name)),"measurement" if name=="lwe_thickness" else "provider_variable",np.dtype(v.dtype).str,canonical(dims),unit,canonical(va),PAGE))
                    cols="id,source_id,indicator,observed_at,retrieved_at,unit,spatial_support,quality,provenance_json,variable_id,acquisition_id,asset_id,support_id,storage_kind,native_dtype,shape_json,source_selection_json,payload_blob,payload_sha256,element_count,byte_count,encoding_json,ingestion_run_id"
                    args=("obs:"+name,"CSR",name,date_strings[ti[0]],now,unit,"provider grid/coordinates","raw; original attributes retained",canonical({"source_sha256":checksum}),varid,"a","asset","grid","block",a.dtype.str,canonical(list(a.shape)),canonical(selection),payload,sha(payload),int(a.size),len(payload),canonical(enc),"run")
                    c.execute("INSERT INTO satellite_observations("+cols+") VALUES ("+",".join("?" for _ in args)+")",args)
                    if mapping_mode=="cell":
                        for k,positions in members.items():c.execute("INSERT INTO satellite_observation_territories VALUES (?,?,?,?,?)",("obs:"+name,k,master_hash,canonical(positions),"native product cell intersection"))
                    recovered=c.execute("SELECT payload_blob FROM satellite_observations WHERE id=?",("obs:"+name,)).fetchone()[0]
                    if recovered!=payload:raise RuntimeError("Round-trip mismatch "+name)
                    manifest["variables"][name]={"dtype":a.dtype.str,"shape":list(a.shape),"elements":int(a.size),"bytes":len(payload),"sha256":sha(payload),"selection":selection}
                c.commit()
                assert c.execute("PRAGMA integrity_check").fetchone()==("ok",)
                assert c.execute("PRAGMA foreign_key_check").fetchall()==[]
            (out/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
            return {"status":"verified_product_subset","product":"CSR GRACE-FO RL06.3","source_uri":uri,"source_sha256":checksum,
                    "epochs":len(ti),"cells":len(cells),"territories":len(geoms),"variables":len(manifest["variables"]),
                    "measurement_values":manifest["variables"]["lwe_thickness"]["elements"],
                    "all_elements":sum(v["elements"] for v in manifest["variables"].values()),
                    "first":date_strings[ti[0]],"last":date_strings[ti[-1]],"integrity":"exact raw byte round-trip",
                    "not_complete":"single CSR product; no claim of JPL coverage or other satellite downloads"}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    try:r=execute(a.output)
    except Exception as e:
        r={"status":"failed","error_type":type(e).__name__,"reason":str(e),"measurement_values_verified":0}
        (a.output/"report.json").write_text(json.dumps(r,indent=2));print(json.dumps(r));raise
    (a.output/"report.json").write_text(json.dumps(r,indent=2));print(json.dumps(r))
