"""Quality control of the Sentinel-2 EVI: flags pixels, never changes, limits or removes a value.

Criteria are read from SQL (026_evi_quality.sql). Flags with effect "invalid" keep the pixel out of
the derived indicators (monthly means, absorption); "review" only marks it. SCL, which the index
already applies, leaves almost no pixel with a cloud probability of 20 % or more (209 of 80 million
measured), so that layer adds nothing. What is left is haze, thin cloud and bright surfaces, where
the blue correction of the EVI stops working.
"""
import numpy as np
from parameters import load

ROWS={r["code"]:r for r in load()["evi_quality_parameters"]}
VERSION="EVQ "+"/".join(sorted({r["version"] for r in ROWS.values()}))
FLAGS={"haze_or_bright":1,"unstable_divisor":2,"outside_reference":4}
if set(FLAGS)!={r["flag"] for r in ROWS.values()}:raise ValueError("Unexpected EVI quality registry")
INVALID=sum(bit for name,bit in FLAGS.items() if any(r["flag"]==name and r["effect"]=="invalid" for r in ROWS.values()))

def flags(bands,pixels):
    """Flags of every measured pixel of an EVI array; 0 where there is no value."""
    value={k:r["value"] for k,r in ROWS.items()}
    red,nir,blue=(np.asarray(bands[k],float) for k in ("red","nir","blue"));measured=np.isfinite(pixels)
    with np.errstate(invalid="ignore"):
        out=((blue-value["EVQ-01"]*red-value["EVQ-02"]>0)*FLAGS["haze_or_bright"]
            +(nir+6*red-7.5*blue+1<value["EVQ-03"])*FLAGS["unstable_divisor"]
            +((pixels<value["EVQ-04"])|(pixels>value["EVQ-05"]))*FLAGS["outside_reference"])
    return np.where(measured,out,0).astype(np.uint8)

def summary(values,marks,total,suspect=False):
    """Controlled statistics of a unit, next to the original ones, with the same coverage screen."""
    from hexagon_indices import summarize
    values=np.asarray(values,float);keep=(marks&INVALID)==0
    return {**summarize(int(total),int(keep.sum()),float(values[keep].sum()),suspect=suspect),
        "flagged_pixels":{name:int(((marks&bit)>0).sum()) for name,bit in FLAGS.items()},"criteria":VERSION}

def controlled(indicator,record):
    """What a derived calculation must read: the controlled EVI when the observation has it."""
    return record.get("evi_quality",record) if indicator=="EVI" else record
