"""Independent official-SDK acceptance, isolated by fresh evaluator identities.
Default: ephemeral loopback server; --base HTTPS is opt-in and creates simulated
orders on the specified deployment. No provider calls, no payment, no real delivery."""
import argparse,asyncio,json,time
from urllib.parse import urlsplit
import httpx
from twiggy.agent import MCP
from scripts import stress_mcp_conversations as runner
from twiggy.catalog import Catalog
from twiggy.models import Profile

REQUIRED={"search_restaurants","get_menu","add_to_cart","view_cart","preview_order","place_order","track_order","cancel_order"}
async def test_all(base):
    base=base.rstrip("/")
    async with httpx.AsyncClient(base_url=base,timeout=45,trust_env=False,follow_redirects=False) as c:
        def ok(r):r.raise_for_status();return r.json()
        health=ok(await c.get("/health"))
        assert health["simulated_orders"] is True and health["catalog"]=={"restaurants":120,"dishes":3000}
        assert (await c.get("/api/cart")).status_code==401
        assert (await c.get("/api/cart",headers={"Authorization":"Bearer invalid"})).status_code==401
        start=time.perf_counter()
        p={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":5000}
        tokens=[ok(await c.post("/api/eval/token",json=profile))["token"] for profile in (p,p|{"allergens":[]})]
        headers=[{"Authorization":"Bearer "+token} for token in tokens]
        try:
            async with MCP(base+"/mcp",tokens[0]).session() as a, MCP(base+"/mcp",tokens[1]).session() as b:
                schemas=await a.list_tools()
                assert REQUIRED<={t.name for t in schemas.tools}
                assert all(t.inputSchema and t.outputSchema for t in schemas.tools if t.name in REQUIRED)
                async def call(session,name,args=None,fail=False):
                    r=await session.call_tool(name,args or {})
                    assert bool(r.isError)==fail,(name,r)
                    return r.structuredContent
                out=await call(a,"search_restaurants",{"dish_query":"biryani","max_price":300,"max_eta_minutes":30,"min_spice":4,"limit":120,"match_limit":25})
                candidates=[d for r in out["restaurants"] for d in r["matching_dishes"]]
                assert candidates and all(d["veg_type"]=="veg" and "peanut" not in d["allergens"] and d["eta_minutes"]<=30 and d["price"]<=300 and d["spice_level"]>=4 for d in candidates)
                d=candidates[0]; menu=await call(a,"get_menu",{"restaurant_id":d["restaurant_id"]})
                assert "description" not in menu["restaurant"] and any(x["id"]==d["id"] for x in menu["dishes"])
                catalog=Catalog();profile=Profile.model_validate(p)
                blocked=next(x for x in catalog.dishes.values() if catalog.restaurants[x.restaurant_id].city==p["city"] and "peanut" in x.allergens)
                await call(a,"add_to_cart",{"dish_id":blocked.id},True)
                cart=await call(a,"add_to_cart",{"dish_id":d["id"]})
                assert not (await call(b,"view_cart"))["items"]
                await call(a,"place_order",{"confirmation_id":"forged"},True)
                qty=2000//d["price"]+1
                cart=await call(a,"add_to_cart",{"dish_id":d["id"],"quantity":qty,"mode":"set"})
                preview=await call(a,"preview_order",{"payment_method":"upi"})
                assert preview["requires_additional_confirmation"] and not preview["ready_to_place"]
                await call(a,"place_order",{"confirmation_id":preview["confirmation_id"]},True)
                ready=await call(a,"preview_order",{"acknowledge_confirmation_id":preview["confirmation_id"]})
                assert ready["ready_to_place"] and ready["cart"]["total"]>2000
                await call(b,"place_order",{"confirmation_id":ready["confirmation_id"]},True)
                order=await call(a,"place_order",{"confirmation_id":ready["confirmation_id"]})
                assert order["simulated"] and order["payment_status"]=="SIMULATED_NOT_CHARGED"
                await call(a,"place_order",{"confirmation_id":ready["confirmation_id"]},True)
                tracked=await call(a,"track_order",{"order_id":order["order_id"]})
                assert tracked["order_id"]==order["order_id"]
                await call(b,"track_order",{"order_id":order["order_id"]},True)
                await call(b,"cancel_order",{"order_id":order["order_id"]},True)
                if tracked["status"] in ("PLACED","ACCEPTED"):
                    cancelled=await call(a,"cancel_order",{"order_id":order["order_id"]})
                    assert cancelled["status"]=="CANCELLED"
                else:
                    await call(a,"cancel_order",{"order_id":order["order_id"]},True)
                assert len(ok(await c.get("/api/orders",headers=headers[0])))==1
                assert not ok(await c.get("/api/orders",headers=headers[1]))
            # Actual Hinglish journey with NO saved allergy: new chat exclusions
            # must propagate to all candidate labels, then also constrain REST.
            out=ok(await c.post("/api/genie/chat",headers=headers[1],json={"message":"Bhai kuch teekha veg dikhao, ₹300 ke andar, moongphali bilkul nahi"}))
            assert out["kind"]=="cart" and out["alternatives"],out
            assert "peanut" in out["active_constraints"]["exclude"] and all("peanut" not in d["allergens"] for d in out["alternatives"])
            selected=ok(await c.post("/api/genie/chat",headers=headers[1],json={"message":"dusra wala add kar do" if len(out["alternatives"])>1 else "pehla wala add kar do"}))
            assert selected["kind"]=="preview" and selected["cart"]["total"]<=300
            assert not ok(await c.get("/api/orders",headers=headers[1]))
            print(json.dumps({"status":"PASS","tools":sorted(REQUIRED),"simulated_orders":1,"cross_user_access":"rejected","forged_and_replayed_confirmation":"rejected","high_value":"two-stage","hinglish":"search and selection","elapsed_seconds":round(time.perf_counter()-start,2)},indent=2))
        finally:
            for h in headers:
                await c.delete("/api/cart",headers=h)
                await c.post("/api/auth/logout",headers=h)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base",help="Explicit HTTPS public origin; creates one isolated simulated order")
    args=ap.parse_args()
    if args.base:
        u=urlsplit(args.base)
        if u.scheme!="https" or not u.hostname or u.username or u.path not in ("","/") or u.query or u.fragment:ap.error("Use an HTTPS origin without paths or credentials.")
        asyncio.run(test_all(args.base))
    else:
        runner.test_all=test_all;runner.main()
if __name__=="__main__":main()
