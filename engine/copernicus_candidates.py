"""Independent numerical Sentinel-2 alternate-provider candidates, never native MRV rows."""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sqlite3
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TOKEN = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
SH = "https://sh.dataspace.copernicus.eu"
ODATA = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
VERSION = "cdse-candidate-v1"
# Core definitions mirror 001_parameters.sql; extra indices are opt-in.
from spectral_catalog import INDICES, CORE, ALIASES, VERSION as CATALOG_VERSION, resolve, specs
SPECS = specs()

class ProviderError(Exception):
    def __init__(self, code, status=None):
        super().__init__(code)
        self.code, self.status = code, status

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",",":"), allow_nan=False)

def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def day_utc(day):
    return day.isoformat()+"T00:00:00Z"

def date_range(start, end):
    while start < end:
        yield start
        start += dt.timedelta(days=1)

def interval(day):
    return {"from":day_utc(day), "to":day_utc(day+dt.timedelta(days=1))}

def evalscript(indicator, process=False):
    _, bands, numerator, denominator = SPECS[indicator]
    definition=INDICES[indicator]
    classes=" || ".join("s.SCL==="+str(k) for k in definition["scl"])
    denom_check="Math.abs(denominator)" if definition["denominator_policy"]=="nonzero" else "denominator"
    inputs = list(bands)+["SCL","dataMask"]
    units = ["REFLECTANCE"]*len(bands)+["DN","DN"]
    output = '[{id:"default",bands:2,sampleType:"FLOAT32"}]' if process else '[{id:"index",bands:1,sampleType:"FLOAT32"},{id:"dataMask",bands:1}]'
    result = '[valid ? value : 0, valid ? 1 : 0]' if process else '{index:[valid ? value : 0],dataMask:[valid ? 1 : 0]}'
    checks = " && ".join(f"Number.isFinite(s.{b}) && s.{b}>=0" for b in bands)
    return f"""//VERSION=3
function setup() {{return {{input:[{{bands:{json.dumps(inputs)},units:{json.dumps(units)}}}],output:{output}}};}}
function evaluatePixel(s) {{
 let denominator={denominator};
 let value=({numerator})/denominator;
 let valid=s.dataMask===1 && ({classes}) && {checks} && Number.isFinite(denominator) && {denom_check}>0.000001 && Number.isFinite(value);
 return {result};
}}
"""

def grouped_evalscript(names):
    """One output + named dataMask per indicator, as specified by Statistical API.
    Share input bands and resolution, never intersect differing validity masks.
    """
    if not names or len(set(names))!=len(names) or "NDBI" in names:
        raise ValueError("Invalid grouped indicators")
    if len({SPECS[n][0] for n in names})!=1: raise ValueError("Do not mix resolutions")
    bands=sorted({b for n in names for b in SPECS[n][1]})
    outputs=[{"id":n,"bands":1,"sampleType":"FLOAT32"} for n in names]+[{"id":"dataMask","bands":list(names)}]
    lines=["//VERSION=3", "function setup() {return "+json.dumps({"input":[{"bands":bands+["SCL","dataMask"],"units":["REFLECTANCE"]*len(bands)+["DN","DN"]}],"output":outputs})+";}", "function evaluatePixel(s) {"]
    for j,n in enumerate(names):
        _,needed,num,den=SPECS[n]
        row=INDICES[n]
        classes=" || ".join("s.SCL==="+str(k) for k in row["scl"])
        checks=" && ".join(f"Number.isFinite(s.{b}) && s.{b}>=0" for b in needed)
        test=f"Math.abs(d{j})" if row["denominator_policy"]=="nonzero" else f"d{j}"
        lines += [f"let d{j}={den}, v{j}=({num})/d{j};",
                  f"let m{j}=s.dataMask===1 && ({classes}) && {checks} && Number.isFinite(d{j}) && {test}>0.000001 && Number.isFinite(v{j});"]
    vals=[json.dumps(n)+f":[m{j}?v{j}:0]" for j,n in enumerate(names)]
    vals.append("dataMask:["+ ",".join(f"m{j}?1:0" for j in range(len(names)))+"]")
    lines += ["return {"+",".join(vals)+"};","}"]
    return "\n".join(lines)+"\n"

