"""Public RDM discovery and bounded feature probe, step 2 only."""
import csv,hashlib,io,json
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import requests
from parameters import load

def get(url,params=None):
    r=requests.get(url,params=params,timeout=40);r.raise_for_status();return r.json()
def probe(c,p,bbox):
    ident=c["collectionId"];url=p["api"]+"/collections/"+quote(ident,safe="")
    record={"collection":c,"collection_id":ident,"sample_features":[]}
    for k,suffix,params in (("metadata","/metadata/items",None),("items","/items",bbox+[("SkipCount",0),("MaxResultCount",int(p["feature_probe_limit"]))])):
        try:
            q=get(url+suffix,params)
            if k=="items":
                record["matched"]=q.get("NumberMatched",q.get("numberMatched"))
                record["sample_features"]=[{"type":"Feature","geometry":f.get("geometry"),"properties":{k:v for k,v in f.get("properties",{}).items() if k.lower().replace("_","") in ("sampleid","ewoccode","validtime","qualityscorelc","qualityscorect","extract","refid")}} for f in q.get("features",[])]
            else:
                record["metadata"]=q
        except Exception as e:record[k+"_error"]=type(e).__name__+": "+str(e)[:240]
    return record
def main():
    p={r["parameter"]:r["value"] for r in load()["worldcereal_parameters"]}
    out=Path("worldcereal-evidence");out.mkdir(exist_ok=True)
    bbox=[("Bbox",x) for x in json.loads(p["external_search_bbox"])]
    search=get(p["api"]+"/collections/search",bbox)
    if not isinstance(search,list):raise ValueError("Unexpected collection search response")
    public=[c for c in search if str(c.get("accessType","")).lower()=="public" and c.get("collectionId")]
    # Retrieve original legend bytes and preserve provenance. No inferred binary mapping of ambiguous codes.
    r=requests.get(p["legend"],timeout=40);r.raise_for_status()
    (out/"official-legend.csv").write_bytes(r.content)
    legend=list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig")),delimiter=";"))
    with ThreadPoolExecutor(max_workers=6) as pool:
        records=list(pool.map(lambda c:probe(c,p,bbox),public))
    codes=Counter()
    for record in records:
        for f in record["sample_features"]:
            for k,v in f["properties"].items():
                if k.lower().replace("_","")=="ewoccode":codes[str(v)]+=1
    summary={"search_bbox":json.loads(p["external_search_bbox"]),"intersecting_collections":len(search),"public_collections":len(public),"collections_with_sample_features":sum(bool(x["sample_features"]) for x in records),"sample_features_retrieved":sum(len(x["sample_features"]) for x in records),"legend_rows":len(legend),"legend_sha256":hashlib.sha256(r.content).hexdigest(),"observed_codes":dict(codes),"approved_training_samples":0,"pilot_unchanged":True,"note":"Actual public feature probe; original source and license and binary mapping must be established before adding training data."}
    (out/"collections.json").write_text(json.dumps(records,ensure_ascii=False,indent=2))
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary))
if __name__=="__main__":main()
