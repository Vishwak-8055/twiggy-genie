"""Independent real HTTP/MCP tests for retained search results and atomic selection.
No external provider, real purchases, credentials or existing database."""
import asyncio
import httpx
from scripts import stress_mcp_conversations as runner
from twiggy.agent import direct_option_batch

async def test_all(base):
    async with httpx.AsyncClient(base_url=base,timeout=60,trust_env=False) as c:
        def ok(r):r.raise_for_status();return r.json()
        async def journey(budget,city="Hyderabad"):
            token=ok(await c.post("/api/eval/token",json={"city":city,"diet":"nonveg","allergens":["peanut"],"budget":budget}))["token"]
            h={"Authorization":"Bearer "+token}
            async def chat(q):return ok(await c.post("/api/genie/chat",headers=h,json={"message":q}))
            async def cart():return ok(await c.get("/api/cart",headers=h))
            def ids(out):return [(x["option"],x["dish_id"]) for x in out["alternatives"]]
            try:
                search=await chat("chicken biryani")
                assert len(search["alternatives"])>=3 and not search["cart"]["items"],search
                options=ids(search)
                one=await chat("add option 1")
                assert one["kind"]=="preview" and ids(one)==options and one["options_retained"],one
                assert one["cart"]["items"][0]["dish_id"]==options[0][1]
                original=await cart()
                two=await chat("add option 2")
                if budget==500:
                    assert two["kind"]=="refused" and ids(two)==options and await cart()==original,two
                    failed=await chat("add 2 and 3")
                    assert failed["kind"]=="refused" and ids(failed)==options and await cart()==original,failed
                    assert (await chat("yes"))["kind"]=="clarify"
                    print("PASS",city,"combined budget refusal, retained list, original cart, revoked consent",flush=True)
                else:
                    assert two["kind"]=="preview" and ids(two)==options and {x["dish_id"] for x in two["cart"]["items"]}=={x[1] for x in options[:2]},two
                    three=await chat("add 2 and 3")
                    assert three["kind"]=="preview" and ids(three)==options,three
                    assert {x["dish_id"]:x["quantity"] for x in three["cart"]["items"]}=={options[0][1]:1,options[1][1]:2,options[2][1]:1}
                    assert [x["tool"] for x in three["trace"]].count("add_to_cart")==1
                    before=await cart()
                    for bad in ("add 2 and 999","add 1 and 1","choose 1 or 2","2 or 3","add 1 and 500"):
                        out=await chat(bad)
                        assert out["kind"]=="clarify" and await cart()==before,(bad,out)
                        assert ids(out)==options,(bad,out)
                    assert (await chat("yes"))["kind"]=="clarify"
                    facts=await chat("What are the allergens in option 3?")
                    assert facts["kind"]=="cart" and ids(facts)==options,facts
                    again=await chat("2 and 3")
                    if again["kind"]=="preview":
                        assert ids(again)==options and [x["tool"] for x in again["trace"]].count("add_to_cart")==1
                    else:assert again["kind"]=="refused" and await cart()==before
                    # external change invalidates list even if cart was just cleared
                    assert (await c.delete("/api/cart",headers=h)).status_code==200
                    stale=await chat("add option 2")
                    assert stale["kind"]=="clarify" and not stale.get("alternatives") and not (await cart())["items"],stale
                    print("PASS",city,"single additions, atomic batch, bare compound, ambiguity, cart isolation and stale list",flush=True)
                assert not ok(await c.get("/api/orders",headers=h))
            finally:
                await c.delete("/api/cart",headers=h);await c.post("/api/auth/logout",headers=h)
        await journey(500)
        await asyncio.gather(*(journey(2000,city) for city in ("Hyderabad","Bengaluru","Chennai","Mumbai","Delhi","Pune")))
    count=0
    for n in range(1,501):
        m=n%500+1
        for message in (f"add {n} and {m}",f"{n} and {m}",f"add options {n}, {m}",f"choose {n} & {m}"):
            assert direct_option_batch(message)==[n,m],message
            count+=1
    for message in ("1 or 2","add 2 and 3 under 500","don't add 2 and 3","maybe add 2 and 3","add 2 and 3 if possible","add 1,2,3,4,5,6,7"):
        assert direct_option_batch(message) is None,message
    print(f"PASS: 7 real HTTP/MCP journeys, {count} compound parser checks; zero orders placed.")
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()
