"""Private same-origin gateway for the MRV and EarthEngine read-only archives."""
import os,sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import Response,HTMLResponse,FileResponse
from fastapi.staticfiles import StaticFiles

ROOT=Path(__file__).resolve().parents[1]
EE=Path(os.environ.get("DELTAX_EARTHENGINE_REPO",str(ROOT.parent/"DeltaX-EarthEngine"))).resolve()
sys.path.insert(0,str(ROOT/"engine"));sys.path.insert(0,str(EE))
from satellite_archive_api import router
from archive_api import app as earthengine

for key,relative in {
    "DELTAX_SATELLITE_DB":"data/mrv/step13-native-pilot-2026-08.sqlite",
    "DELTAX_EE_DEM_SQL":"data/earthengine/panama-dem_copernicus.sqlite",
    "DELTAX_EE_S2_SQL":"data/earthengine/panama-s2_l2.sqlite",
}.items():
    os.environ.setdefault(key,str(ROOT/"private-runtime"/relative))

app=FastAPI(title="DeltaX central satellite archives (private)")
mrv=FastAPI();mrv.include_router(router)
app.mount("/mrv",mrv);app.mount("/earthengine",earthengine)

@app.get("/health")
def health():
    return {"sources":["DeltaX-MRV","DeltaX-EarthEngine"],
            "mounted":{k:Path(os.environ.get(k,"/nonexistent")).is_file() for k in ("DELTAX_SATELLITE_DB","DELTAX_EE_DEM_SQL","DELTAX_EE_S2_SQL")},
            "chirps3_rnl_mounted":bool(os.environ.get("DELTAX_EE_CHIRPS3_RNL_DIR")) and Path(os.environ["DELTAX_EE_CHIRPS3_RNL_DIR"]).is_dir(),
            "solar_mounted":bool(os.environ.get("DELTAX_EE_POWER_SOLAR_DIR")) and Path(os.environ["DELTAX_EE_POWER_SOLAR_DIR"]).is_dir(),
            "provider_downloads":False}

@app.get("/config.js")
def config():
    return Response("globalThis.DELTAX_MRV_API=new URL('/mrv/',location.origin).href;\nglobalThis.DELTAX_EARTHENGINE_API=new URL('/earthengine/',location.origin).href;\n",media_type="application/javascript")

class ConfiguredStaticFiles(StaticFiles):
    async def get_response(self,path,scope):
        response=await super().get_response(path,scope)
        if isinstance(response,FileResponse) and Path(response.path).suffix.lower()==".html":
            content=Path(response.path).read_text(encoding="utf-8")
            pos=content.lower().find("</head>")
            injection='<script src="/config.js"></script>'
            content=content[:pos]+injection+content[pos:] if pos>=0 else injection+content
            return HTMLResponse(content,headers={"Cache-Control":"no-store"})
        return response

# Only explicit application directories; never mount the archive data directory.
for name,var in [("coffee","DELTAX_COFFEE_UI"),("satellite","DELTAX_SATELLITE_UI"),("territory3d","DELTAX_TERRITORY3D_UI"),("naturalresources","DELTAX_NATURALRESOURCES_UI"),("climate","DELTAX_CLIMATE_UI"),("forecast","DELTAX_FORECAST_UI")]:
    path=os.environ.get(var)
    if path and Path(path).is_dir():
        app.mount("/apps/"+name,ConfiguredStaticFiles(directory=path,html=True),name=name)

if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=int(os.environ.get("DELTAX_PORT","8765")))
