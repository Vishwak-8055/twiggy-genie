"""Real HTTP/MCP regression for exact named searches and nearby cart mutations."""
import asyncio
import subprocess
import httpx
from scripts import stress_mcp_conversations as runner
from twiggy.agent import Intent, local_intent, fast_catalogue_request, reconcile_intent

async def test_all(base):
    async with httpx.AsyncClient(base_url=base,timeout=40,trust_env=False) as c:
        def ok(r):r.raise_for_status();return r.json()
        token=ok(await c.post("/api/eval/token",json={"city":"Hyderabad","diet":"nonveg","allergens":["peanut"],"budget":500}))["token"]
        h={"Authorization":"Bearer "+token}
        async def chat(message):return ok(await c.post("/api/genie/chat",headers=h,json={"message":message}))
        for spelling,expected in (("mutton biryuani","mutton biryani"),("mutton biryani","mutton biryani"),("chicken biriyani","chicken biryani"),("paneer briyani","paneer biryani"),("show me mutton biryani","mutton biryani")):
            local=local_intent(spelling)
            assert local.query==expected,local
            assert reconcile_intent(spelling,local,Intent(action="browse")).query==expected
            data=await chat(spelling)
            assert data["kind"]=="cart" and data["alternatives"],data
            assert all(expected in x["name"].casefold() and "peanut" not in x["allergens"] and x["unit_price"]<=500 for x in data["alternatives"]),data
            assert not data["cart"]["items"],data
            print("PASS",spelling,":",len(data["alternatives"]),"exact eligible matches",flush=True)
        fresh=await chat("mutton biryuani")
        d=fresh["alternatives"][0]
        added=ok(await c.post("/api/genie/catalog",headers=h,json={"dish_id":d["dish_id"],"quantity":1}))
        assert added["kind"]=="cart" and added["cart"]["total"]==d["unit_price"],added
        assert added["options_retained"] and [x["dish_id"] for x in added["alternatives"]]==[x["dish_id"] for x in fresh["alternatives"]]
        failed=ok(await c.post("/api/genie/catalog",headers=h,json={"dish_id":d["dish_id"],"quantity":100}))
        assert failed["kind"]=="refused" and failed["cart"]["total"]==added["cart"]["total"],failed
        assert "budget" in failed["message"],failed
        assert not ok(await c.get("/api/orders",headers=h))
        print("PASS actual MCP direct add, original results retained, over-budget rejected without cart mutation",flush=True)
        await c.post("/api/auth/logout",headers=h)
    subprocess.run(["node","scripts/flow_dom_smoke.js",base],check=True,timeout=90)
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()
