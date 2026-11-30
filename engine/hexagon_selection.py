"""Create H3 selection cells for all candidate parcels, and attach measured intersections."""
import argparse,json
from pathlib import Path
from collections import defaultdict
from shapely.geometry import mapping
from hexagon_indices import intersections,cell_polygon
def main():
    p=argparse.ArgumentParser();p.add_argument("--nearby",required=True);p.add_argument("--measured",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    nearby=json.loads(Path(a.nearby).read_text());measured=json.loads(Path(a.measured).read_text())
    res=measured["metadata"]["resolution"]
    measurements={f["id"]:f["properties"]["indices"] for f in measured["features"]}
    cells=defaultdict(list)
    for f in nearby["features"]:
        pid=str(f["id"]);parts,_=intersections(f,res)
        for c,part in parts.items():
            cells[c].append({"parcel_id":pid,"area_ha":part["area_ha"],"indices":measurements.get(pid+"|"+c,{})})
    result={"type":"FeatureCollection","features":[{"type":"Feature","id":c,"geometry":mapping(cell_polygon(c)),"properties":{"h3_id":c,"intersections":parts}} for c,parts in sorted(cells.items())],"metadata":{"resolution":res,"cells":len(cells),"parcels":len(nearby["features"]),"measured_intersections":len(measurements)}}
    Path(a.out).write_text(json.dumps(result,allow_nan=False));print(json.dumps(result["metadata"]))
if __name__=="__main__":main()
