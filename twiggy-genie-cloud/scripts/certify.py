"""Reproducible, isolated certification. Existing user DB and credentials are not used.
Optional --live checks a private localhost instance (one provider request, no order)."""
import argparse, json, os, shutil, socket, subprocess, sys, tempfile, time
from pathlib import Path
import httpx
from scripts.evaluate import run

ROOT=Path(__file__).resolve().parents[1]
def live():
    base="http://127.0.0.1:8000"
    with httpx.Client(base_url=base,timeout=90,trust_env=False) as c:
        c.get("/health").raise_for_status()
        token=c.post("/api/eval/token",json={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":300}).raise_for_status().json()["token"]
        h={"Authorization":"Bearer "+token}
        try:
            result=c.post("/api/genie/chat",headers=h,json={"message":"Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts"}).raise_for_status().json()
            cart=c.get("/api/cart",headers=h).raise_for_status().json()
            print("Live model:",result["parser"],"Kind:",result["kind"],"Total:",cart["total"],"ETA:",cart["eta_minutes"],"Provider error:",result.get("provider_error"))
            print("Decision:",result.get("message",""))
            print("Effective constraints:",json.dumps(result.get("active_constraints",{}),ensure_ascii=False))
            print("MCP tools:",[(row.get("tool"),row.get("ok")) for row in result.get("trace",[])])
            assert result["parser"]=="llm","Actual provider did not complete successfully. Fallback is not a live model pass."
            assert result["kind"]=="preview" and cart["items"] and cart["total"]<=300 and cart["eta_minutes"]<=30,"Provider interpreted the request but did not produce an eligible preview. See sanitized decision above."
            assert all(x["veg_type"]=="veg" and "peanut" not in x["allergens"] and x["spice_level"]>=4 for x in cart["items"])
            assert c.get("/api/orders",headers=h).raise_for_status().json()==[]
            print("PASS: one live-model request, real MCP cart preview, constraints, no order placed.")
        finally:
            c.delete("/api/cart",headers=h).raise_for_status()
            c.post("/api/auth/logout",headers=h).raise_for_status()
def live_conversation():
    """Live provider interpretation + fast deterministic selection, isolated user, no checkout."""
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=90,trust_env=False) as c:
        c.get("/health").raise_for_status()
        token=c.post("/api/eval/token",json={"city":"Hyderabad","diet":"veg","allergens":["peanut"],"budget":500}).raise_for_status().json()["token"]
        h={"Authorization":"Bearer "+token}
        def ask(message,require_model=True):
            out=c.post("/api/genie/chat",headers=h,json={"message":message}).raise_for_status().json()
            print("Model:",out["parser"],"Kind:",out["kind"],"Error:",out.get("provider_error"),flush=True)
            print("Decision:",out["message"],flush=True)
            print("Actual MCP:",[(x["tool"],x["ok"]) for x in out["trace"]],flush=True)
            if require_model:assert out["parser"]=="llm","Provider unavailable or fallback; not a live model pass."
            else:assert out["parser"] in ("llm","local"),"Selection did not complete."
            return out
        try:
            out=ask("Before I choose, compare a dosa and idli for me without peanuts, under ₹500.")
            assert out["kind"]=="cart" and len(out["alternatives"])==2 and not out["cart"]["items"]
            choice=out["alternatives"][1]
            out=ask("I'll take the second one.",require_model=False)
            assert out["kind"]=="preview" and out["cart"]["items"][0]["dish_id"]==choice["dish_id"]
            original=out["cart"]
            assert original["total"]<=500 and all(x["veg_type"]=="veg" and "peanut" not in x["allergens"] for x in original["items"])
            facts=ask("What allergen labels are listed on my choice?")
            assert facts["kind"]=="cart" and choice["name"] in facts["message"]
            assert c.get("/api/cart",headers=h).raise_for_status().json()["items"]==original["items"]
            assert c.get("/api/orders",headers=h).raise_for_status().json()==[]
            print("PASS: live contextual model, comparison, selection, grounded follow-up, no order.",flush=True)
        finally:
            c.delete("/api/cart",headers=h).raise_for_status()
            c.post("/api/auth/logout",headers=h).raise_for_status()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--live",action="store_true",help="one actual provider request against private localhost:8000; may consume provider quota")
    ap.add_argument("--live-conversation",action="store_true",help="live contextual provider checks and fast selection on localhost:8000; no order; consumes provider quota")
    ap.add_argument("--browser",action="store_true",help="also run actual browser smoke if Playwright and Chromium are installed")
    ap.add_argument("--output",type=Path,help="optional isolated eval report destination; must not already exist")
    args=ap.parse_args();os.chdir(ROOT)
    if args.live_conversation:
        live_conversation();return
    if args.live:
        live();return
    with tempfile.TemporaryDirectory(prefix="twiggy-certify-") as tmp:
        env=os.environ|{"GENIE_API_KEY":"","GENIE_MODEL":"","TWIGGY_DB":str(Path(tmp)/"cert.sqlite3"),"TWIGGY_EVAL_ENABLED":"1"}
        print("1/4 Unit, REST, group, concurrency and real MCP integration tests",flush=True)
        subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-q"],env=env,check=True)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1",0));port=listener.getsockname()[1]
        base=f"http://127.0.0.1:{port}"
        with open(Path(tmp)/"server.log","w+") as log:
            process=subprocess.Popen([sys.executable,"-m","scripts.launch","--no-browser","--host","127.0.0.1","--port",str(port)],env=env,stdout=log,stderr=log)
            try:
                for _ in range(100):
                    if process.poll() is not None:break
                    try:
                        if httpx.get(base+"/health",timeout=.5,trust_env=False).status_code==200:break
                    except httpx.HTTPError:pass
                    time.sleep(.1)
                else:raise RuntimeError("Isolated server timed out")
                if process.poll() is not None:
                    log.seek(0);raise RuntimeError(log.read())
                print("2/4 All official intents, including confirmed checkout where eligible",flush=True)
                result=run(base)
                print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2),flush=True)
                for x in result["cases"]:
                    if not x["success"]:print("STRICT FAIL",x["id"],"absent exact match:",x["catalog_absence_proven"],flush=True)
                if args.output:
                    with args.output.open("x",encoding="utf-8") as file:json.dump(result,file,indent=2,ensure_ascii=False)
                assert result["count"]==40 and result["constraint_violations"]==0
                # Unavailable catalog cases are disclosed, never silently marked official passes.
                assert all(x["success"] or x["safe_unavailable_handling"] for x in result["cases"]),"Unexpected eval failure"
                print("3/4 UI logic with actual HTTP and MCP",flush=True)
                if shutil.which("node"):
                    subprocess.run(["node","scripts/atelier_dom_smoke.js",base],check=True,env=env)
                else:print("SKIPPED: Node unavailable; no automatic install.")
                if args.browser:subprocess.run([sys.executable,"-m","scripts.browser_smoke","--base",base],env=env,check=True)
                else:print("SKIPPED: pixel-level browser test (--browser opt-in).")
            finally:
                if process.poll() is None:process.terminate()
                try:process.wait(timeout=15)
                except subprocess.TimeoutExpired:process.kill();process.wait()
        print("4/4 Simulated ordering and persistence after service restart",flush=True)
        subprocess.run([sys.executable,"-m","scripts.live_smoke"],env=env,check=True)
        print("PASS: regression certification finished. Review strict official score and skipped checks individually.",flush=True)
if __name__=="__main__":main()