def grouped_payload(bounds,start,end,names):
    result=statistics_payload(bounds,start,end,names[0])
    result["aggregation"]["evalscript"]=grouped_evalscript(names)
    return result

def parse_grouped(body,start,end,names):
    if body.get("status") not in (None,"OK") or not isinstance(body.get("data"),list):
        raise ProviderError("invalid_statistics_response")
    found={};expected={day_utc(d):d for d in date_range(start,end)}
    for row in body["data"]:
        d=expected.get(row.get("interval",{}).get("from"))
        if d is None or row["interval"]!=interval(d) or d in found or row.get("error"):
            raise ProviderError("invalid_or_duplicate_interval")
        try:
            found[d]={n:numeric_stats(row["outputs"][n]["bands"]["B0"]["stats"]) for n in names}
        except (KeyError,TypeError):raise ProviderError("missing_statistics")
    return found

def projected(geometry, res):
    # No territory is hardcoded. Project and align to a reproducible UTM grid.
    from shapely.geometry import shape, mapping
    from shapely.ops import transform
    from pyproj import Transformer
    g=shape(geometry)
    if g.geom_type not in ("Polygon","MultiPolygon") or g.is_empty or not g.is_valid:
        raise ValueError("Invalid master polygon")
    w,s,e,n=g.bounds
    if not (-180<=w<e<=180 and -80<=s<n<=84 and e-w<180):
        raise ValueError("Unsupported UTM geometry")
    p=g.representative_point()
    zone=max(1,min(60, int((p.x+180)//6)+1))
    epsg=(32600 if p.y>=0 else 32700)+zone
    pg=transform(Transformer.from_crs(4326,epsg,always_xy=True).transform,g)
    a,b,c,d=pg.bounds
    bbox=[math.floor(a/res)*res,math.floor(b/res)*res,math.ceil(c/res)*res,math.ceil(d/res)*res]
    return {"geometry":mapping(pg),"bbox":bbox,"properties":{"crs":f"http://www.opengis.net/def/crs/EPSG/0/{epsg}"}}

def sh_input(bounds, start, end):
    return {"bounds":bounds,"data":[{"type":"sentinel-2-l2a","dataFilter":{"timeRange":{"from":day_utc(start),"to":day_utc(end)},"mosaickingOrder":"mostRecent"},"processing":{"upsampling":"NEAREST","downsampling":"NEAREST","harmonizeValues":False}}]}

def statistics_payload(bounds, start, end, name):
    res=SPECS[name][0]
    return {"input":sh_input(bounds,start,end),"aggregation":{"timeRange":{"from":day_utc(start),"to":day_utc(end)},"aggregationInterval":{"of":"P1D"},"resx":res,"resy":res,"evalscript":evalscript(name)}}

def process_payload(bounds, day, name):
    res=SPECS[name][0]
    w,s,e,n=bounds["bbox"]
    width,height=round((e-w)/res),round((n-s)/res)
    if width<1 or height<1: raise ValueError("Empty sampling grid")
    # Process API supports max 2500 x 2500; do not silently downsample or pretend equivalent.
    if width>2500 or height>2500: raise ProviderError("process_requires_tiling")
    return {"input":sh_input(bounds,day,day+dt.timedelta(days=1)),"output":{"width":width,"height":height,"responses":[{"identifier":"default","format":{"type":"image/tiff"}}]},"evalscript":evalscript(name,True)}

def finite(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def numeric_stats(stats):
    total,missing=stats.get("sampleCount"),stats.get("noDataCount")
    if type(total) is not int or type(missing) is not int or not 0<=missing<=total:
        raise ProviderError("invalid_sample_counts")
    count=total-missing
    out={"sample_count":total,"valid_count":count,"mean":None,"min":None,"max":None,"std":None}
    # sampleCount includes pixels outside AOI geometry in some SH requests; not a native coverage test.
    if count:
        for api,col in (("mean","mean"),("min","min"),("max","max"),("stDev","std")):
            val=stats.get(api)
            if not finite(val): raise ProviderError("nonfinite_statistic")
            out[col]=val
        if out["min"]>out["mean"] or out["mean"]>out["max"] or out["std"]<0:
            raise ProviderError("invalid_statistic")
    return out

def parse_statistics(body,start,end):
    if body.get("status") not in (None,"OK") or not isinstance(body.get("data"),list):
        raise ProviderError("invalid_statistics_response")
    found={}
    expected={day_utc(d):d for d in date_range(start,end)}
    for row in body["data"]:
        d=expected.get(row.get("interval",{}).get("from"))
        if d is None or row["interval"]!=interval(d) or d in found:
            raise ProviderError("invalid_or_duplicate_interval")
        if row.get("error"): raise ProviderError("interval_error")
        try: stats=row["outputs"]["index"]["bands"]["B0"]["stats"]
        except (KeyError,TypeError): raise ProviderError("missing_statistics")
        found[d]=numeric_stats(stats)
    # Missing intervals are not zero, and are not marked complete.
    return found

def parse_process(data, bounds):
    import numpy as np
    from rasterio.io import MemoryFile
    from rasterio.features import geometry_mask
    with MemoryFile(data) as mem, mem.open() as src:
        if src.count!=2: raise ProviderError("invalid_process_bands")
        epsg=int(bounds["properties"]["crs"].rsplit("/",1)[1])
        if src.crs is None or src.crs.to_epsg()!=epsg: raise ProviderError("unexpected_process_crs")
        # In-memory numerical pixels only; no raster is persisted.
        vals,mask=src.read()
        inside=geometry_mask([bounds["geometry"]],out_shape=vals.shape,transform=src.transform,invert=True)
        if bool(np.any(inside & ~np.isin(mask,[0,1]))): raise ProviderError("invalid_process_mask")
        valid=inside & (mask==1) & np.isfinite(vals)
        data=vals[valid].astype("float64")
        stat={"sampleCount":int(inside.sum()),"noDataCount":int(inside.sum()-data.size)}
        if data.size: stat.update(mean=float(data.mean()),min=float(data.min()),max=float(data.max()),stDev=float(data.std()))
        return numeric_stats(stat)

class Client:
    def __init__(self, max_requests):
        self.max_requests=max_requests
        self.requests=0
        self.events=[]
        self.token=None
        self.expires=None
    def call(self, url, payload=None, *, form=False, auth=False, provider="catalog", binary=False):
        if self.requests>=self.max_requests: raise ProviderError("request_budget_exhausted")
        headers={"Accept":"image/tiff" if binary else "application/json"}
        if auth:
            if not self.token or self.expires<=dt.datetime.now(dt.timezone.utc): self.login()
            headers["Authorization"]="Bearer "+self.token
        if self.requests>=self.max_requests: raise ProviderError("request_budget_exhausted")
        data=None
        if payload is not None:
            headers["Content-Type"]="application/x-www-form-urlencoded" if form else "application/json"
            data=(urllib.parse.urlencode(payload) if form else canonical(payload)).encode()
        self.requests+=1
        event={"provider":provider,"http_status":None,"processing_units_reported":None}
        self.events.append(event)
        try:
            with urllib.request.urlopen(urllib.request.Request(url,data=data,headers=headers),timeout=90) as response:
                event["http_status"]=response.status
                raw=response.headers.get("X-ProcessingUnits-Spent")
                if raw:
                    try:
                        pu=float(raw)
                        if math.isfinite(pu) and pu>=0: event["processing_units_reported"]=pu
                    except ValueError: pass
                content=response.read()
                return content if binary else json.loads(content)
        except urllib.error.HTTPError as exc:
            event["http_status"]=exc.code
            # Never retain provider error bodies (may include user or credential material).
            raise ProviderError("http_error",exc.code) from None
        except (urllib.error.URLError,TimeoutError,OSError): raise ProviderError("transport_error") from None
        except (ValueError,UnicodeError): raise ProviderError("invalid_response") from None
    def login(self):
        from copernicus_credentials import credential_pair
        pair=credential_pair("sentinel_hub")
        if not pair: raise ProviderError("missing_cdse_credentials")
        _,cid,secret=pair
        data=self.call(TOKEN,{"client_id":cid,"client_secret":secret,"grant_type":"client_credentials"},form=True,provider="oauth")
        try:
            self.token=data["access_token"]
            self.expires=dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=max(0,int(data["expires_in"])-30))
        except (KeyError,ValueError,TypeError): raise ProviderError("invalid_token_response") from None
    def statistical(self,bounds,start,end,name):
        return parse_statistics(self.call(SH+"/statistics/v1",statistics_payload(bounds,start,end,name),auth=True,provider="statistical"),start,end)
    def statistical_group(self,bounds,start,end,names):
        if len(names)==1:
            n=names[0]
            return {d:{n:v} for d,v in self.statistical(bounds,start,end,n).items()}
        return parse_grouped(self.call(SH+"/statistics/v1",grouped_payload(bounds,start,end,names),auth=True,provider="statistical"),start,end,names)
    def process(self,bounds,day,name):
        return parse_process(self.call(SH+"/api/v1/process",process_payload(bounds,day,name),auth=True,provider="process",binary=True),bounds)
    def report(self):
        values=[e["processing_units_reported"] for e in self.events if e["processing_units_reported"] is not None]
        return {"http_requests_attempted":self.requests,"request_budget":self.max_requests,"processing_units_observed":sum(values) if values else None,"pu_reported_responses":len(values),"account_monthly_remaining":None,"events":self.events}

class CandidateStore:
    def __init__(self,path):
        path=Path(path).resolve()
        # Explicit separate filename prevents accidental canonical DB writes.
        if path.name!="copernicus_candidates.sqlite": raise ValueError("Use independent copernicus_candidates.sqlite")
        path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS candidates (
            candidate_key TEXT PRIMARY KEY, territory TEXT NOT NULL, parcel TEXT NOT NULL,
            master_sha TEXT NOT NULL, geometry_sha TEXT NOT NULL, indicator TEXT NOT NULL,
            day TEXT NOT NULL, provider TEXT NOT NULL, method TEXT NOT NULL,
            status TEXT NOT NULL, result_json TEXT, recorded_utc TEXT NOT NULL,
            CHECK(status IN ('candidate','no_valid_pixels','missing_interval'))
        )""")
        self.db.commit()
    def key(self,territory,parcel,master_sha,geometry_sha,name,day,provider):
        return digest([VERSION if name in CORE else CATALOG_VERSION+":"+digest(INDICES[name]),territory,parcel,master_sha,geometry_sha,name,day.isoformat(),provider])
    def exists(self,*args):
        return bool(self.db.execute("SELECT 1 FROM candidates WHERE candidate_key=? AND status='candidate'",(self.key(*args),)).fetchone())
    def get(self,territory,parcel,master_sha,geometry_sha,name,day,provider):
        row=self.db.execute("SELECT result_json FROM candidates WHERE candidate_key=? AND status='candidate'",(self.key(territory,parcel,master_sha,geometry_sha,name,day,provider),)).fetchone()
        return json.loads(row[0]) if row else None
    def put(self,territory,parcel,master_sha,geometry_sha,name,day,provider,stats):
        status="missing_interval" if stats is None else ("candidate" if stats["valid_count"] else "no_valid_pixels")
        key=self.key(territory,parcel,master_sha,geometry_sha,name,day,provider)
        # Only replace a prior missing/no-data result; never overwrite an existing measured candidate.
        with self.db:
            self.db.execute("""INSERT INTO candidates VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(candidate_key) DO UPDATE SET status=excluded.status,result_json=excluded.result_json,
            recorded_utc=excluded.recorded_utc WHERE candidates.status!='candidate'""",
            (key,territory,parcel,master_sha,geometry_sha,name,day.isoformat(),provider,VERSION if name in CORE else CATALOG_VERSION,status,
             canonical(stats) if stats is not None else None,dt.datetime.now(dt.timezone.utc).isoformat()))
        return status

def odata_inventory(client,geometry,start,end):
    from shapely.geometry import shape
    g=shape(geometry)
    if not g.is_valid or g.geom_type not in ("Polygon","MultiPolygon"): raise ValueError("Invalid polygon")
    query={"$filter":f"Collection/Name eq 'SENTINEL-2' and contains(Name,'MSIL2A') and ContentDate/Start ge {day_utc(start)} and ContentDate/Start lt {day_utc(end)} and OData.CSC.Intersects(area=geography'SRID=4326;{g.wkt}')","$select":"Id,Name,S3Path,ContentDate","$top":100}
    url=ODATA+"?"+urllib.parse.urlencode(query)
    ids={}
    visited=set()
    while url:
        if url in visited or not url.startswith(ODATA+"?"): raise ProviderError("unsafe_or_repeated_catalog_page")
        visited.add(url)
        body=client.call(url,provider="odata")
        for row in body["value"]: ids[row["Id"]]={k:row.get(k) for k in ("Id","Name","S3Path","ContentDate")}
        url=body.get("@odata.nextLink")
    return list(ids.values())

def complete_months(folder, territory, master_sha):
    path=Path(folder)/(territory+".json")
    if not path.exists(): return set()
    data=json.loads(path.read_text(encoding="utf-8"))
    if data.get("geometry_sha256")!=master_sha: return set()
    return {m["month"] for m in data.get("monthly",[]) if m.get("status")=="complete"}

def plan_groups(days, names, missing):
    """Group equal pending indicator sets by resolution and contiguous days."""
    groups=[]
    for res in sorted({SPECS[n][0] for n in names}):
        active=None
        for day in days:
            wanted=tuple(n for n in names if SPECS[n][0]==res and (day,n) in missing)
            if not wanted: active=None;continue
            if active and active["names"]==wanted and active["end"]==day:
                active["end"]=day+dt.timedelta(days=1)
            else:
                active={"res":res,"names":wanted,"start":day,"end":day+dt.timedelta(days=1)}
                groups.append(active)
    return groups

def run_grouped(client,store,territory,features,master_sha,start,end,names,provider,project,completed):
    counts={"candidate":0,"no_valid_pixels":0,"missing_interval":0,"cached":0,"native_month_complete":0}
    failures=[];stop=False;planned=0;baseline=0
    order=("statistical","process") if provider=="auto" else ("statistical",)
    raw_names=[n for n in names if n!="NDBI"]
    days=list(date_range(start,end))
    def blocked(exc):
        return exc.code in ("request_budget_exhausted","missing_cdse_credentials") or exc.status in (401,403,429)
    for feature in features:
        args=(territory,str(feature["id"]),master_sha,digest(feature["geometry"]))
        missing=set();derived="NDBI" in names
        for day in days:
            for n in raw_names:
                if day.isoformat()[:7] in completed: counts["native_month_complete"]+=1;continue
                if any(store.exists(*args,n,day,p) for p in order):counts["cached"]+=1
                else:missing.add((day,n))
        groups=plan_groups(days,raw_names,missing)
        planned+=len(groups)
        # Previous method sent one request per index/contiguous missing interval.
        baseline+=sum(len(plan_groups(days,[n],missing)) for n in raw_names)
        bounds_cache={}
        for item in groups:
            ns,first,last,res=item["names"],item["start"],item["end"],item["res"]
            if res not in bounds_cache:bounds_cache[res]=project(feature["geometry"],res)
            bounds=bounds_cache[res]
            try:
                measured=client.statistical_group(bounds,first,last,ns)
                for day in date_range(first,last):
                    for n in ns:
                        counts[store.put(*args,n,day,"statistical",measured.get(day,{}).get(n))]+=1
                continue
            except ProviderError as exc:
                failures.append({"provider":"statistical","parcel":args[1],"indicators":list(ns),"start":str(first),"end":str(last),"error":exc.code,"status":exc.status})
                if blocked(exc): stop=True;break
                if provider!="auto" or (exc.status not in (500,502,503,504) and exc.code!="transport_error"):continue
            for day in date_range(first,last):
                for n in ns:
                    try:counts[store.put(*args,n,day,"process",client.process(bounds,day,n))]+=1
                    except ProviderError as exc:
                        failures.append({"provider":"process","parcel":args[1],"indicator":n,"day":str(day),"error":exc.code,"status":exc.status})
                        if blocked(exc):stop=True;break
                if stop:break
            if stop:break
        if stop:break
        if derived:
            for day in days:
                if day.isoformat()[:7] in completed:counts["native_month_complete"]+=1;continue
                for route in order:
                    if store.exists(*args,"NDBI",day,route):counts["cached"]+=1;break
                    base=store.get(*args,"NDMI",day,route)
                    if base:
                        v={**base,"mean":-base["mean"],"min":-base["max"],"max":-base["min"]}
                        counts[store.put(*args,"NDBI",day,route,v)]+=1;break
                else:failures.append({"provider":"derived","parcel":args[1],"indicator":"NDBI","day":str(day),"error":"ndmi_candidate_missing","status":None})
    return {"counts":counts,"failures":failures,"stopped_early":stop,"canonical_native_writes":0,"native_equivalence":"not_established",
            "grouped_statistical_requests_planned":planned,"previous_per_index_requests_planned":baseline,
            "planned_statistical_request_reduction":baseline-planned,**client.report()}

def run_candidates(client,store,territory,features,master_sha,start,end,names,provider,project=projected,completed=()):
    if provider in ("auto","statistical") and hasattr(client,"statistical_group"):
        return run_grouped(client,store,territory,features,master_sha,start,end,names,provider,project,completed)
    counts={"candidate":0,"no_valid_pixels":0,"missing_interval":0,"cached":0,"native_month_complete":0}
    failures=[]
    stop=False
    for f in features:
        if stop: break
        parcel=str(f["id"]); gh=digest(f["geometry"])
        for name in names:
            if name=="NDBI":
                order=("statistical","process") if provider=="auto" else (provider,)
                for d in date_range(start,end):
                    if d.isoformat()[:7] in completed: counts["native_month_complete"]+=1;continue
                    args=(territory,parcel,master_sha,gh)
                    for route in order:
                        if store.exists(*args,name,d,route): counts["cached"]+=1;break
                        base=store.get(*args,"NDMI",d,route)
                        if base:
                            inverse={**base,"mean":-base["mean"],"min":-base["max"],"max":-base["min"]}
                            counts[store.put(*args,name,d,route,inverse)]+=1;break
                    else: failures.append({"provider":"derived","parcel":parcel,"indicator":name,"day":str(d),"error":"ndmi_candidate_missing","status":None})
                continue
            bounds=project(f["geometry"],SPECS[name][0])
            days=list(date_range(start,end))
            order=("statistical","process") if provider=="auto" else (provider,)
            pending=[]
            for d in days:
                if d.isoformat()[:7] in completed: counts["native_month_complete"]+=1;continue
                if any(store.exists(territory,parcel,master_sha,gh,name,d,p) for p in order): counts["cached"]+=1
                else: pending.append(d)
            if not pending: continue
            args=(territory,parcel,master_sha,gh,name)
            # Split cached gaps: no paid requests for already measured dates.
            groups=[]
            for d in pending:
                if not groups or d!=groups[-1][-1]+dt.timedelta(days=1): groups.append([])
                groups[-1].append(d)
            for group in groups:
                if stop: break
                if "statistical" in order:
                    try:
                        measured=client.statistical(bounds,group[0],group[-1]+dt.timedelta(days=1),name)
                        for d in group:
                            status=store.put(*args,d,"statistical",measured.get(d))
                            counts[status]+=1
                        # A successful API result with no pixels is not an outage; avoid pointless double charge.
                        continue
                    except ProviderError as exc:
                        failures.append({"provider":"statistical","parcel":parcel,"indicator":name,"start":str(group[0]),"end":str(group[-1]),"error":exc.code,"status":exc.status})
                        # Both SH endpoints share quota/account; 429 and authentication failures must not cascade.
                        if exc.code in ("request_budget_exhausted","missing_cdse_credentials") or exc.status in (401,403,429):
                            stop=True;break
                        if provider!="auto" or (exc.status not in (500,502,503,504) and exc.code!="transport_error"): continue
                if "process" in order:
                    for d in group:
                        try: counts[store.put(*args,d,"process",client.process(bounds,d,name))]+=1
                        except ProviderError as exc:
                            failures.append({"provider":"process","parcel":parcel,"indicator":name,"day":str(d),"error":exc.code,"status":exc.status})
                            if exc.code in ("request_budget_exhausted","missing_cdse_credentials") or exc.status in (401,403,429):
                                stop=True;break
            if stop: break
    return {"counts":counts,"failures":failures,"stopped_early":stop,"canonical_native_writes":0,"native_equivalence":"not_established",**client.report()}

def main():
    from master_aoi import parcel_collection
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--territory",required=True)
    p.add_argument("--parcel",action="append",help="Optional explicit master parcel ID; default all")
    p.add_argument("--start",required=True,type=dt.date.fromisoformat)
    p.add_argument("--end",required=True,type=dt.date.fromisoformat,help="Exclusive end date")
    p.add_argument("--indicator",action="append",choices=sorted(set(SPECS)|set(ALIASES)|{"all"}),help="Opt-in index or all; default six core indices")
    p.add_argument("--provider",choices=("auto","statistical","process","odata"),default="auto")
    p.add_argument("--max-requests",type=int,required=True,help="Explicit caller HTTP request budget, including authentication")
    p.add_argument("--db",default="validation/copernicus_candidates.sqlite")
    p.add_argument("--report",default="validation/copernicus_report.json")
    p.add_argument("--history",default=str(Path(__file__).resolve().parents[1]/"data/history"))
    p.add_argument("--compare",action="store_true",help="Explicit comparison even for already complete native months")
    p.add_argument("--live",action="store_true",help="Explicitly authorize network/credit usage; otherwise only plan")
    a=p.parse_args()
    if a.start>=a.end or a.max_requests<=0 or a.end>dt.datetime.now(dt.timezone.utc).date(): p.error("Invalid date range or request allowance")
    fc=parcel_collection(a.territory); features=fc["features"]; names=list(SPECS) if a.indicator and "all" in a.indicator else list(dict.fromkeys(resolve(n) for n in (a.indicator or CORE)))
    if "NDBI" in names:
        names=[n for n in names if n not in ("NDMI","NDBI")]+["NDMI","NDBI"]
    if a.parcel:
        if set(a.parcel)-{str(f["id"]) for f in features}: p.error("Unknown parcel ID")
        features=[f for f in features if str(f["id"]) in a.parcel]
    if not features or len({str(f["id"]) for f in features})!=len(features): p.error("Empty or duplicate master parcel IDs")
    metadata={"territory":a.territory,"geometry_sha256":fc["metadata"]["geometry_sha256"],"parcels":len(features),"indicators":names,"catalog_version":CATALOG_VERSION,"start":str(a.start),"exclusive_end":str(a.end),"mode":a.provider,"live":a.live}
    if not a.live:
        print(canonical({**metadata,"planned_parcel_indicator_pairs":len(features)*len(names),"request_budget":a.max_requests,"requests":0,"canonical_native_writes":0}));return
    client=Client(a.max_requests)
    if a.provider=="odata":
        from shapely.ops import unary_union
        from shapely.geometry import mapping,shape
        try:
            items=odata_inventory(client,mapping(unary_union([shape(f["geometry"]) for f in features])),a.start,a.end)
            report={**metadata,"inventory":items,"product_count":len(items),"measurements":0,**client.report()}
        except ProviderError as exc: report={**metadata,"failures":[{"error":exc.code,"status":exc.status}],**client.report()}
    else:
        completed=set() if a.compare else complete_months(a.history,a.territory,fc["metadata"]["geometry_sha256"])
        report={**metadata,**run_candidates(client,CandidateStore(a.db),a.territory,features,fc["metadata"]["geometry_sha256"],a.start,a.end,names,a.provider,completed=completed)}
    path=Path(a.report);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2,allow_nan=False))
    print(canonical({k:v for k,v in report.items() if k not in ("inventory","events")}))
    if report.get("failures"): sys.exit(2)

if __name__=="__main__": main()
