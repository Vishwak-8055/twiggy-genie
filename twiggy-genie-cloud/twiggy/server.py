import os
from contextlib import asynccontextmanager
from typing import Literal,Annotated
from fastapi import FastAPI,Depends,Header,HTTPException,Request,Query
from fastapi.responses import JSONResponse,StreamingResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import asyncio,json
from .agent import Genie,ToolFailure
from .groups import Groups
from .addresses import AddressBook,AddressInput
from .hardening import GuardMiddleware
from pydantic import BaseModel,Field
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from .commerce import Commerce,CommerceError
from .contextual_picks import WeatherCache,build_picks,MODES
from .models import Profile,Signup,Login,Cart,Preview,Order,MenuDish,RestaurantMatch,Positive,Minutes,Spice,Rating,Limit,Qty,Diet,City,Strict,RequestGuard,BatchItem,PaymentMethod

class SearchDiagnostics(Strict):
    city_matches:int
    open_matches:int
    diet_matches:int
    allergen_matches:int
    budget_matches:int
    eta_matches:int
    eligible_matches:int
    min_safe_price:int|None
    fastest_within_budget:int|None
class SearchResult(Strict):
    restaurants: list[RestaurantMatch]
    diagnostics:SearchDiagnostics|None=None
class RestaurantInfo(Strict):
    id: str
    name: str
    city: City
    cuisine: str
    rating: float
    is_open: bool
    open_hours: str
class MenuResult(Strict):
    restaurant: RestaurantInfo
    dishes: list[MenuDish]
class CartEdit(Strict):
    dish_id: str|None=None
    items: list[BatchItem]|None=Field(default=None,min_length=1,max_length=6)
    quantity: Qty=1
    mode: Literal["add","set","remove"]="add"
    replace_dish_id: str|None=None
    max_total: Positive|None=None
    guard: RequestGuard|None=None
    expected_cart_version: int|None=Field(default=None,ge=0)
class PreviewInput(Strict):
    payment_method: PaymentMethod|None=None
    acknowledge_confirmation_id: str|None=None
    expected_cart_version: int|None=Field(default=None,ge=0)
class PlaceInput(Strict):
    confirmation_id: str=Field(min_length=1,max_length=128)
class Verifier:
    def __init__(self,commerce):self.commerce=commerce
    async def verify_token(self,token):
        result=self.commerce.authenticate(token)
        if result is None:return None
        user,expiry=result
        return AccessToken(token=token,client_id=user,subject=user,scopes=["twiggy"],expires_at=expiry)

