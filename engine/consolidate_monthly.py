"""Consolidate monthly H3/parcel observations without silently filling missing data."""
import argparse,csv,hashlib,json
from datetime import date
from pathlib import Path
from collections import defaultdict
from sentinel_indices import SPECS
from hexagon_indices import area
from month_period import months
from shapely.geometry import shape
from shapely.ops import unary_union

INCOMPLETE=75  # What was complete is published; some requested month is still missing

def compact(archive,territory,reports,sha):
    """What the page reads: every monthly total and the H3 cells of the last complete month."""
    last=next((m["month"] for m in reversed(archive["monthly"]) if m["status"]=="complete"),None);cells=defaultdict(list)
    value=lambda v:[None if v["mean"] is None else round(v["mean"],4),v["accepted_days"]]
    original=lambda r:{"evi_original":value(r["indices"]["EVI"]["original"])} if "original" in r["indices"].get("EVI",{}) else {}
    for x in reports.get(last,[]):
        for r in x["hexagons"]:
            cells[r["h3_id"]].append({"parcel_id":r["parcel_id"],"area_ha":round(r["area_ha"],5),"indices":{n:[None if v["mean"] is None else round(v["mean"],4),v["accepted_days"]] for n,v in r["indices"].items()},**original(r)})
    parcels={r["parcel_id"]:{n:value(v) for n,v in r["indices"].items()} for x in reports.get(last,[]) for r in x["parcels"]}
    keep=("accepted_parcels","reported_parcels","accepted_area_ha","area_coverage_fraction","area_weighted_mean","unique_scenes")
    trim=lambda v:round(v,5) if isinstance(v,float) else v
    return {"schema":"deltax.monthly-history/1","territory":territory,"geometry_sha256":sha,"calculated_at":date.today().isoformat(),
        "source":"Sentinel-2 L2A Collection 1, Earth Search","kind":"satellite_observation",
        **{k:archive[k] for k in ("expected_months","complete_months","expected_parcels","area_ha","note")},
        "monthly":[{"month":m["month"],"status":m["status"],"totals":{n:{k:trim(t[k]) for k in keep}|({"original":{k:trim(v) for k,v in t["original"].items()}} if "original" in t else {}) for n,t in m["totals"].items()}} for m in archive["monthly"]],
        "cells_month":last,"parcels":dict(sorted(parcels.items())),"parcels_evi_original":{r["parcel_id"]:o["evi_original"] for x in reports.get(last,[]) for r in x["parcels"] if (o:=original(r))},"cells":dict(sorted(cells.items()))}
def merge(old,new):
    """Published months are kept; a month is replaced only by a complete one."""
    if old.get("geometry_sha256")!=new["geometry_sha256"]:old={}
    rows={m["month"]:m for m in old.get("monthly",[])}
    for m in new["monthly"]:
        if m["status"]=="complete" or m["month"] not in rows:rows[m["month"]]=m
    new["monthly"]=[rows[k] for k in sorted(rows)]
    if (old.get("cells_month") or "")>(new["cells_month"] or ""):new.update({k:old.get(k,{}) for k in ("cells_month","cells","parcels","parcels_evi_original")})
    new.update(expected_months=len(rows),complete_months=sum(m["status"]=="complete" for m in rows.values()))
    return new

