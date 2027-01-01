"""Biomass measured by the GEDI laser inside every territory of the master (NASA GEDI L4A version 2.1).

Version 3 is not used: NASA reported on 25-09-2026 that its predictions for the broadleaf forests of the
South American region, which includes Central America, are wrong and must not be used, and that version 2 is
not affected (https://forum.earthdata.nasa.gov/viewtopic.php?t=8261). Leaving those strata out would keep
only grass and shrub and give a biomass that is far too low.

Each NASA file is read once for all the territories that it may cross and then deleted; only the
footprints that pass the quality rules of config are kept, as numbers. The identifiers of the files
already read are stored, so the next run only downloads new ones. When the geometry of a territory
changes, that territory starts again.

A footprint is a circle of about 25 m. The mean of the footprints describes the points that the laser
crossed; it is not an inventory of the whole territory and it is not an annual capture.
"""
import argparse,json,os,shutil,statistics,tempfile
from datetime import datetime,timezone
from pathlib import Path
from shapely.geometry import mapping
from shapely.ops import unary_union
from master_aoi import ROOT,geometry_sha256,territory_polygons

PRODUCT="GEDI_L4A_V2_1"
NAME="NASA GEDI L4A version 2.1"
HOSTS=(".nasa.gov",".ornl.gov",".nsidc.org")
FIRST="2019-04-01"
FIELDS={"date":lambda r:r["acquisition_datetime"][:10],"lon":lambda r:round(r["lon"],6),"lat":lambda r:round(r["lat"],6),
    "biomass_t_ha":lambda r:round(r["agbd_Mg_ha"],2),"se_t_ha":lambda r:round(r["prediction_se_Mg_ha"],2),"beam":lambda r:r["beam"],"shot":lambda r:r["shot_number"]}

def summary(rows):
    """Statistics of the footprints; passes are the independent days, always fewer than the footprints."""
    if not rows:return {"status":"no_footprints","footprints_count":0}
    values=[r[3] for r in rows];dates=sorted({r[0] for r in rows})
    return {"status":"measured","footprints_count":len(rows),"passes":len(dates),"first_date":dates[0],"last_date":dates[-1],
        "biomass_t_ha":round(statistics.mean(values),1),"median_t_ha":round(statistics.median(values),1),
        "sd_t_ha":round(statistics.stdev(values),1) if len(values)>1 else None,"mean_model_se_t_ha":round(statistics.mean(r[4] for r in rows),1)}

def pending(territories,previous,find):
    """Granules still unread, with the territories each one may cross."""
    kept,work={},{}
    for ident,(aoi,sha) in territories.items():
        old=previous.get(ident)
        if not old or old["geometry_sha256"]!=sha:old={"geometry_sha256":sha,"granules_read":[],"footprints":[]}
        kept[ident]={k:old[k] for k in ("geometry_sha256","granules_read","footprints")}
        for granule in find(aoi):
            if granule["id"] not in old["granules_read"]:work.setdefault(granule["id"],(granule,[]))[1].append(ident)
    return kept,work

def run(territories,previous,find,download,extract,batch=8):
    kept,work=pending(territories,previous,find);jobs=list(work.values());failed={}
    for start in range(0,len(jobs),batch):
        part={g["id"]:ids for g,ids in jobs[start:start+batch]};folder=tempfile.mkdtemp()
        try:
            for granule,files,error in download([g for g,_ in jobs[start:start+batch]],folder,HOSTS):
                try:
                    if error is not None:raise error
                    found={i:[[f(r) for f in FIELDS.values()] for file in files for r in extract(file,mapping(territories[i][0]),version=2)["footprints"]] for i in part[granule["id"]]}
                except Exception as exc:
                    failed[granule["id"]]=type(exc).__name__;continue
                for ident,rows in found.items():
                    known={(r[5],r[6]) for r in kept[ident]["footprints"]}
                    kept[ident]["footprints"]+=[r for r in rows if (r[5],r[6]) not in known];kept[ident]["granules_read"].append(granule["id"])
        finally:shutil.rmtree(folder,ignore_errors=True)
        print(min(start+batch,len(jobs)),"/",len(jobs),"failed",len(failed),flush=True)
    for record in kept.values():
        record["footprints"].sort();record["granules_read"].sort();record.update(summary(record["footprints"]))
    return kept,failed,len(jobs)

def main():
    import earthaccess
    from gedi_l4a import extract
    from lidar import discover
    from lidar_storage import download_originals
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--territory",nargs="+",default=["all"]);p.add_argument("--start",default=FIRST);p.add_argument("--end",default=datetime.now(timezone.utc).strftime("%Y-%m-%d"));p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if os.environ.get("EARTHDATA_TOKEN"):os.environ.pop("EARTHDATA_USERNAME",None);os.environ.pop("EARTHDATA_PASSWORD",None)
    if not earthaccess.login(strategy="environment",persist=False).authenticated:raise SystemExit("NASA Earthdata did not accept the credentials")
    master=json.loads((ROOT/"engine/DeltaX-Master-Geometries.json").read_text(encoding="utf-8"))
    ids=[r["id"] for r in json.loads((ROOT/"engine/DeltaX-Master-Cooperatives.json").read_text(encoding="utf-8"))] if a.territory==["all"] else a.territory
    territories={i:(unary_union(territory_polygons(i)[1]),geometry_sha256(i,master)) for i in ids}
    result=json.loads(a.out.read_text(encoding="utf-8")) if a.out.exists() else {"territories":{}}
    if result.get("product")!=NAME:result={"territories":{}}  # another version of the product is never mixed
    done,failed,total=run(territories,result["territories"],lambda aoi:discover(mapping(aoi),a.start,a.end,PRODUCT)["granules"],download_originals,extract)
    result={"schema":"deltax.gedi-biomass/1","product":NAME,"doi":"https://doi.org/10.3334/ORNLDAAC/2056","updated_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "footprint_columns":list(FIELDS),"warning":"Mean of the points crossed by the laser, not an inventory of the territory nor an annual capture.","version_note":"Version 3 is excluded by the NASA alert of 25-09-2026 on broadleaf forests of the South American region: https://forum.earthdata.nasa.gov/viewtopic.php?t=8261","granules_failed":failed,
        "territories":{**result["territories"],**done}}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n",encoding="utf-8")
    for i,r in done.items():print(i,{k:v for k,v in r.items() if k not in ("footprints","granules_read","geometry_sha256")})
    if total and len(failed)==total:raise SystemExit("No NASA file could be read: "+", ".join(sorted(set(failed.values()))))

if __name__=="__main__":main()
