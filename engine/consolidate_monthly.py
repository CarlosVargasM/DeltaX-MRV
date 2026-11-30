"""Consolidate monthly H3/parcel observations without silently filling missing data."""
import argparse,csv,json
from pathlib import Path
from collections import defaultdict
from sentinel_indices import SPECS
from hexagon_indices import area
from shapely.geometry import shape
from shapely.ops import unary_union

MONTHS=[f"{y}-{m:02d}" for y in range(2021,2027) for m in range(1,13) if "2021-11"<=f"{y}-{m:02d}"<="2026-10"]
def main():
    p=argparse.ArgumentParser();p.add_argument("--reports",required=True);p.add_argument("--parcels",required=True);p.add_argument("--out-dir",required=True);a=p.parse_args()
    fs=json.loads(Path(a.parcels).read_text())["features"];ids={str(f["id"]) for f in fs};area_ha=area(unary_union([shape(f["geometry"]) for f in fs]))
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
                totals[n]=row;w.writerow(row)
            summary.append({"month":month,"status":status,"totals":totals})
            if reports:(out/(month+".json")).write_text(json.dumps({"month":month,"status":status,"parcels":parcels,"hexagons":hexes,"errors":errors,"totals":totals},allow_nan=False))
    complete=sum(x["status"]=="complete" for x in summary)
    result={"expected_months":len(MONTHS),"complete_months":complete,"expected_parcels":len(ids),"area_ha":area_ha,"monthly":summary,"note":"Dimensionless spectral indices averaged by accepted parcel area, never summed as CO2. Missing months and uncovered parcels not extrapolated."}
    (out/"history-summary.json").write_text(json.dumps(result,allow_nan=False))
    print(json.dumps({"expected_months":len(MONTHS),"complete_months":complete,"parcels":len(ids),"area_ha":area_ha,"month_status":{x["month"]:x["status"] for x in summary}}))
    if complete!=len(MONTHS):raise SystemExit("History incomplete; partial artifact retained")
if __name__=="__main__":main()
