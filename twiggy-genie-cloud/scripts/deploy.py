"""Container start; public base must be an explicitly configured HTTPS origin."""
import os
from urllib.parse import urlsplit
import uvicorn
port=int(os.getenv("PORT","8000"))
base=(os.getenv("PUBLIC_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
if os.getenv("RENDER")=="true" and not base:raise SystemExit("Render public URL unavailable; set PUBLIC_BASE_URL explicitly.")
if base:
    parts=urlsplit(base)
    if parts.scheme!="https" or not parts.hostname or parts.path or parts.query or parts.fragment or parts.username:raise SystemExit("PUBLIC_BASE_URL must be a public HTTPS origin, e.g. https://your-host.example")
    os.environ["TWIGGY_RESOURCE_URL"]=base+"/mcp"
    os.environ["TWIGGY_ISSUER_URL"]=base
    os.environ["TWIGGY_ALLOWED_ORIGINS"]=base
    os.environ["TWIGGY_ALLOWED_HOSTS"]=parts.netloc+","+parts.hostname+":*,127.0.0.1:*,localhost:*"
else:
    os.environ.setdefault("TWIGGY_ALLOWED_HOSTS","127.0.0.1:*,localhost:*")
os.environ["TWIGGY_MCP_URL"]=f"http://127.0.0.1:{port}/mcp"
uvicorn.run("twiggy.main:app",host="0.0.0.0",port=port,workers=1,proxy_headers=False)
