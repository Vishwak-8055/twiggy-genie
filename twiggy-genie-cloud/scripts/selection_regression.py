"""Live localhost HTTP/MCP reference regression; no provider, credentials or user data."""
import asyncio
import httpx
from scripts import stress_mcp_conversations as runner
from twiggy.agent import direct_option_choice, local_intent, fast_catalogue_request
from twiggy.languages import direct_request

CASES=[
    ("select 1st option",1),("choose option 1",1),("add the second",2),
    ("option 3",3),("pick #4",4),("5th",5),("6",6),
    ("I'll take the seventh one",7),("go with the eighth result",8),
    ("select 9th dish",9),("please choose the tenth option",10),
    ("choose option 12",12),("add 2 option",2),
    ("dusra wala add kar do",2),("पहला विकल्प चुनो",1),
    ("రెండో ఎంపిక ఎంచుకో",2),("विकल्प 3 चुनो",3),("ఎంపిక 4",4),
]
BAD=["choose 1st or 2nd","choose option 1 or 2","don't add option 1",
     "maybe choose option 1","choose option 999","select 0th option","select option 500"]
async def test_all(base):
    async with httpx.AsyncClient(base_url=base,timeout=60,trust_env=False) as c:
        sem=asyncio.Semaphore(4)
        def ok(r):r.raise_for_status();return r.json()
        async def journey(q,n):
            async with sem:
                p={"city":"Hyderabad","diet":"nonveg","allergens":["peanut"],"budget":1000}
                token=ok(await c.post("/api/eval/token",json=p))["token"];h={"Authorization":"Bearer "+token}
                async def chat(message):return ok(await c.post("/api/genie/chat",headers=h,json={"message":message}))
                try:
                    fresh=await chat("chicken biryani")
                    assert fresh["kind"]=="cart" and len(fresh["alternatives"])>=12 and not fresh["cart"]["items"],fresh
                    result=await chat(q)
                    if n is not None:
                        assert result["kind"]=="preview", (q,result)
                        items=result["cart"]["items"]
                        assert len(items)==1 and items[0]["dish_id"]==fresh["alternatives"][n-1]["dish_id"] and items[0]["quantity"]==1,(q,items)
                        assert "peanut" not in items[0]["allergens"] and result["cart"]["total"]<=1000
                        trace=[x["tool"] for x in result["trace"]]
                        assert "add_to_cart" in trace and "preview_order" in trace and "place_order" not in trace,(q,trace)
                    else:
                        assert result["kind"]=="clarify" and not ok(await c.get("/api/cart",headers=h))["items"],(q,result)
                        assert not any(x["tool"] in ("add_to_cart","place_order") for x in result["trace"]), result
                    assert not ok(await c.get("/api/orders",headers=h))
                    print("PASS",q,"=>",result["kind"],flush=True)
                finally:
                    await c.delete("/api/cart",headers=h);await c.post("/api/auth/logout",headers=h)
        await asyncio.gather(*(journey(q,n) for q,n in CASES),*(journey(q,None) for q in BAD))
    # Check the actual supported range, not repeated canned responses.
    count=0
    for n in range(1,501):
        suffix="th" if 11<=n%100<=13 else {1:"st",2:"nd",3:"rd"}.get(n%10,"th")
        for q in (f"select {n}{suffix} option",f"choose option {n}",f"add {n} option",f"pick #{n}",f"{n}{suffix}",f"option {n}"):
            i=local_intent(q)
            assert direct_option_choice(q)==n and i.action=="select" and i.option==n and i.quantity is None and fast_catalogue_request(q,i),(q,i)
            count+=1
    print(f"PASS: {len(CASES)+len(BAD)} separate real HTTP/MCP selection journeys, {count} ordinal/cardinal parser checks; no order placed.")
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()
