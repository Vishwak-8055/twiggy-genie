import time
from collections import OrderedDict,deque
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
class GuardMiddleware(BaseHTTPMiddleware):
    """Local single-worker abuse protection. Deployment still needs edge limits."""
    limits={"/api/auth/login":20,"/api/auth/signup":30,"/api/eval/token":160,"/api/genie/chat":180,"/api/genie/stream":180,"/api/genie/cart":180,"/api/genie/catalog":180,"/api/groups":60,"/api/groups/join":60}
    def __init__(self,app):
        super().__init__(app);self.buckets=OrderedDict()
    async def dispatch(self,request,call_next):
        limit=self.limits.get(request.url.path)
        if limit and request.method=="POST":
            key=(request.client.host if request.client else "unknown",request.url.path)
            now=time.monotonic()
            if key not in self.buckets:
                if len(self.buckets)>=4096:
                    for k,b in list(self.buckets.items()):
                        if b and b[-1]<=now-60:self.buckets.pop(k,None)
                if len(self.buckets)>=4096:return JSONResponse({"error":"RATE_LIMIT","message":"Try again later"},429,headers={"Retry-After":"60"})
                self.buckets[key]=deque()
            bucket=self.buckets[key]
            while bucket and bucket[0]<=now-60:bucket.popleft()
            if len(bucket)>=limit:return JSONResponse({"error":"RATE_LIMIT","message":"Too many requests; try again in a minute."},429,headers={"Retry-After":"60"})
            bucket.append(now);self.buckets.move_to_end(key)
            if len(self.buckets)>512:
                for k,b in list(self.buckets.items()):
                    if b and b[-1]<=now-60:self.buckets.pop(k,None)
        response=await call_next(request)
        response.headers.setdefault("X-Content-Type-Options","nosniff")
        response.headers.setdefault("Referrer-Policy","no-referrer")
        response.headers.setdefault("X-Frame-Options","DENY")
        response.headers.setdefault("Permissions-Policy","camera=(), geolocation=(self), microphone=(self)")
        if request.url.path=="/" or request.url.path.startswith("/assets/"):
            response.headers.setdefault("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if request.url.path.startswith("/api/") or request.url.path=="/mcp":response.headers.setdefault("Cache-Control","no-store")
        return response
