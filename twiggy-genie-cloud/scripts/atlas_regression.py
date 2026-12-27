"""Account and payment safety through isolated HTTP and official MCP client.
No real money, API keys, model calls or persistent customer database."""
import httpx
from scripts import stress_mcp_conversations as runner
from twiggy.agent import MCP

async def test_all(base):
    async with httpx.AsyncClient(base_url=base,timeout=30,trust_env=False) as c:
        def ok(r):r.raise_for_status();return r.json()
        p={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":3000}
        credentials={"email":"atlas-test@example.invalid","password":"Test-only-12345"}
        assert (await c.get("/api/account")).status_code==401
        token=ok(await c.post("/api/auth/signup",json=credentials|{"profile":p,"name":"Atlas Test"}))["token"]
        h={"Authorization":"Bearer "+token}
        assert (await c.post("/api/auth/signup",json=credentials|{"profile":p})).status_code==409
        assert (await c.post("/api/auth/login",json=credentials|{"password":"Wrong-test-password"})).status_code==401
        assert ok(await c.get("/api/account",headers=h))["name"]=="Atlas Test"
        other=ok(await c.post("/api/eval/token",json=p))["token"]
        oh={"Authorization":"Bearer "+other}
        assert ok(await c.get("/api/account",headers=oh))["email"] is None
        assert (await c.put("/api/account/payment",headers=h,json={"method":"invalid"})).status_code==422
        async with MCP(base+"/mcp",token).session() as s:
            async def tool(name,args=None,fail=False):
                r=await s.call_tool(name,args or {})
                assert bool(r.isError)==fail,(name,r)
                return r.structuredContent
            rows=await tool("search_restaurants",{"query":"biryani","limit":20})
            dish=rows["restaurants"][0]["matching_dishes"][0]
            cart=await tool("add_to_cart",{"dish_id":dish["id"]})
            assert cart["items"]
            old=await tool("preview_order")
            assert old["payment_method"]=="cod"
            for method in ("upi","card","wallet","netbanking","cod"):
                change=ok(await c.put("/api/account/payment",headers=h,json={"method":method,"expected_cart_version":cart["version"]}))
                assert change["payment_method"]==method and change["cart"]["items"]==cart["items"]
                cart=change["cart"]
            await tool("place_order",{"confirmation_id":old["confirmation_id"]},True)
            fresh=await tool("preview_order",{"payment_method":"wallet"})
            assert fresh["payment_method"]=="wallet"
            result=ok(await c.post("/api/genie/chat",headers=h,json={"message":"pay with UPI"}))
            assert result["kind"]=="preview",result
            assert ok(await c.get("/api/account",headers=h))["payment_method"]=="upi"
            await tool("place_order",{"confirmation_id":fresh["confirmation_id"]},True)
            checkout=await tool("preview_order")
            assert checkout["payment_method"]=="upi"
            assert not ok(await c.get("/api/orders",headers=h))
            order=await tool("place_order",{"confirmation_id":checkout["confirmation_id"]})
            assert order["payment_method"]=="upi" and order["payment_status"]=="SIMULATED_NOT_CHARGED"
            await tool("place_order",{"confirmation_id":checkout["confirmation_id"]},True)
        assert not ok(await c.get("/api/orders",headers=oh))
        assert (await c.get("/api/orders/"+order["order_id"],headers=oh)).status_code>=400
        ok(await c.put("/api/account/name",headers=h,json={"name":"Updated Atlas"}))
        ok(await c.post("/api/auth/logout",headers=h))
        assert (await c.get("/api/account",headers=h)).status_code==401
        fresh_token=ok(await c.post("/api/auth/login",json=credentials))["token"]
        h={"Authorization":"Bearer "+fresh_token}
        account=ok(await c.get("/api/account",headers=h))
        assert account["name"]=="Updated Atlas" and account["payment_method"]=="upi"
        orders=ok(await c.get("/api/orders",headers=h))
        assert len(orders)==1 and orders[0]["payment_method"]=="upi"
        print("PASS: signup/login/logout, name and account persistence, five methods, payment-bound confirmation, external MCP purchase simulation, duplicate and cross-user rejection, conversational payment selection.")
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()
