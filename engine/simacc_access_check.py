"""Read-only SIMACC capability probe. Never save or print credentials, personal records or raw response bodies."""
import os,json,base64,urllib.request,urllib.error,re
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
BASE="https://simacc.ambiente.gob.sv"
token=os.environ.get("SIMACC_TOKEN","").strip()
report={"source":BASE,"utc":datetime.now(timezone.utc).isoformat(),"token_present":bool(token),"token_expiry_utc":None,"specification":{},"checks":[]}
def get(path,authenticated=False):
    if not path.startswith("/") or path.startswith("//"):raise ValueError("bad path")
    # Never follow a redirect carrying the bearer credential.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    opener=urllib.request.build_opener(NoRedirect())
    headers={"Accept":"application/json","User-Agent":"DeltaX-MRV/1.0 read-only"}
    if authenticated:headers["Authorization"]="Bearer "+token
    try:
        with opener.open(urllib.request.Request(BASE+path,headers=headers),timeout=25) as r:
            raw=r.read(5_000_001)
            if len(raw)>5_000_000:return r.status,None,"response_over_limit"
            try:return r.status,json.loads(raw),None
            except (ValueError,UnicodeError):return r.status,None,"not_json"
    except urllib.error.HTTPError as e:return e.code,None,"http_error"
    except Exception as e:return None,None,type(e).__name__
def main():
    if not token:return 1
    try:
        part=token.split(".")[1];claims=json.loads(base64.urlsafe_b64decode(part+"="*(-len(part)%4)))
        exp=claims.get("exp")
        if isinstance(exp,(int,float)):report["token_expiry_utc"]=datetime.fromtimestamp(exp,timezone.utc).isoformat()
        report["expiry_claim_unverified"]=True
    except Exception:pass
    # Documentation URL shown in the SIMACC Swagger UI.
    status,spec,err=get("/docs?api-docs.json")
    report["specification"]={"http_status":status,"error":err,"read_routes":[]}
    allowed=re.compile(r"^/api/v1/(?:atributos|attributes|categorias|categories|data|data-types|tipos-de-datos|departamentos|departments|elementos|elements|mapas|maps|archivos|files|documentos|documents|granjas|farms)$")
    routes=[]
    if isinstance(spec,dict):
        for path,ops in spec.get("paths",{}).items():
            if isinstance(ops,dict) and isinstance(ops.get("get"),dict) and allowed.fullmatch(path):
                routes.append(path)
        report["specification"]["read_routes"]=routes
    if not routes:
        # Only the exact literal /data is confirmed by the supplied documentation despite browser translation.
        routes=["/api/v1/data"]
    for path in routes:
        status,body,err=get(path,True)
        item={"path":path,"status":status,"error":err}
        if isinstance(body,dict):
            item["top_level_keys"]=sorted(body.keys())[:30]
            data=body.get("data")
            if isinstance(data,dict):
                item["data_keys"]=sorted(data.keys())[:30]
                if isinstance(data.get("data"),list):data=data["data"]
            if isinstance(data,list):
                item["returned_count"]=len(data)
                # Schema only; no values or records are published from this authenticated API.
                item["record_keys"]=sorted({str(k) for row in data[:20] if isinstance(row,dict) for k in row})[:60]
        elif isinstance(body,list):item["returned_count"]=len(body)
        report["checks"].append(item)
    return 0 if any(x["status"]==200 and x["error"] is None for x in report["checks"]) else 1
if __name__=="__main__":
    try:result=main()
    finally:
        Path("simacc-access-report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
        print(json.dumps(report,ensure_ascii=False))
    raise SystemExit(result)
