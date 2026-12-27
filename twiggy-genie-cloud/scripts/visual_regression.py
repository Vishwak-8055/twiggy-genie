"""Isolated frontend regression, no model billing or existing account data."""
import asyncio
import pathlib
import subprocess
import sys
import shutil
import httpx
from scripts import stress_mcp_conversations as runner

ROOT=pathlib.Path(__file__).resolve().parents[1]
async def verify(base):
    files=sorted((ROOT/"web/assets/orbit/market/food-v2").glob("*.webp"))
    assert len(files)==58
    async with httpx.AsyncClient(base_url=base,trust_env=False,timeout=15) as c:
        async def asset(p):
            path="/assets/orbit/market/food-v2/"+p.name
            r=await c.get(path)
            assert r.status_code==200 and r.headers.get("content-type","").startswith("image/webp"),(path,r.status_code,r.headers.get("content-type"))
            assert r.content==p.read_bytes() and r.content[:4]==b"RIFF" and r.content[8:12]==b"WEBP",path
        for i in range(0,len(files),8):
            await asyncio.gather(*(asset(p) for p in files[i:i+8]))
        home=await c.get("/")
        orbit=await c.get("/assets/orbit/index.html")
        assert home.status_code==orbit.status_code==200
        for url in ("orbit/market/photos.js","app.js","catalog.js","orbit/market/workspace.js","orbit/market/workspace.css"):
            version="finalpolish1" if url in ("app.js","catalog.js") else "flow1" if url=="orbit/market/workspace.js" else "lumen1"
            assert url+"?v="+version in home.text
            assert (await c.get("/assets/"+url+"?v="+version)).status_code==200
        for url in ("crown.css","crown.js","profile-hub.css","profile-hub.js"):
            version="signature1" if url=="crown.css" else "finalpolish1" if url=="crown.js" else "emerald1" if url=="profile-hub.js" else "clarity1"
            assert url+"?v="+version in home.text
            assert (await c.get("/assets/"+url+"?v="+version)).status_code==200
        for url in ("clarity.css","clarity.js","flow.css","flow.js"):
            version="1" if url=="clarity.css" else "finalpolish1" if url=="flow.js" else "precision1" if url=="clarity.js" else "emerald1"
            assert url+"?v="+version in home.text
            assert (await c.get("/assets/"+url+"?v="+version)).status_code==200
        for url in ("orbit/assets/city-hyderabad.jpg","orbit/market/food/veg-dum-biryani.webp","brand/genie.svg","brand/speaker.svg","brand/speaker-muted.svg","emerald.css"):
            assert (await c.get("/assets/"+url)).status_code==200
        for url in ("app.js","market/guest.js","market/guest.css"):
            version="finalpolish1" if url=="app.js" else "lumen1"
            assert url+"?v="+version in orbit.text
            assert (await c.get("/assets/orbit/"+url+"?v="+version)).status_code==200
    print("PASS: all 58 images served from real HTTP with correct WebP MIME and exact file bytes; all versioned assets available.",flush=True)
    if not shutil.which("node"):
        raise RuntimeError("Node.js is needed for DOM regression")
    for script,args in [
        ("web/assets/orbit/tests/photos.test.cjs",[]),
        ("web/assets/orbit/tests/logic.test.cjs",[]),
        ("scripts/trinity_guest_smoke.js",[base]),
        ("scripts/trinity_smoke.js",[base]),
        ("scripts/atelier_dom_smoke.js",[base]),
        ("scripts/crown_dom_smoke.js",[base]),
        ("scripts/flow_dom_smoke.js",[base]),
    ]:
        subprocess.run(["node",script,*args],cwd=ROOT,check=True)
    print("PASS: all visual delivery and DOM regression checks (not pixel/browser certification).",flush=True)

if __name__=="__main__":
    runner.test_all=verify
    runner.main()
