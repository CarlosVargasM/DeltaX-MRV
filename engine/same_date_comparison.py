"""Exact calendar-date matched spectral comparisons, no carbon conversion."""
import argparse,gzip,json,csv
from pathlib import Path
from collections import defaultdict
from datetime import date
import numpy as np
from hexagon_indices import intersections
NAMES=("NDVI","EVI","SAVI","NDRE","NDMI","NBR")
def main():
 p=argparse.ArgumentParser()
 for k in ("observations","parcels","out-dir"):p.add_argument("--"+k,required=True)
 a=p.parse_args();out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True)
 areas={}
 for f in json.loads(Path(a.parcels).read_text())["features"]:
  parts,_=intersections(f,10)
  for h,v in parts.items():areas[str(f["id"]),h]=v["area_ha"]
 best={};raw=0
 for path in sorted(Path(a.observations).rglob("observations.jsonl.gz")):
  with gzip.open(path,"rt") as f:
   for line in f:
    o=json.loads(line);raw+=1;d=o["datetime"][:10];n=o["indicator"];pid=str(o["parcel_id"])
    for h,v in o["hexagons"].items():
     if (pid,h) not in areas or v["quality"]!="passes_coverage_screen" or v["mean"] is None:continue
     k=(pid,h,n,d);rank=(v["valid_pixels"],v["valid_fraction"] or 0,o["scene"])
     if k not in best or rank>best[k][0]:best[k]=(rank,v["mean"])
 hist=defaultdict(dict)
 for (pid,h,n,d),(_,v) in best.items():hist[pid,h,n,d[5:]][d[:4]]=v
 paired=defaultdict(lambda:defaultdict(list));candidate=defaultdict(set);counts=defaultdict(int)
 with gzip.open(out/"individual-comparisons.csv.gz","wt",newline="") as f:
  w=csv.writer(f);w.writerow(["parcel_id","hex_id","indicator","date","prior_date","current","prior","difference","area_ha"])
  for (pid,h,n,md),ys in sorted(hist.items()):
   for y,v in sorted(ys.items()):
    d=y+"-"+md;m=d[:7]
    if not "2025-09"<=m<="2026-10":continue
    k=(pid,h);candidate[m,n].add(k);counts[m,n]+=1
    prev=[(yy,z) for yy,z in ys.items() if yy<y]
    if not prev:continue
    for yy,z in sorted(prev):w.writerow([pid,h,n,d,yy+"-"+md,v,z,v-z,areas[k]])
    paired[m,n][k].append((v,float(np.mean([z for yy,z in prev])),len(prev)))
 rows=[]
 with (out/"monthly-hex.csv").open("w",newline="") as f:
  w=csv.writer(f);w.writerow(["month","indicator","parcel_id","hex_id","area_ha","matched_dates","prior_pairs","current_mean","prior_mean","difference"])
  for m,n in sorted(candidate):
   g=paired[m,n];ha=sum(areas[k] for k in g);cur=ref=0.;pos=neg=0.
   for k,vs in sorted(g.items()):
    v,z=np.mean(np.array(vs)[:,:2],axis=0);ar=areas[k];cur+=ar*v;ref+=ar*z
    pos+=ar*(v>z);neg+=ar*(v<z)
    w.writerow([m,n,*k,ar,len(vs),sum(r[2] for r in vs),v,z,v-z])
   rows.append({"month":m,"indicator":n,"observed_units":len(candidate[m,n]),"observed_dates_units":counts[m,n],"matched_units":len(g),"matched_parcels":len({k[0] for k in g}),"matched_area_ha":ha,"matched_unit_dates":sum(len(v) for v in g.values()),"prior_pairs":sum(r[2] for v in g.values() for r in v),"current":cur/ha if ha else None,"prior":ref/ha if ha else None,"delta":(cur-ref)/ha if ha else None,"positive_area_pct":100*pos/ha if ha else None,"negative_area_pct":100*neg/ha if ha else None})
 (out/"summary.json").write_text(json.dumps({"raw_records":raw,"area_ha":sum(areas.values()),"rows":rows,"method":"Exact MM-DD only; native hex observations, independent per indicator, previous years only; equal dates within hex then area weighted. No missing-date substitution, no carbon inference."},allow_nan=False))
 for m in sorted({r["month"] for r in rows}):
  print(json.dumps({"month":m,"indicators":{r["indicator"]:{k:v for k,v in r.items() if k not in ("month","indicator")} for r in rows if r["month"]==m}},allow_nan=False),flush=True)
if __name__=="__main__":main()
