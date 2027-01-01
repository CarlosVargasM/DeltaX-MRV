"""Read the existing numeric archive without any satellite provider request."""
import asyncio,json,os,sqlite3
from pathlib import Path
from fastapi import FastAPI
from httpx import ASGITransport,AsyncClient
from satellite_archive_api import router
app=FastAPI()
app.include_router(router)

async def main():
    db=sqlite3.connect(Path(os.environ["DELTAX_SATELLITE_DB"]).resolve().as_uri()+"?mode=ro",uri=True)
    try:
        assert db.execute("pragma quick_check").fetchone()==("ok",)
        n,values=db.execute("select count(*),sum(element_count) from satellite_observations").fetchone()
        a=db.execute("""select a.footprint_geojson,a.observed_start from acquisitions a
            join product_versions p on p.id=a.product_version_id
            where p.official_code='MSIL2A' and exists(select 1 from satellite_observations o where o.acquisition_id=a.id)""").fetchone()
    finally:db.close()
    assert n>0 and values>0 and a
    day=a[1][:10]
    async with AsyncClient(transport=ASGITransport(app=app),base_url="http://archive.local") as h:
        r=await h.post("/api/satellite/search",json={"collections":["sentinel-2-l2a"],"datetime":day+"T00:00:00Z/"+day+"T23:59:59Z","intersects":json.loads(a[0])})
        r.raise_for_status()
        assert r.json()["numberMatched"]>=1,r.json()
        assert r.json()["source"]=="DeltaX-MRV"
        assert all(not f["assets"] for f in r.json()["features"])
        matched=r.json()["numberMatched"]
        r=await h.get("/api/satellite/collections")
        r.raise_for_status()
        assert any(c["official_code"]=="MSIL2A" and c["acquisitions"]>0 for c in r.json()["collections"]),r.json()
        r=await h.get("/api/satellite/archive-inventory")
        r.raise_for_status()
        assert [p["schema"] for p in r.json()["partitions"]]==["native"],r.json()
        print("MRV archive verified",n,values,matched,day)
if __name__=="__main__":asyncio.run(main())
