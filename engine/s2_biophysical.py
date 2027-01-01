"""Canopy chlorophyll (CCC) and water (CWC) content with the Sentinel-2 biophysical processor of ESA SNAP.

Same neural networks, normalisation, definition domain and output rules as BiophysicalAlgo.java, checked
against the test cases that SNAP publishes. SNAP labels the units inconsistently; the ranges of the ATBD
(0-600 and 0-0.55) correspond to ug/cm2 and g/cm2, which are the units stored here.

The angles come from the 5 km grids of the granule metadata: mean of the bands, interpolated to each pixel.
"""
import json
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np

FLAGS={"input_out_of_range":1,"thresholded_to_minimum":2,"thresholded_to_maximum":4,"output_too_low":8,"output_too_high":16}

@lru_cache(1)
def coefficients():
    return json.loads((Path(__file__).parent/"s2_biophysical_coefficients.json").read_text(encoding="utf-8"))

def network(platform,code,inputs):
    """Value and flags of each row of inputs: eight reflectances and three cosines."""
    models=coefficients()["models"]
    if platform not in models:raise ValueError("No official network for "+platform)
    m=models[platform][code];x=np.asarray(inputs,dtype="float64")
    low,high=np.array(m["normalisation"]).T
    y=np.tanh((2*(x-low)/(high-low)-1)@np.array(m["w1"]).T+np.array(m["b1"]))@np.array(m["w2"])+m["b2"]
    a,b=m["denormalisation"];value=.5*(y+1)*(b-a)+a
    flags=np.zeros(len(x),dtype="uint8")
    small,large=np.array(m["domain_minmax"]);bands=x[:,:len(small)]
    outside=((bands<small)|(bands>large)).any(axis=1)
    cells=np.floor(10*(bands-small)/(large-small)+1)
    domain=set(coefficients()["domains"][m["domain_grid"]])
    for i in np.flatnonzero(~outside):
        if "".join(str(int(v)) for v in cells[i]) not in domain:outside[i]=True
    flags[outside]|=FLAGS["input_out_of_range"]
    tolerance,least,most=abs(m["extreme"][0]),m["extreme"][1],m["extreme"][2]
    raw=value.copy()
    for rows,flag,replace in (((raw<least)&(raw>least-tolerance),"thresholded_to_minimum",least),
            ((raw>most)&(raw<most+tolerance),"thresholded_to_maximum",most),
            (raw<least-tolerance,"output_too_low",None),(raw>most+tolerance,"output_too_high",None)):
        flags[rows]|=FLAGS[flag]
        if replace is not None:value[rows]=replace
    return value,flags

def angle_grids(xml):
    """Sun and mean viewing directions as unit components on the 5 km nodes of the tile."""
    if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():raise ValueError("Unexpected XML declaration")
    root=ET.fromstring(xml)
    for e in root.iter():e.tag=e.tag.rsplit("}",1)[-1]
    def grid(node):
        steps={float(node.findtext(k)) for k in ("COL_STEP","ROW_STEP")}
        if steps!={5000.}:raise ValueError("Unexpected angle grid step")
        return np.array([[float(v) for v in r.text.split()] for r in node.iter("VALUES")])
    sun=root.find(".//Sun_Angles_Grid")
    if sun is None:raise ValueError("Sun angles missing")
    bands={}
    for g in root.iter("Viewing_Incidence_Angles_Grids"):
        bands.setdefault(g.get("bandId"),[]).append((grid(g.find("Zenith")),grid(g.find("Azimuth"))))
    if not bands:raise ValueError("Viewing angles missing")
    def mean(stack):
        stack=np.array(stack);n=np.isfinite(stack).sum(axis=0)
        return np.where(n>0,np.nansum(stack,axis=0)/np.maximum(n,1),np.nan)
    zenith=[];east=[];north=[]
    for detectors in bands.values():  # Detectors overlap on some nodes
        zenith.append(mean([z for z,_ in detectors]))
        east.append(mean([np.sin(np.radians(a)) for _,a in detectors]));north.append(mean([np.cos(np.radians(a)) for _,a in detectors]))
    sz,sa=grid(sun.find("Zenith")),np.radians(grid(sun.find("Azimuth")))
    return {"sun_zenith":sz,"sun_east":np.sin(sa),"sun_north":np.cos(sa),"view_zenith":mean(zenith),"view_east":mean(east),"view_north":mean(north)}

def interpolate(grid,x,y):
    """Bilinear value at distances x, y in metres from the upper left corner; unobserved nodes have no weight."""
    c,r=np.asarray(x)/5000,np.asarray(y)/5000
    c0=np.clip(np.floor(c).astype(int),0,grid.shape[1]-2);r0=np.clip(np.floor(r).astype(int),0,grid.shape[0]-2)
    total=np.zeros(len(c));weight=np.zeros(len(c))
    for dr in (0,1):
        for dc in (0,1):
            w=(1-np.abs(r-r0-dr))*(1-np.abs(c-c0-dc));v=grid[r0+dr,c0+dc];good=np.isfinite(v)
            total[good]+=(w*v)[good];weight[good]+=w[good]
    return np.where(weight>1e-9,total/np.maximum(weight,1e-9),np.nan)

def cosines(xml,x,y):
    """The three angular inputs of the network at each pixel."""
    a={k:interpolate(g,x,y) for k,g in angle_grids(xml).items()}
    size=np.hypot(a["sun_east"],a["sun_north"])*np.hypot(a["view_east"],a["view_north"])
    relative=np.divide(a["sun_east"]*a["view_east"]+a["sun_north"]*a["view_north"],size,out=np.full(len(size),np.nan),where=size>0)
    return np.column_stack([np.cos(np.radians(a["view_zenith"])),np.cos(np.radians(a["sun_zenith"])),relative])
