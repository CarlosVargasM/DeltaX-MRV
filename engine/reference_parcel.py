"""Parcels of the master and a clear scene for the spectral checks.

The checks do not carry a sample of their own: TERRITORY, PARCEL and SCENE choose the case, and
without them the first cooperative and the clearest scene of the last twelve months are used.
"""
import math,os
from datetime import date,timedelta
import requests
from shapely.geometry import mapping,shape
from master_aoi import parcel_collection
from sentinel_ndvi import STAC,COLLECTION

def clear_scene(geometry,start=None,end=None,limit=100):
    """Least cloudy scene that contains the whole geometry; its footprint must cover it."""
    end=end or date.today();start=start or end-timedelta(days=365)
    r=requests.post(STAC,json={"collections":[COLLECTION],"intersects":mapping(geometry),"datetime":f"{start}T00:00:00Z/{end}T23:59:59Z","limit":limit,"query":{"eo:cloud_cover":{"lt":60}}},timeout=60);r.raise_for_status()
    items=[i for i in r.json()["features"] if shape(i["geometry"]).buffer(0).covers(geometry)]
    if not items:raise ValueError("No scene covers the selected parcel")
    best=min(items,key=lambda i:(i["properties"]["eo:cloud_cover"],i["id"]))
    return best["id"],best["properties"]["datetime"]

def reference_parcels(territory=None,parcel=None,scene=None,every=False):
    """Features with the scene to read. Nearby parcels share the scene."""
    env=os.environ.get;fs=parcel_collection(territory or env("TERRITORY") or None)["features"]
    parcel=parcel or env("PARCEL");scene=scene or env("SCENE")
    if parcel:fs=[f for f in fs if str(f["id"])==parcel]
    if not fs:raise ValueError("Parcel not found in the master: "+str(parcel))
    found={};out=[]
    for f in fs if every else fs[:1]:
        g=shape(f["geometry"]);c=g.representative_point();key=(math.floor(c.x/.04),math.floor(c.y/.04))
        if key not in found:found[key]=(scene,None) if scene else clear_scene(g)
        sid,day=found[key];out.append({**f,"properties":{**f["properties"],"NDMI_scene":sid,"NDVI_scene":sid,"NDVI_date":day}})
    return out
