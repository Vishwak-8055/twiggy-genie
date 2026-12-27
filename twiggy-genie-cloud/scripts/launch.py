"""Safe single-process local launcher. Optional private, in-memory model configuration."""
import argparse,getpass,os,socket,threading,time,webbrowser
from pathlib import Path
import httpx,uvicorn
ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser();parser.add_argument("--llm",action="store_true");parser.add_argument("--no-browser",action="store_true");parser.add_argument("--port",type=int,default=8000);parser.add_argument("--host",choices=["127.0.0.1","0.0.0.0"],default="0.0.0.0" if os.getenv("CODESPACES")=="true" else "127.0.0.1");args=parser.parse_args()
    os.chdir(ROOT)
    if args.llm:
        model=os.getenv("GENIE_MODEL") or input("Your available OpenAI-compatible model ID: ").strip()
        key=os.getenv("GENIE_API_KEY") or getpass.getpass("Provider API key (hidden; not saved): ").strip()
        if model and key:
            os.environ["GENIE_MODEL"]=model;os.environ["GENIE_API_KEY"]=key
        else:print("No model configured. Using the local intelligence engine.")
    if not 1<=args.port<=65535:parser.error("port must be 1–65535")
    # Hold the actual listener for Uvicorn; no preflight-bind race.
    listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    try:
        if os.name=="nt" and hasattr(socket,"SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        elif os.name!="nt":
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        listener.bind((args.host,args.port))
    except OSError as exc:
        listener.close()
        raise SystemExit(f"Could not bind local port {args.port}: {exc}. Try --port 8001.") from exc
    base=f"http://127.0.0.1:{args.port}"
    os.environ["TWIGGY_MCP_URL"]=base+"/mcp";os.environ["TWIGGY_RESOURCE_URL"]=base+"/mcp";os.environ["TWIGGY_ISSUER_URL"]=base
    if not args.no_browser:
        def open_when_ready():
            for _ in range(60):
                try:
                    if httpx.get(base+"/health",timeout=.5,trust_env=False).status_code==200:
                        webbrowser.open(base);return
                except httpx.HTTPError:pass
                time.sleep(.5)
        threading.Thread(target=open_when_ready,daemon=True).start()
    print("Twiggy Genie:",base,"(simulated commerce only; Ctrl+C stops server)")
    if args.host=="0.0.0.0":print("Codespace: forward the chosen port privately. Do not make the preview public.")
    try:
        uvicorn.Server(uvicorn.Config("twiggy.main:app",host=args.host,port=args.port,workers=1)).run(sockets=[listener])
    finally:
        listener.close()
if __name__=="__main__":main()
