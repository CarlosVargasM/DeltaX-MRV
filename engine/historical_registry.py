"""Immutable acquisition-level observation registry, independent of carbon models."""
import argparse
import gzip
import hashlib
import json
import math
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASELINE_START = "2015-06-01"
PROJECT_START = "2025-06-01"
COUNTRIES = {"SV", "PE", "DO", "PA"}
KINDS = {"measured", "derived", "estimated", "projected"}
REQUIRED = {"country","provider","dataset","product_version","source_id","source_uri",
            "sensor","acquired_at","support","variable","unit","method_version",
            "kind","value","quality","uncertainty"}

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",",":"), ensure_ascii=False, allow_nan=False)

def digest(x):
    return hashlib.sha256(canonical(x).encode("utf-8")).hexdigest()

def utc(value):
    d=datetime.fromisoformat(value.replace("Z","+00:00"))
    if d.tzinfo is None:
        raise ValueError("Acquisition time must include timezone")
    return d.astimezone(timezone.utc).isoformat().replace("+00:00","Z")

def normalize(raw):
    if not isinstance(raw,dict) or not REQUIRED <= raw.keys():
        raise ValueError("Missing required observation fields")
    r=dict(raw)
    if r["country"] not in COUNTRIES or r["kind"] not in KINDS:
        raise ValueError("Unsupported country or observation kind")
    for k in ("provider","dataset","product_version","source_id","source_uri","sensor","variable","unit","method_version"):
        if not isinstance(r[k],str) or not r[k].strip(): raise ValueError(k)
    r["acquired_at"]=utc(r["acquired_at"])
    day=r["acquired_at"][:10]
    if day<BASELINE_START: raise ValueError("Outside agreed historical start")
    r["period"]="baseline" if day<PROJECT_START else "monitoring"
    if not isinstance(r["support"],dict): raise ValueError("Native support required")
    s=r["support"]
    for k in ("id","type","crs"):
        if not isinstance(s.get(k),str) or not s[k].strip(): raise ValueError("support."+k)
    if s["type"] not in ("pixel","footprint","track_segment","polygon","grid_cell","station","territory"):
        raise ValueError("Unknown spatial support")
    if s["type"] in ("pixel","grid_cell") and not all(k in s for k in ("grid_id","row","col","resolution_m")):
        raise ValueError("Native grid reference required")
    if "resolution_m" in s and (not isinstance(s["resolution_m"],(float,int)) or isinstance(s["resolution_m"],bool) or not math.isfinite(s["resolution_m"]) or s["resolution_m"]<=0):
        raise ValueError("Invalid native resolution")
    if not isinstance(r["quality"],dict): raise ValueError("Quality metadata required")
    if r["uncertainty"] is not None and not isinstance(r["uncertainty"],dict): raise ValueError("Uncertainty must be documented or null")
    v=r["value"]
    if v is None:
        if not r["quality"].get("missing_reason"): raise ValueError("Missing observation requires reason")
    elif isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):
        raise ValueError("Value must be a finite number or explicit missing")
    # Preserve negative and zero observations; downstream domain rules are separate.
    key={k:r[k] for k in ("country","provider","dataset","product_version","source_id","sensor","acquired_at","support","variable","unit","method_version","kind")}
    return digest(key),r

def connect(path):
    c=sqlite3.connect(path)
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS observations(
      id TEXT PRIMARY KEY, country TEXT NOT NULL, dataset TEXT NOT NULL,
      sensor TEXT NOT NULL, acquired_at TEXT NOT NULL, period TEXT NOT NULL,
      variable TEXT NOT NULL, payload TEXT NOT NULL, payload_sha256 TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS obs_lookup ON observations(country,variable,acquired_at,sensor);
    """)
    return c

def ingest(c, records):
    inserted=duplicates=0
    with c:
        for raw in records:
            oid,r=normalize(raw)
            p=canonical(r); sha=digest(r)
            old=c.execute("SELECT payload_sha256 FROM observations WHERE id=?",(oid,)).fetchone()
            if old:
                if old[0]!=sha: raise ValueError("Conflicting observation; retain original and use a documented new method or product version: "+oid)
                duplicates+=1
            else:
                c.execute("INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?)",(oid,r["country"],r["dataset"],r["sensor"],r["acquired_at"],r["period"],r["variable"],p,sha))
                inserted+=1
    return {"inserted":inserted,"identical_duplicates":duplicates}

def select(c,country=None,start=None,end=None,variable=None,sensor=None):
    sql="SELECT payload FROM observations WHERE 1=1"; args=[]
    for field,value,op in [("country",country,"="),("acquired_at",start,">="),("acquired_at",end,"<"),("variable",variable,"="),("sensor",sensor,"=")]:
        if value is not None: sql+=f" AND {field}{op}?";args.append(value)
    for p, in c.execute(sql+" ORDER BY acquired_at,id",args): yield json.loads(p)

def main():
    p=argparse.ArgumentParser(); p.add_argument("--db",required=True)
    sub=p.add_subparsers(dest="action",required=True)
    q=sub.add_parser("ingest");q.add_argument("input")
    q=sub.add_parser("export");q.add_argument("output");q.add_argument("--country",choices=sorted(COUNTRIES));q.add_argument("--start");q.add_argument("--end");q.add_argument("--variable");q.add_argument("--sensor")
    a=p.parse_args()
    with connect(a.db) as c:
        if a.action=="ingest":
            opener=gzip.open if a.input.endswith(".gz") else open
            with opener(a.input,"rt",encoding="utf-8") as f:
                print(canonical(ingest(c,(json.loads(line) for line in f if line.strip()))))
        else:
            opener=gzip.open if a.output.endswith(".gz") else open
            with opener(a.output,"xt",encoding="utf-8") as f:
                for r in select(c,a.country,a.start,a.end,a.variable,a.sensor):f.write(canonical(r)+"\n")

if __name__=="__main__":main()
