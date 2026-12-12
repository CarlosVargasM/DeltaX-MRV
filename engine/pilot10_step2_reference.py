"""Step 2: official MARN metadata and service discovery; no recomputation of indices."""
import json,requests
from pathlib import Path
from parameters import load
from shapely.geometry import shape
from marn_vegetation import polygons
from urllib.parse import quote
root="https://geoserver.ambiente.gob.sv/server/rest/services"
def get(url, params=None):
    try:
        r=requests.get(url,params=params or {"f":"json"},timeout=25);r.raise_for_status()
        return r.json()
    except Exception as e:return {"error":str(e)}
def main():
    p=next(x for x in load()["pilot_scope"] if x["code"]=="PILOT-10HA")
    aoi=shape(json.loads(p["geometry_geojson"]))
    layer=root+"/Clasificacion_por_ecosistemas_y_tipos_de_cobertura/FeatureServer/156"
    meta=get(layer); svc=get(layer.rsplit("/",1)[0]); info=get(layer+"/query",{"f":"json","objectIds":"53053","outFields":"*","returnGeometry":"false"})
    portal=get("https://geoserver.ambiente.gob.sv/portal/sharing/rest/content/items/0ebd6b5a56e14978a7606bee838ff0c8")
    directory=get(root); folders=directory.get("folders",[])
    services=list(directory.get("services",[]))
    # Metadata only; no expansion of the geographical pilot or inference of date from service modification.
    for folder in folders:
        z=get(root+"/"+quote(folder,safe=""));services.extend(z.get("services",[]))
    terms=("cobertura","cultivo","uso","suelo","cafe","cafetal","forest")
    candidates=[x for x in services if any(t in x.get("name","").lower() for t in terms)]
    out={"pilot":p["code"],"aoi_bounds":aoi.bounds,"marn_layer_metadata":meta,"marn_service_metadata":svc,"marn_object_attributes":info,"portal_item_metadata":portal,"official_service_candidates":candidates,"directory_errors":directory.get("error"),"note":"Publication or editing timestamps do not establish observation date. No verified cultivation areas inferred."}
    Path("step2-source-evidence.json").write_text(json.dumps(out,indent=2,ensure_ascii=False))
    print(json.dumps({"pilot":p["code"],"candidates":candidates,"layer_fields":[x.get("name") for x in meta.get("fields",[])],"layer_error":meta.get("error")},ensure_ascii=False))
if __name__=="__main__":main()
