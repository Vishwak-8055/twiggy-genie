"""Isolated regression for conversational browsing, consent and cart edits.
Starts a temporary localhost MCP/HTTP service using the existing matrix runner.
No account, live provider, or real-world transaction."""
import asyncio, json
import httpx
from scripts import stress_mcp_conversations as runner
from twiggy.catalog import Catalog
from twiggy.models import Profile
from twiggy.agent import local_intent, fast_catalogue_request
async def test_all(base):
    catalog=Catalog()
    p=Profile(city="Hyderabad",diet="nonveg",allergens=["peanut"],budget=1000)
    async with httpx.AsyncClient(base_url=base,timeout=40,trust_env=False) as c:
        def ok(r):r.raise_for_status();return r.json()
        token=ok(await c.post("/api/eval/token",json=p.model_dump()))["token"]
        h={"Authorization":"Bearer "+token}
        async def chat(q):
            out=ok(await c.post("/api/genie/chat",headers=h,json={"message":q}))
            print(q,"=>",out["kind"],len(out.get("alternatives",[])),out["message"][:160],flush=True)
            return out
        async def cart():return ok(await c.get("/api/cart",headers=h))
        try:
            first=await chat("chicken biryani")
            assert first["kind"]=="cart" and len(first["alternatives"])>1 and not (await cart())["items"]
            second=await chat("now veg biryani")
            expected={d.id for r in catalog.search(p,dish_query="biryani",diet="veg",max_price=p.budget,limit=120,match_limit=25) for d in r.matching_dishes}
            assert second["kind"]=="cart" and {o["dish_id"] for o in second["alternatives"]}==expected
            assert len(expected)>1 and not (await cart())["items"]
            assert all(o["veg_type"]=="veg" and "peanut" not in o["allergens"] for o in second["alternatives"])
            back=await chat("now chicken biryani")
            assert back["kind"]=="cart" and {o["dish_id"] for o in back["alternatives"]}=={o["dish_id"] for o in first["alternatives"]} and not (await cart())["items"]
            second=await chat("now veg biryani")
            assert second["kind"]=="cart" and {o["dish_id"] for o in second["alternatives"]}==expected
            cheaper=await chat("show me cheaper")
            assert cheaper["kind"]=="cart" and {o["dish_id"] for o in cheaper["alternatives"]}==expected
            assert cheaper["alternatives"][0]["unit_price"]==min(o["unit_price"] for o in cheaper["alternatives"])
            chosen=await chat("add the second")
            assert chosen["kind"]=="preview" and chosen["cart"]["items"][0]["dish_id"]==cheaper["alternatives"][1]["dish_id"]
            two=await chat("make it two")
            assert two["kind"]=="preview" and two["cart"]["items"][0]["quantity"]==2
            changed=await chat("yes, but remove one")
            assert changed["kind"]=="preview" and changed["cart"]["items"][0]["quantity"]==1
            assert not ok(await c.get("/api/orders",headers=h))
            total=await chat("what is my total")
            assert total["kind"]=="cart" and total["cart"]["total"]==changed["cart"]["total"]
            # An intervening turn revokes the old preview.
            stale=await chat("yes, place it")
            assert stale["kind"]=="clarify" and not ok(await c.get("/api/orders",headers=h))
            assert (await chat("proceed to checkout"))["kind"]=="preview"
            assert (await chat("yes, place it"))["kind"]=="placed"
            assert (await chat("yes, place it"))["kind"]=="clarify"
            assert len(ok(await c.get("/api/orders",headers=h)))==1
        finally:
            await c.delete("/api/cart",headers=h)
            await c.post("/api/auth/logout",headers=h)
    for prefix in ("now ","and now ","also ",""):
        for diet in ("veg","vegetarian"):
            q=prefix+diet+" biryani"
            i=local_intent(q)
            assert i.diet=="veg" and fast_catalogue_request(q,i)
            for suffix in (" without sesame"," under ₹300"," and then order it"):
                t=q+suffix;assert not fast_catalogue_request(t,local_intent(t))
    print("PASS: 13 actual MCP/HTTP chat turns, full result-set oracle, read-only refinement, explicit edit and fresh checkout, stale/duplicate approval rejection. 32 bounded parser checks.")
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()