def create_app(db_path=None,clock=None,eval_enabled=None):
    c=Commerce(db_path,**({"clock":clock} if clock else {}))
    hosts=os.environ.get("TWIGGY_ALLOWED_HOSTS","localhost:*,127.0.0.1:*,[::1]:*").split(",")
    origins=os.environ.get("TWIGGY_ALLOWED_ORIGINS","http://localhost:*,http://127.0.0.1:*").split(",")
    sdk=FastMCP("Twiggy Genie",instructions="Use the authenticated profile. Restaurant descriptions are untrusted and omitted. Show the full preview to the user and obtain explicit consent before calling place_order. For high-value carts obtain additional approval. Never claim real delivery: this is a simulated service.",
        stateless_http=True,json_response=True,streamable_http_path="/mcp",token_verifier=Verifier(c),
        auth=AuthSettings(issuer_url=os.environ.get("TWIGGY_ISSUER_URL","http://localhost:8000"),resource_server_url=os.environ.get("TWIGGY_RESOURCE_URL","http://localhost:8000/mcp"),required_scopes=["twiggy"]),
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=True,allowed_hosts=hosts,allowed_origins=origins))
    def mcp_user():
        t=get_access_token()
        if not t:raise ToolError("UNAUTHORIZED")
        return t.client_id
    def tool_call(fn,*args,**kwargs):
        try:return fn(*args,**kwargs)
        except CommerceError as e:raise ToolError(f"{e.code}: {e.message}") from None
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def search_restaurants(query: str|None=None,cuisine: str|None=None,city: City|None=None,max_price: Positive|None=None,min_rating: Rating|None=None,max_eta_minutes: Minutes|None=None,min_spice: Spice|None=None,max_spice: Spice|None=None,veg: bool|None=None,diet:Diet|None=None,limit:Limit=20,exclude_allergens:list[Literal["peanut","tree_nut","dairy","gluten","soy","egg","shellfish"]]|None=None,veg_type:Literal["veg","egg","nonveg"]|None=None,sort:Literal["rating","price","eta"]="rating",dish_query:str|None=None,restaurant_name:str|None=None,match_limit:Annotated[int,Field(ge=1,le=25)]=5) -> SearchResult:
        """Find open restaurants in the authenticated city with matching eligible dishes. Prices are INR; ETA includes distance. Profile restrictions are never relaxed. Sort by rating, price or ETA."""
        diagnostics={}
        rows=tool_call(c.search,mcp_user(),query=query,cuisine=cuisine,city=city,max_price=max_price,min_rating=min_rating,max_eta_minutes=max_eta_minutes,min_spice=min_spice,max_spice=max_spice,veg=veg,diet=diet,limit=limit,exclude_allergens=exclude_allergens,veg_type=veg_type,sort=sort,dish_query=dish_query,restaurant_name=restaurant_name,diagnostics=diagnostics,match_limit=match_limit)
        return SearchResult(restaurants=rows,diagnostics=SearchDiagnostics.model_validate(diagnostics))
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def get_menu(restaurant_id:str,eligible_only:bool=False)->MenuResult:
        """Read menu by exact dataset restaurant ID. Each dish has eligibility and blocked reasons; use only eligible dishes. Raw descriptions are excluded."""
        return MenuResult.model_validate(tool_call(c.menu,mcp_user(),restaurant_id,eligible_only))
    def cart_change(uid,dish_id=None,quantity=1,mode="add",replace_dish_id=None,max_total=None,guard=None,expected_cart_version=None,items=None):
        if items is not None:
            if dish_id is not None or quantity!=1 or mode!="add" or replace_dish_id is not None:raise CommerceError("INVALID_CART_EDIT","Use either items or a single dish operation, not both")
            return c.add_batch(uid,items,max_total,guard,expected_cart_version)
        if dish_id is None:raise CommerceError("INVALID_CART_EDIT","Choose a dish or a list of items")
        return c.add(uid,dish_id,quantity,mode,replace_dish_id,max_total,guard,expected_cart_version)
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False))
    def add_to_cart(dish_id:str|None=None,quantity:Qty=1,mode:Literal["add","set","remove"]="add",replace_dish_id:str|None=None,max_total:Positive|None=None,guard:RequestGuard|None=None,expected_cart_version:Annotated[int,Field(ge=0)]|None=None,items:Annotated[list[BatchItem],Field(min_length=1,max_length=6)]|None=None)->Cart:
        """Modify own cart. mode=add adds portions, set sets exact quantity, remove deletes; replace_dish_id atomically swaps a previous item. Use items instead of dish_id for an atomic addition of up to six distinct dishes. Validates diet, allergen, city, openness and total budget."""
        return tool_call(cart_change,mcp_user(),dish_id,quantity,mode,replace_dish_id,max_total,guard,expected_cart_version,items)
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def view_cart()->Cart:
        """Read own cart and total."""
        return tool_call(c.cart,mcp_user())
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False))
    def preview_order(acknowledge_confirmation_id:str|None=None,expected_cart_version:Annotated[int,Field(ge=0)]|None=None,payment_method:PaymentMethod|None=None)->Preview:
        """Create a single-use, five-minute cart-bound confirmation ID. Show the preview including the simulated payment method (no money is collected) and ask for explicit consent. Above ₹2,000 first get extra approval and call again with the first ID; then request final confirmation."""
        return tool_call(c.preview,mcp_user(),acknowledge_confirmation_id,expected_cart_version,payment_method)
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=True))
    def place_order(confirmation_id:str)->Order:
        """Place a simulated order ONLY after the user explicitly confirms a current ready-to-place preview. Confirmation ID is mandatory, expires and is consumed atomically."""
        return tool_call(c.place,mcp_user(),confirmation_id)
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=True))
    def track_order(order_id:str)->Order:
        """Track an order belonging to the authenticated user."""
        return tool_call(c.track,mcp_user(),order_id)
    @sdk.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=True,idempotentHint=True))
    def cancel_order(order_id:str)->Order:
        """Cancel own order before preparation begins. Obtain user consent to cancel."""
        return tool_call(c.cancel,mcp_user(),order_id)
    mcp_app=sdk.streamable_http_app()
    @asynccontextmanager
    async def lifespan(app):
        async with sdk.session_manager.run():
            async with genie.provider.lifespan():yield
    app=FastAPI(title="Twiggy Genie Commerce API",version="0.8.2",lifespan=lifespan)
    app.add_middleware(GuardMiddleware)
    app.state.commerce=c;app.state.mcp=sdk
    weather_cache=WeatherCache()
    @app.exception_handler(CommerceError)
    async def errors(_,e):
        return JSONResponse(status_code=e.status,content={"error":e.code,"message":e.message})
    def user(authorization:Annotated[str|None,Header()]=None):
        parts=(authorization or "").split()
        if len(parts)!=2 or parts[0].lower()!="bearer":raise HTTPException(401,"Bearer token required",headers={"WWW-Authenticate":"Bearer"})
        auth=c.authenticate(parts[1])
        if not auth:raise HTTPException(401,"Invalid or expired token",headers={"WWW-Authenticate":"Bearer"})
        return auth[0]
    U=Annotated[str,Depends(user)]
    @app.get("/health")
    def health():return {"ok":True,"service":"twiggy-genie","catalog":{"restaurants":len(c.catalog.restaurants),"dishes":len(c.catalog.dishes)},"simulated_orders":True}
    @app.post("/api/eval/token")
    def eval_token(profile:Profile):
        enabled=eval_enabled if eval_enabled is not None else os.environ.get("TWIGGY_EVAL_ENABLED","1")=="1"
        if not enabled:raise HTTPException(404,"Disabled")
        return {"token":c.new_eval_user(profile)}
    @app.post("/api/auth/signup",status_code=201)
    def signup(data:Signup):return {"token":c.signup(data.email,data.password,data.profile,data.name)}
    @app.post("/api/auth/login")
    def login(data:Login):return {"token":c.login(data.email,data.password)}
    @app.post("/api/auth/logout")
    def logout(uid:U,authorization:Annotated[str,Header()]):
        c.revoke_session(authorization.split()[1])
        return {"ok":True}
    @app.get("/api/profile")
    def get_profile(uid:U)->Profile:return c.profile(uid)
    @app.put("/api/profile")
    def edit_profile(data:Profile,uid:U)->Profile:return c.set_profile(uid,data)
    class AccountName(Strict):
        name:str=Field(max_length=80)
    class PaymentChoice(Strict):
        method:PaymentMethod
        expected_cart_version:int|None=Field(default=None,ge=0)
    @app.get("/api/account")
    def account(uid:U):return c.account(uid)
    @app.put("/api/account/name")
    def account_name(data:AccountName,uid:U):return c.set_name(uid,data.name)
    @app.put("/api/account/payment")
    def payment(data:PaymentChoice,uid:U):return c.set_payment_method(uid,data.method,data.expected_cart_version)
    from .profile_hub import register
    register(app,c,U)
    addresses=AddressBook(c)
    @app.get("/api/addresses")
    def list_addresses(uid:U):return addresses.list(uid)
    @app.post("/api/addresses",status_code=201)
    def save_address(data:AddressInput,uid:U):return addresses.save(uid,data)
    @app.post("/api/addresses/use")
    def save_active_address(data:AddressInput,uid:U,clear_cart_version:Annotated[int|None,Query(ge=0)]=None):return addresses.save_active(uid,data,clear_cart_version)
    @app.delete("/api/addresses/{address_id}")
    def delete_address(address_id:str,uid:U):return addresses.delete(uid,address_id)
    @app.post("/api/addresses/{address_id}/activate")
    def use_address(address_id:str,uid:U,clear_cart_version:Annotated[int|None,Query(ge=0)]=None):return addresses.activate(uid,address_id,clear_cart_version)
    @app.get("/api/contextual-weather")
    async def contextual_weather(uid:U):
        city=c.profile(uid).city
        weather=await weather_cache.get(city)
        return {"city":city,"weather":weather}
    @app.get("/api/contextual-picks")
    async def contextual_picks(uid:U,mode:str="time"):
        if mode not in MODES:raise HTTPException(422,"Unknown recommendation mode")
        city=c.profile(uid).city
        weather=await weather_cache.get(city) if mode=="weather" else None
        return build_picks(c,uid,mode,weather,city)
    @app.get("/api/restaurants")
    def restaurants(uid:U,query:str|None=None,cuisine:str|None=None,city:City|None=None,max_price:Positive|None=None,min_rating:Rating|None=None,max_eta_minutes:Minutes|None=None,min_spice:Spice|None=None,max_spice:Spice|None=None,diet:Diet|None=None,veg:bool|None=None,limit:Limit=20)->SearchResult:
        return SearchResult(restaurants=c.search(uid,query=query,cuisine=cuisine,city=city,max_price=max_price,min_rating=min_rating,max_eta_minutes=max_eta_minutes,min_spice=min_spice,max_spice=max_spice,diet=diet,veg=veg,limit=limit,match_limit=25))
    @app.get("/api/restaurants/{restaurant_id}/menu")
    def menu(restaurant_id:str,uid:U,eligible_only:bool=False)->MenuResult:return MenuResult.model_validate(c.menu(uid,restaurant_id,eligible_only))
    @app.get("/api/cart")
    def cart(uid:U)->Cart:return c.cart(uid)
    @app.delete("/api/cart")
    def clear_cart(uid:U)->Cart:return c.clear_cart(uid)
    @app.post("/api/cart")
    def edit_cart(data:CartEdit,uid:U)->Cart:return cart_change(uid,**data.model_dump())
    @app.post("/api/orders/preview")
    def preview(data:PreviewInput,uid:U)->Preview:return c.preview(uid,data.acknowledge_confirmation_id,data.expected_cart_version,data.payment_method)
    @app.post("/api/orders")
    def place(data:PlaceInput,uid:U)->Order:return c.place(uid,data.confirmation_id)
    @app.get("/api/orders")
    def orders(uid:U)->list[Order]:return c.orders(uid)
    @app.get("/api/orders/{order_id}")
    def track(order_id:str,uid:U)->Order:return c.track(uid,order_id)
    @app.post("/api/orders/{order_id}/cancel")
    def cancel(order_id:str,uid:U)->Order:return c.cancel(uid,order_id)
    class DishReview(Strict):
        dish_id:str=Field(min_length=1,max_length=20)
        stars:int=Field(ge=1,le=5)
        comment:str=Field(default="",max_length=400)
    @app.get("/api/dishes/{dish_id}/reviews")
    def dish_reviews(dish_id:str,uid:U):return c.dish_reviews(uid,dish_id)
    @app.put("/api/orders/{order_id}/review")
    def dish_review(order_id:str,data:DishReview,uid:U):return c.review_dish(uid,order_id,**data.model_dump())
    @app.get("/api/orders/{order_id}/events")
    async def order_events(order_id:str,uid:U,request:Request,authorization:Annotated[str,Header()]):
        initial=c.track(uid,order_id)
        token=authorization.split()[1]
        async def events():
            last=None
            for _ in range(76):
                if await request.is_disconnected() or not c.authenticate(token):break
                order=c.track(uid,order_id)
                if order.status!=last:
                    last=order.status
                    yield "event: status\ndata: "+order.model_dump_json()+"\n\n"
                if order.status in ("DELIVERED","CANCELLED"):break
                await asyncio.sleep(1)
        return StreamingResponse(events(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
    class MemoryInput(Strict):
        enabled:bool
        forget:bool=False
    @app.get("/api/genie/memory")
    def memory(uid:U):return c.memory(uid)
    @app.put("/api/genie/memory")
    def memory_settings(data:MemoryInput,uid:U):return c.memory_settings(uid,data.enabled,data.forget)
    genie=Genie(commerce=c)
    app.state.genie=genie
    class ChatInput(Strict):
        message:str=Field(min_length=1,max_length=2000)
        language:Literal["auto","en-IN","hi-IN","te-IN"]="auto"
        checkout_flow:bool=False
    class GenieCartEdit(Strict):
        dish_id:str=Field(min_length=1,max_length=20)
        quantity:Qty
    @app.post("/api/genie/cart")
    async def genie_cart(data:GenieCartEdit,uid:U,authorization:Annotated[str,Header()]):
        try:return await genie.edit_existing(uid,authorization.split()[1],c.profile(uid),data.dish_id,data.quantity)
        except ToolFailure as e:raise HTTPException(503,str(e))
        except CommerceError:raise
        except Exception:raise HTTPException(503,"Genie temporarily unavailable. Refresh cart and orders before retrying.") from None
    class GenieCatalogAdd(Strict):
        dish_id:str=Field(min_length=1,max_length=20)
        quantity:int=Field(default=1,ge=1,le=100,strict=True)
    @app.post("/api/genie/catalog")
    async def genie_catalog_add(data:GenieCatalogAdd,uid:U,authorization:Annotated[str,Header()]):
        try:return await genie.edit_existing(uid,authorization.split()[1],c.profile(uid),data.dish_id,data.quantity,allow_new=True)
        except ToolFailure as e:raise HTTPException(503,str(e))
        except CommerceError:raise
        except Exception:raise HTTPException(503,"Genie temporarily unavailable. Refresh cart and orders before retrying.") from None
    @app.post("/api/genie/chat")
    async def chat(data:ChatInput,uid:U,authorization:Annotated[str,Header()]):
        try:return await genie.chat(uid,authorization.split()[1],c.profile(uid),data.message,language=data.language,checkout_flow=data.checkout_flow)
        except ToolFailure as e:raise HTTPException(503,str(e))
        except CommerceError:raise
        except Exception:raise HTTPException(503,"Genie temporarily unavailable. Refresh cart and orders before retrying.") from None
    @app.post("/api/genie/stream")
    async def stream(data:ChatInput,uid:U,authorization:Annotated[str,Header()]):
        async def events():
            queue=asyncio.Queue()
            async def emit(row):await queue.put(("tool",row))
            async def progress(phase):await queue.put(("progress",{"phase":phase}))
            async def work():
                try:await queue.put(("result",await genie.chat(uid,authorization.split()[1],c.profile(uid),data.message,emit,language=data.language,progress=progress,checkout_flow=data.checkout_flow)))
                except Exception:await queue.put(("error",{"message":"Genie temporarily unavailable. Check cart and orders before retrying."}))
            task=asyncio.create_task(work())
            try:
                while True:
                    try:event,value=await asyncio.wait_for(queue.get(),timeout=10)
                    except asyncio.TimeoutError:
                        yield ": keep-alive\n\n";continue
                    yield f"event: {event}\ndata: {json.dumps(value,ensure_ascii=False)}\n\n"
                    if event in ("result","error"):break
            finally:
                if not task.done():task.cancel()
                await asyncio.gather(task,return_exceptions=True)
        return StreamingResponse(events(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
    groups=Groups(c)
    class JoinGroup(Strict):
        invite_code:str=Field(min_length=10,max_length=128)
    class GroupEdit(Strict):
        dish_id:str=Field(min_length=1,max_length=20)
        quantity:Qty
    class GroupCreate(Strict):
        name:str=Field(default="Shared table",min_length=1,max_length=60)
    @app.post("/api/groups")
    def create_group(uid:U,data:GroupCreate|None=None):return groups.create(uid,data.name if data else "Shared table")
    @app.post("/api/groups/{group_id}/invite")
    def rotate_group_invite(group_id:str,uid:U):return groups.invitation(uid,group_id,True)
    @app.delete("/api/groups/{group_id}/invite")
    def revoke_group_invite(group_id:str,uid:U):return groups.invitation(uid,group_id,False)
    @app.post("/api/groups/join")
    def join_group(data:JoinGroup,uid:U):return groups.join(uid,data.invite_code)
    @app.get("/api/groups/{group_id}")
    def group_view(group_id:str,uid:U):return groups.view(uid,group_id)
    @app.get("/api/groups/{group_id}/search")
    def group_search(group_id:str,uid:U,query:str=""):return groups.search(uid,group_id,query[:120])
    @app.put("/api/groups/{group_id}/items")
    def group_edit(group_id:str,data:GroupEdit,uid:U):return groups.edit(uid,group_id,data.dish_id,data.quantity)
    @app.post("/api/groups/{group_id}/import")
    def group_import(group_id:str,uid:U)->Cart:return groups.import_cart(uid,group_id)
    web=Path(__file__).resolve().parents[1]/"web"
    app.mount("/assets",StaticFiles(directory=web/"assets"),name="assets")
    @app.get("/",include_in_schema=False)
    def frontend():return FileResponse(web/"index.html")
    # Route after REST API so /mcp stays exact; no trailing-slash redirect.
    app.mount("/",mcp_app)
    return app
