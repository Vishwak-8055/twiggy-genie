"""Opt-in web checkout, address isolation, real MCP tool path, no money/model calls."""
import httpx
from scripts import stress_mcp_conversations as runner
async def test_all(base):
    async with httpx.AsyncClient(base_url=base,timeout=30,trust_env=False) as c:
        def ok(r):r.raise_for_status();return r.json()
        p={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":300}
        h={"Authorization":"Bearer "+ok(await c.post("/api/eval/token",json=p))["token"]}
        async def chat(message):
            r=ok(await c.post("/api/genie/chat",headers=h,json={"message":message,"checkout_flow":True}))
            print(r["kind"],message,r["message"][:160]);return r
        r=await chat("Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts")
        assert r["kind"]=="cart" and r["cart"]["items"],r
        assert (await chat("place order"))["kind"]=="address_request"
        address={"label":"Home","address":"Test building, Hyderabad, 500001","city":"Hyderabad"}
        r=ok(await c.post("/api/addresses/use",headers=h,json=address));assert r["profile"]["address"]==address["address"]
        assert (await chat("review order"))["kind"]=="payment_review"
        assert (await chat("yes"))["kind"]=="payment_review"
        assert not ok(await c.get("/api/orders",headers=h))
        r=await chat("pay with UPI");assert r["kind"]=="preview" and r["payment_method"]=="upi"
        r=await chat("yes");assert r["kind"]=="placed" and r["order"]["payment_method"]=="upi"
        assert r["order"]["payment_status"]=="SIMULATED_NOT_CHARGED"
        assert (await chat("yes"))["kind"]!="placed"
        assert len(ok(await c.get("/api/orders",headers=h)))==1
        r=await chat("deliver to Home");assert r["profile"]["address"]==address["address"]
        r=await chat("deliver to Test apartment, 500002");assert r["profile"]["address"]=="Test apartment, 500002"
        assert len(ok(await c.get("/api/addresses",headers=h)))==2
        other={"Authorization":"Bearer "+ok(await c.post("/api/eval/token",json=p))["token"]}
        assert not ok(await c.get("/api/addresses",headers=other))
        print("PASS: address before payment, no charge, explicit consent, duplicate rejection, conversational address, isolation.")
if __name__=="__main__":
    runner.test_all=test_all
    runner.main()
