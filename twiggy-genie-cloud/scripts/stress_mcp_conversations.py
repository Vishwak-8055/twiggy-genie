"""24 isolated multi-turn HTTP/MCP journeys. Starts an ephemeral local service.
No user database, keys, real orders or external model calls."""
import asyncio,json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
import httpx
from twiggy.catalog import Catalog
from twiggy.models import Profile,CENTRES
DIETS=("veg","jain","eggetarian","nonveg")
async def test_all(base):
    catalog=Catalog()
    sem=asyncio.Semaphore(4)
    cases=[(city,diet) for city in CENTRES for diet in DIETS]
    async with httpx.AsyncClient(base_url=base,timeout=40,trust_env=False) as client:
        async def journey(city,diet):
            async with sem:
                def ok(r):r.raise_for_status();return r.json()
                p=Profile(city=city,diet=diet,allergens=["peanut"],budget=500)
                token=ok(await client.post("/api/eval/token",json=p.model_dump()))["token"]
                h={"Authorization":"Bearer "+token}
                async def chat(text):
                    result=ok(await client.post("/api/genie/chat",json={"message":text},headers=h))
                    assert not result.get("provider_error"),result
                    return result
                async def cart():return ok(await client.get("/api/cart",headers=h))
                # Complete search against a separate catalogue reference, read-only.
                search=await chat("show me available food options")
                expect={d.id for r in catalog.search(p,max_price=500,limit=120,match_limit=25) for d in r.matching_dishes}
                assert search["kind"]=="cart" and {x["dish_id"] for x in search["alternatives"]}==expect,(city,diet,search["kind"])
                assert not (await cart())["items"]
                assert (await chat("yes"))["kind"]=="clarify"
                # A new read-only search creates a new set of options; choose the cheapest.
                search=await chat("show me available food options")
                choice=min(search["alternatives"],key=lambda x:x["unit_price"])
                selected=await chat(f"choose option {choice['option']}")
                assert selected["kind"]=="preview",selected
                actual=await cart()
                assert actual["items"][0]["dish_id"]==choice["dish_id"] and actual["total"]<=p.budget
                assert all("peanut" not in x["allergens"] for x in actual["items"])
                assert all(not catalog.blocked(catalog.dishes[x["dish_id"]],p) for x in actual["items"])
                too_many=await chat("make it 100")
                assert too_many["kind"] in ("refused","clarify"),too_many
                assert (await cart())["items"]==actual["items"]
                # Previous confirmation must have been revoked by non-confirmation.
                assert (await chat("yes"))["kind"]=="clarify"
                assert ok(await client.get("/api/orders",headers=h))==[]
                await client.delete("/api/cart",headers=h)
                await client.post("/api/auth/logout",headers=h)
                return city,diet
        results=await asyncio.gather(*(journey(*c) for c in cases))
        print(json.dumps({"passed_journeys":len(results),"chat_turns":len(results)*6,"provider_calls":0,"orders_placed":0,"cities":len(CENTRES),"diets":len(DIETS)},indent=2))
def main():
    with tempfile.TemporaryDirectory(prefix="twiggy-mcp-matrix-") as tmp:
        with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        base=f"http://127.0.0.1:{port}"
        env=os.environ|{"GENIE_API_KEY":"","GENIE_MODEL":"","TWIGGY_DB":str(Path(tmp)/"local.sqlite"),"TWIGGY_EVAL_ENABLED":"1","TWIGGY_MCP_URL":base+"/mcp"}
        with open(Path(tmp)/"server.log","w+") as log:
            proc=subprocess.Popen([sys.executable,"-m","uvicorn","twiggy.main:app","--host","127.0.0.1","--port",str(port)],env=env,stdout=log,stderr=log)
            try:
                for _ in range(100):
                    try:
                        if httpx.get(base+"/health",timeout=.3,trust_env=False).status_code==200:break
                    except httpx.HTTPError:pass
                    time.sleep(.1)
                else:raise RuntimeError("Test server did not start")
                asyncio.run(test_all(base))
            finally:
                proc.terminate()
                try:proc.wait(timeout=15)
                except subprocess.TimeoutExpired:proc.kill();proc.wait()
if __name__=="__main__":main()
