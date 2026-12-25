"""Exercise the actual browser-facing API, streaming MCP tools and persisted SQLite
orders through the production local launcher. Uses an isolated temporary DB."""
import json, os, socket, subprocess, sys, tempfile, time
from pathlib import Path
import httpx

def main():
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as s:
            s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        base=f"http://127.0.0.1:{port}"
        env=os.environ|{"TWIGGY_DB":str(Path(tmp)/"smoke.sqlite3"),"TWIGGY_EVAL_ENABLED":"1","GENIE_API_KEY":"","GENIE_MODEL":""}
        command=[sys.executable,"-m","scripts.launch","--no-browser","--port",str(port)]
        with open(Path(tmp)/"server.log","w+") as log, httpx.Client(base_url=base,trust_env=False,timeout=30) as c:
            def start():
                p=subprocess.Popen(command,env=env,stdout=log,stderr=log)
                for _ in range(100):
                    if p.poll() is not None:break
                    try:
                        if c.get("/health").status_code==200:return p
                    except httpx.HTTPError:pass
                    time.sleep(.1)
                stop(p);log.seek(0);raise RuntimeError(log.read())
            def stop(p):
                if p.poll() is None:p.terminate()
                p.wait(timeout=15)
            p=start()
            try:
                assert c.get("/health").raise_for_status().json()["catalog"]=={"restaurants":120,"dishes":3000}
                assert c.get("/").status_code==200
                def token():
                    return c.post("/api/eval/token",json={"diet":"veg","city":"Hyderabad","allergens":["peanut"],"budget":500}).raise_for_status().json()["token"]
                h={"Authorization":"Bearer "+token()};other={"Authorization":"Bearer "+token()}
                def chat(text,headers=h):
                    r=c.post("/api/genie/stream",json={"message":text},headers=headers).raise_for_status()
                    pairs=[(block.splitlines()[0][7:],json.loads(block.splitlines()[1][6:])) for block in r.text.strip().split("\n\n") if block.strip()]
                    assert pairs[-1][0]=="result",pairs[-1]
                    tools=[v["tool"] for name,v in pairs if name=="tool"]
                    out=pairs[-1][1]
                    print(out["kind"],tools,flush=True)
                    return out,tools
                out,tools=chat("Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts")
                assert out["kind"]=="preview" and {"search_restaurants","get_menu","add_to_cart","preview_order"}<=set(tools)
                cart=out["cart"]
                assert cart["total"]<=300 and cart["eta_minutes"]<=30
                assert all("peanut" not in i["allergens"] and i["veg_type"]=="veg" and i["spice_level"]>=3 for i in cart["items"])
                print("Eligible cart:",cart["total"],"INR,",cart["eta_minutes"],"min",flush=True)
                assert c.get("/api/orders",headers=h).json()==[]
                assert chat("yes",other)[0]["kind"]=="clarify"
                placed,tools=chat("yes");assert placed["kind"]=="placed" and "place_order" in tools
                o=placed["order"];order_id=o["order_id"]
                assert c.get("/api/orders",headers=h).raise_for_status().json()[0]["order_id"]==order_id
                assert c.get("/api/orders",headers=other).json()==[]
                stop(p)
                p=start()
                assert c.get("/api/orders",headers=h).raise_for_status().json()[0]["order_id"]==order_id
                print("PASS: actual MCP/SSE ordering, isolation, same-port restart and SQLite persistence",flush=True)
            finally:stop(p)

if __name__=="__main__":main()
