"""One reproducible release command. All default tests use isolated DBs and no LLM.
Opt-in live and remote tests use supplied deployment and provider quota only."""
import argparse,json,time,subprocess,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--browser",action="store_true",help="Require actual Chromium test (Playwright + installed browser)")
    p.add_argument("--live",action="store_true",help="Require live provider on localhost:8000; consumes quota")
    p.add_argument("--remote",help="Require public HTTPS MCP acceptance; creates one isolated simulated order")
    a=p.parse_args()
    env=os.environ|{"GENIE_API_KEY":"","GENIE_MODEL":""}
    steps=[
        ("Core + official 40 + restart persistence",["-m","scripts.certify"]+(["--browser"] if a.browser else [])),
        ("Account and payment",["-m","scripts.atlas_regression"]),
        ("Photo and UI DOM",["-m","scripts.visual_regression"]),
        ("Numbered results and atomic basket",["-m","scripts.continuum_regression"]),
        ("Complete catalogue safety oracle",["-m","scripts.stress_genie"]),
        ("All-city/diet MCP conversation matrix",["-m","scripts.stress_mcp_conversations"]),
        ("Independent eight-tool MCP acceptance",["-m","scripts.release_acceptance"]),
        ("Official catalogue feasibility",["-m","scripts.official_feasibility"]),
        ("Voice state machine",["node","scripts/genie_voice_smoke.js"]),
        ("Crown address and payment workflow",["-m","scripts.crown_regression"]),
    ]
    results=[]
    def run(name,cmd,test_env):
        start=time.perf_counter();print("\n==",name,"==",flush=True)
        try:r=subprocess.run(cmd,cwd=ROOT,env=test_env,check=False);code=r.returncode
        except OSError as exc:print(str(exc));code=1
        results.append({"check":name,"status":"PASS" if not code else "FAIL","seconds":round(time.perf_counter()-start,2)})
    for name,args in steps:run(name,args if args[0]=="node" else [sys.executable,*args],env)
    if not a.browser:results.append({"check":"Actual browser rendering","status":"NOT RUN"})
    if a.live:
        for name,args in [("Live model constraints",["-m","scripts.certify","--live"]),("Live contextual conversation",["-m","scripts.certify","--live-conversation"]),("Live Hindi and Telugu",["-m","scripts.live_languages"])]:
            run(name,[sys.executable,*args],os.environ.copy())
    else:results.append({"check":"Live provider","status":"NOT RUN"})
    if a.remote:run("Public HTTPS MCP",[sys.executable,"-m","scripts.release_acceptance","--base",a.remote],env)
    else:results.append({"check":"Public HTTPS MCP","status":"NOT RUN"})
    results.append({"check":"Physical microphone and speaker","status":"MANUAL REQUIRED"})
    print(json.dumps({"release_checks":results,"note":"PASS on the local suite is not production certification. Strict official score and optional gates are reported separately."},indent=2))
    if any(r["status"]=="FAIL" for r in results):raise SystemExit(1)
if __name__=="__main__":main()