def main():
    p=argparse.ArgumentParser();p.add_argument("--reports",required=True);p.add_argument("--parcels",required=True);p.add_argument("--out-dir",required=True)
    p.add_argument("--start");p.add_argument("--end");p.add_argument("--publish",type=Path,help="Folder of the published histories");a=p.parse_args();MONTHS=months(a.start,a.end)
    collection=json.loads(Path(a.parcels).read_text());fs=collection["features"];ids={str(f["id"]) for f in fs};area_ha=area(unary_union([shape(f["geometry"]) for f in fs]))
    if abs(sum(area(shape(f["geometry"])) for f in fs)-area_ha)>1e-5:raise ValueError("Overlapping parcels: regional totals require reconciliation")
    by_month=defaultdict(list)
    for f in Path(a.reports).rglob("month.json"):
        x=json.loads(f.read_text());by_month[x["summary"]["month"]].append(x)
    out=Path(a.out_dir);out.mkdir(parents=True,exist_ok=True);summary=[]
    with (out/"monthly-total.csv").open("w",newline="") as stream:
        fields=["month","status","indicator","expected_parcels","reported_parcels","accepted_parcels","area_ha","accepted_area_ha","area_coverage_fraction","area_weighted_mean","accepted_parcel_days","unique_scenes","scene_indicator_records","errors"]
        w=csv.DictWriter(stream,fieldnames=fields);w.writeheader()
        for month in MONTHS:
            reports=by_month[month];parcels=[r for x in reports for r in x["parcels"]];hexes=[r for x in reports for r in x["hexagons"]]
            seen=[r["parcel_id"] for r in parcels]
            if len(set(seen))!=len(seen) or not set(seen)<=ids:raise ValueError("Invalid parcel membership")
            errors=[e for x in reports for e in x["summary"]["errors"]]
            scenes=set(s for x in reports for s in x["summary"]["unique_scenes"])
            records=sum(x["summary"]["scene_indicator_records"] for x in reports)
            status="complete" if set(seen)==ids and not errors and records else "incomplete" if reports else "not_processed"
            totals={}
            for n in SPECS:
                accepted=[r for r in parcels if r["indices"][n]["mean"] is not None]
                ha=sum(r["area_ha"] for r in accepted)
                row={"month":month,"status":status,"indicator":n,"expected_parcels":len(ids),"reported_parcels":len(seen),"accepted_parcels":len(accepted),"area_ha":area_ha,"accepted_area_ha":ha,"area_coverage_fraction":ha/area_ha,"area_weighted_mean":sum(r["area_ha"]*r["indices"][n]["mean"] for r in accepted)/ha if ha else None,"accepted_parcel_days":sum(r["indices"][n]["accepted_days"] for r in accepted),"unique_scenes":len(scenes),"scene_indicator_records":records,"errors":len(errors)}
                w.writerow(row);totals[n]=row
                before=[(r["area_ha"],r["indices"][n]["original"]["mean"]) for r in parcels if r["indices"][n].get("original",{}).get("mean") is not None]
                if n=="EVI" and any("original" in r["indices"][n] for r in parcels):
                    was=sum(w_ for w_,_ in before);row["original"]={"accepted_parcels":len(before),"accepted_area_ha":was,"area_coverage_fraction":was/area_ha,"area_weighted_mean":sum(w_*v for w_,v in before)/was if was else None}
            summary.append({"month":month,"status":status,"totals":totals})
            if reports:(out/(month+".json")).write_text(json.dumps({"month":month,"status":status,"parcels":parcels,"hexagons":hexes,"errors":errors,"totals":totals},allow_nan=False))
    complete=sum(x["status"]=="complete" for x in summary)
    result={"expected_months":len(MONTHS),"complete_months":complete,"expected_parcels":len(ids),"area_ha":area_ha,"monthly":summary,"note":"Dimensionless spectral indices averaged by accepted parcel area, never summed as CO2. Missing months and uncovered parcels not extrapolated."}
    (out/"history-summary.json").write_text(json.dumps(result,allow_nan=False))
    print(json.dumps({"expected_months":len(MONTHS),"complete_months":complete,"parcels":len(ids),"area_ha":area_ha,"month_status":{x["month"]:x["status"] for x in summary}}))
    if a.publish and complete:
        a.publish.mkdir(parents=True,exist_ok=True);ident=collection["metadata"]["territory"];path=a.publish/(ident+".json")
        old=json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        path.write_text(json.dumps(merge(old,compact(result,ident,by_month,collection["metadata"]["geometry_sha256"])),allow_nan=False,separators=(",",":"))+"\n",encoding="utf-8")
        (a.publish/"index.json").write_text(json.dumps(sorted(p.stem for p in a.publish.glob("*.json") if p.stem!="index"))+"\n",encoding="utf-8")
    if complete!=len(MONTHS):
        print("History incomplete; partial artifact retained");raise SystemExit(INCOMPLETE)
if __name__=="__main__":main()
