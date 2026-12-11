"""GEDI 2026 measurements in 600-ha circle; no extrapolation or historical cartography."""
import ee, csv, json, math, os
from pathlib import Path
out=Path("gedi-data");out.mkdir(exist_ok=True)
ee.Initialize(project=os.environ.get("GEE_PROJECT_ID") or "involuted-smile-247019")
radius=math.sqrt(6000000/math.pi)
aoi=ee.Geometry.Point([-88.198333,13.77175]).buffer(radius,0.1)
products=[
 ("L2A","LARSE/GEDI/GEDI02_A_002_MONTHLY",["rh98","rh50"],"quality_flag"),
 ("L2B","LARSE/GEDI/GEDI02_B_002_MONTHLY",["cover","pai"],"l2b_quality_flag"),
 ("L4A","LARSE/GEDI/GEDI04_A_002_MONTHLY",["agbd","agbd_se"],"l4_quality_flag")
]
summary={"area_ha":600,"center":[-88.198333,13.77175],"radius_m":radius,"period":["2026-01-01","2026-12-12"],"products":{},"note":"Sampled raster cells, not full coverage, not exact individual footprints or a whole-area biomass estimate."}
def save():
 (out/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False))
save()
for name,collection,bands,flag in products:
 try:
  ic=ee.ImageCollection(collection).filterBounds(aoi).filterDate("2026-01-01","2026-12-12")
  count=ic.size().getInfo()
  rows=[]
  items=ic.toList(count)
  for i in range(count):
   img=ee.Image(items.get(i))
   date=ee.Date(img.get("system:time_start")).format("YYYY-MM").getInfo()
   good=img.updateMask(img.select(flag).eq(1)).updateMask(img.select("degrade_flag").eq(0))
   selected=good.select(bands)
   sampled=selected.addBands(ee.Image.pixelLonLat()).sample(region=aoi,projection=selected.select(0).projection(),geometries=False,dropNulls=True,tileScale=2)
   for feature in sampled.getInfo()["features"]:
    p=feature["properties"]
    rows.append({"month":date,"longitude":p["longitude"],"latitude":p["latitude"],**{b:p.get(b) for b in bands}})
  with (out/(name+".csv")).open("w",newline="") as file:
   w=csv.DictWriter(file,fieldnames=["month","longitude","latitude"]+bands);w.writeheader();w.writerows(rows)
  stats={b:{"min":min(v),"max":max(v),"mean":sum(v)/len(v)} if (v:=[r[b] for r in rows if r[b] is not None]) else None for b in bands}
  summary["products"][name]={"collection":collection,"monthly_images":count,"valid_sample_records":len(rows),"statistics":stats}
 except Exception as e:
  summary["products"][name]={"collection":collection,"error":str(e),"valid_sample_records":None}
 save()
print(json.dumps(summary,indent=2))
if any("error" in p for p in summary["products"].values()): raise SystemExit(1)
