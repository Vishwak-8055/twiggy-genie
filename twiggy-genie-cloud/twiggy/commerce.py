import hashlib,hmac,json,os,secrets,sqlite3,time,uuid
from contextlib import contextmanager
from pathlib import Path
from .models import Profile,Cart,CartItem,Preview,Order,RequestGuard
from .catalog import Catalog

class CommerceError(Exception):
    def __init__(self,code,message,status=400):
        self.code,self.message,self.status=code,message,status
        super().__init__(message)

def fail(code,message,status=400):raise CommerceError(code,message,status)
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def password_hash(password,salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+"$"+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()

SCHEMA="""
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE,password_hash TEXT,profile TEXT NOT NULL,cart_version INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),expires_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS cart_items(user_id TEXT REFERENCES users(id),dish_id TEXT NOT NULL,qty INTEGER NOT NULL CHECK(qty BETWEEN 1 AND 100),PRIMARY KEY(user_id,dish_id));
CREATE TABLE IF NOT EXISTS confirmations(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),cart_version INTEGER NOT NULL,snapshot_hash TEXT NOT NULL,expires_at INTEGER NOT NULL,ready INTEGER NOT NULL CHECK(ready IN (0,1)),used INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),created_at REAL NOT NULL,snapshot TEXT NOT NULL,city TEXT NOT NULL,address TEXT NOT NULL,cancelled INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS memory_settings(user_id TEXT PRIMARY KEY REFERENCES users(id),enabled INTEGER NOT NULL DEFAULT 1,since REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS group_checkout(user_id TEXT PRIMARY KEY REFERENCES users(id),group_id TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS genie_context(user_id TEXT PRIMARY KEY REFERENCES users(id),constraints TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS orders_user ON orders(user_id,created_at);
CREATE INDEX IF NOT EXISTS confirmations_user ON confirmations(user_id);
"""
class Commerce:
    def __init__(self,db_path=None,clock=time.time):
        self.db_path=str(db_path or os.environ.get("TWIGGY_DB","twiggy.sqlite3"))
        self.clock=clock;self.catalog=Catalog()
        Path(self.db_path).parent.mkdir(parents=True,exist_ok=True)
        with self.tx() as db:
            db.executescript(SCHEMA)
    @contextmanager
    def tx(self,write=False):
        db=sqlite3.connect(self.db_path,timeout=10,isolation_level=None)
        db.row_factory=sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
            db.commit()
        except BaseException:
            db.rollback();raise
        finally:db.close()
    def _new_token(self,db,user,ttl=86400*7):
        token=secrets.token_urlsafe(32);expiry=int(self.clock())+ttl
        db.execute("INSERT INTO sessions VALUES(?,?,?)",(digest(token),user,expiry))
        return token
    def new_eval_user(self,profile):
        with self.tx(True) as db:
            user=uuid.uuid4().hex
            db.execute("INSERT INTO users(id,profile) VALUES(?,?)",(user,profile.model_dump_json()))
            return self._new_token(db,user,86400)
    def signup(self,email,password,profile):
        user=uuid.uuid4().hex
        pw=password_hash(password)
        with self.tx(True) as db:
            try:db.execute("INSERT INTO users(id,email,password_hash,profile) VALUES(?,?,?,?)",(user,email.casefold(),pw,profile.model_dump_json()))
            except sqlite3.IntegrityError:fail("ACCOUNT_EXISTS","Account already exists",409)
            return self._new_token(db,user)
    def login(self,email,password):
        with self.tx() as db:
            row=db.execute("SELECT id,password_hash FROM users WHERE email=?",(email.casefold(),)).fetchone()
        stored=row["password_hash"] if row else "0"*32+"$"+"0"*128
        actual=password_hash(password,stored.split("$")[0])
        if not hmac.compare_digest(stored,actual) or not row:fail("INVALID_CREDENTIALS","Invalid email or password",401)
        with self.tx(True) as db:return self._new_token(db,row["id"])
    def authenticate(self,token):
        if not token or len(token)>128:return None
        with self.tx() as db:
            row=db.execute("SELECT user_id,expires_at FROM sessions WHERE token_hash=? AND expires_at>?",(digest(token),int(self.clock()))).fetchone()
            return (row["user_id"],row["expires_at"]) if row else None
    def _user(self,db,user):
        row=db.execute("SELECT * FROM users WHERE id=?",(user,)).fetchone()
        if not row:fail("UNAUTHORIZED","Unknown user",401)
        return row
    def _profile(self,db,user):return Profile.model_validate_json(self._user(db,user)["profile"])
    def profile(self,user):
        with self.tx() as db:return self._profile(db,user)
    def set_profile(self,user,p):
        with self.tx(True) as db:
            self._user(db,user)
            # Explicit profile update resets cart to prevent old constraints surviving.
            db.execute("DELETE FROM cart_items WHERE user_id=?",(user,))
            db.execute("DELETE FROM genie_context WHERE user_id=?",(user,))
            db.execute("DELETE FROM group_checkout WHERE user_id=?",(user,))
            db.execute("UPDATE users SET profile=?,cart_version=cart_version+1 WHERE id=?",(p.model_dump_json(),user))
            return p
    def search(self,user,**kw):
        p=self.profile(user);return self.catalog.search(p,**kw)
    def menu(self,user,restaurant_id,eligible_only=False):
        p=self.profile(user);r=self.catalog.restaurants.get(restaurant_id)
        if not r or r.city!=p.city:fail("NOT_FOUND","Restaurant not found in your city",404)
        items=[self.catalog.menu_dish(d,p) for d in self.catalog.menus[r.id]]
        return {"restaurant":self.catalog.public_restaurant(r),"dishes":[d.model_dump() for d in items if d.eligible or not eligible_only]}
    def _cart(self,db,user):
        u=self._user(db,user);p=Profile.model_validate_json(u["profile"]);items=[]
        for x in db.execute("SELECT dish_id,qty FROM cart_items WHERE user_id=? ORDER BY dish_id",(user,)):
            d=self.catalog.dishes[x["dish_id"]];r=self.catalog.restaurants[d.restaurant_id]
            items.append(CartItem(dish_id=d.id,restaurant_id=r.id,restaurant_name=r.name,name=d.name,quantity=x["qty"],unit_price=d.price,line_total=d.price*x["qty"],spice_level=d.spice_level,eta_minutes=self.catalog.eta(d,p),veg_type=d.veg_type,allergens=d.allergens,jain_friendly=d.jain_friendly))
        return Cart(items=items,total=sum(x.line_total for x in items),eta_minutes=max((x.eta_minutes for x in items),default=0),budget=p.budget,version=u["cart_version"])
    def cart(self,user):
        with self.tx() as db:return self._cart(db,user)
    def clear_cart(self,user):
        with self.tx(True) as db:
            self._user(db,user)
            db.execute("DELETE FROM cart_items WHERE user_id=?",(user,))
            db.execute("DELETE FROM group_checkout WHERE user_id=?",(user,))
            db.execute("DELETE FROM genie_context WHERE user_id=?",(user,))
            db.execute("UPDATE users SET cart_version=cart_version+1 WHERE id=?",(user,))
            return self._cart(db,user)
    def _validate_cart(self,db,user,cart):
        p=self._profile(db,user)
        for item in cart.items:
            reasons=self.catalog.blocked(self.catalog.dishes[item.dish_id],p)
            if reasons:fail("CONSTRAINT_VIOLATION","Dish "+item.dish_id+" blocked: "+", ".join(reasons))
        bound=db.execute("SELECT group_id FROM group_checkout WHERE user_id=?",(user,)).fetchone()
        if bound:
            members=[self._profile(db,r["user_id"]) for r in db.execute("SELECT user_id FROM group_members WHERE group_id=?",(bound["group_id"],))]
            for item in cart.items:
                if any(self.catalog.blocked(self.catalog.dishes[item.dish_id],member) for member in members):fail("GROUP_CONSTRAINT","Cart violates a current group participant restriction.")
        if cart.total>p.budget:fail("BUDGET_EXCEEDED",f"Total ₹{cart.total} exceeds profile budget ₹{p.budget}. Update budget with explicit user consent.")
        return p
    def add(self,user,dish_id,quantity=1,mode="add",replace_dish_id=None,max_total=None,guard=None):
        if type(quantity) is not int or not 0<=quantity<=100:fail("INVALID_QUANTITY","Quantity must be 0–100")
        if mode not in {"add","set","remove"}:fail("INVALID_MODE","Unknown cart operation")
        if mode=="add" and quantity==0:fail("INVALID_QUANTITY","Add requires a positive quantity")
        with self.tx(True) as db:
            p=self._profile(db,user)
            d=self.catalog.dishes.get(dish_id)
            if not d:fail("NOT_FOUND","Dish not found",404)
            if replace_dish_id:
                if replace_dish_id==dish_id:fail("INVALID_REPLACEMENT","Choose a different dish")
                if not db.execute("DELETE FROM cart_items WHERE user_id=? AND dish_id=?",(user,replace_dish_id)).rowcount:fail("NOT_FOUND","Dish to replace not in your cart",404)
            row=db.execute("SELECT qty FROM cart_items WHERE user_id=? AND dish_id=?",(user,dish_id)).fetchone()
            old=row["qty"] if row else 0
            new=old+quantity if mode=="add" else (0 if mode=="remove" else quantity)
            if new>100:fail("INVALID_QUANTITY","Maximum 100 portions per dish")
            if new:
                reasons=self.catalog.blocked(d,p)
                if reasons:fail("CONSTRAINT_VIOLATION","Dish not allowed: "+", ".join(reasons))
                db.execute("INSERT INTO cart_items VALUES(?,?,?) ON CONFLICT(user_id,dish_id) DO UPDATE SET qty=excluded.qty",(user,dish_id,new))
            else:db.execute("DELETE FROM cart_items WHERE user_id=? AND dish_id=?",(user,dish_id))
            db.execute("UPDATE users SET cart_version=cart_version+1 WHERE id=?",(user,))
            cart=self._cart(db,user);self._validate_cart(db,user,cart)
            if not cart.items:db.execute("DELETE FROM group_checkout WHERE user_id=?",(user,))
            if max_total is not None and cart.total>max_total:fail("REQUEST_BUDGET_EXCEEDED","Cart exceeds requested total")
            if guard is not None:
                g=guard if isinstance(guard,RequestGuard) else RequestGuard.model_validate(guard)
                for item in cart.items:
                    dish=self.catalog.dishes[item.dish_id]
                    listed=set(dish.allergens)|({"egg"} if dish.veg_type=="egg" else set())
                    if (listed&set(g.allergens)
                        or g.diet in ("veg","jain") and dish.veg_type!="veg"
                        or g.diet=="jain" and not dish.jain_friendly
                        or g.diet=="eggetarian" and dish.veg_type=="nonveg"
                        or g.max_eta_minutes is not None and item.eta_minutes>g.max_eta_minutes
                        or g.min_spice is not None and dish.spice_level<g.min_spice
                        or g.max_spice is not None and dish.spice_level>g.max_spice):
                        fail("REQUEST_CONSTRAINT_VIOLATION","Cart conflicts with current request")
            return cart
    def _snapshot(self,cart,p):
        return digest(json.dumps({"cart":cart.model_dump(),"profile":p.model_dump()},sort_keys=True,separators=(",",":")))
    def _confirmation(self,db,user,token,cart,p):
        row=db.execute("SELECT * FROM confirmations WHERE token_hash=? AND user_id=?",(digest(token),user)).fetchone()
        if not row or row["used"] or row["expires_at"]<=int(self.clock()) or row["cart_version"]!=cart.version or not hmac.compare_digest(row["snapshot_hash"],self._snapshot(cart,p)):
            fail("INVALID_CONFIRMATION","Confirmation missing, expired, already used or cart/profile changed. Preview again.",409)
        return row
    def preview(self,user,acknowledge_confirmation_id=None):
        with self.tx(True) as db:
            cart=self._cart(db,user)
            if not cart.items:fail("EMPTY_CART","Cart is empty")
            p=self._validate_cart(db,user,cart)
            high=cart.total>2000
            if acknowledge_confirmation_id:
                row=self._confirmation(db,user,acknowledge_confirmation_id,cart,p)
                if not high or row["ready"]:fail("INVALID_CONFIRMATION","No additional review is pending")
            ready=not high or bool(acknowledge_confirmation_id)
            # Single active confirmation per user. Creating a new preview invalidates old ones.
            db.execute("UPDATE confirmations SET used=1 WHERE user_id=? AND used=0",(user,))
            token=secrets.token_urlsafe(32);expiry=int(self.clock())+300
            db.execute("INSERT INTO confirmations VALUES(?,?,?,?,?,?,0)",(digest(token),user,cart.version,self._snapshot(cart,p),expiry,int(ready)))
            return Preview(confirmation_id=token,expires_at=expiry,cart=cart,requires_additional_confirmation=not ready,ready_to_place=ready,message="Total above ₹2,000: obtain explicit extra approval and call preview_order again with this confirmation ID." if not ready else "Show this cart and total to the user; place only after explicit confirmation.")
    def place(self,user,confirmation_id):
        with self.tx(True) as db:
            cart=self._cart(db,user)
            if not cart.items:fail("EMPTY_CART","Cart is empty")
            p=self._validate_cart(db,user,cart)
            row=self._confirmation(db,user,confirmation_id,cart,p)
            if not row["ready"]:fail("ADDITIONAL_CONFIRMATION_REQUIRED","Orders above ₹2,000 require a second review")
            oid="TG-"+uuid.uuid4().hex
            now=self.clock();address=p.address or f"Demo city-centre address, {p.city}"
            db.execute("UPDATE confirmations SET used=1 WHERE token_hash=?",(digest(confirmation_id),))
            db.execute("INSERT INTO orders(id,user_id,created_at,snapshot,city,address) VALUES(?,?,?,?,?,?)",(oid,user,now,cart.model_dump_json(),p.city,address))
            db.execute("DELETE FROM cart_items WHERE user_id=?",(user,))
            db.execute("DELETE FROM group_checkout WHERE user_id=?",(user,))
            db.execute("UPDATE users SET cart_version=cart_version+1 WHERE id=?",(user,))
            return Order(order_id=oid,status="PLACED",created_at=now,cart=cart,city=p.city,address=address)
    def _order(self,row):
        elapsed=max(0,self.clock()-row["created_at"])
        # Accelerated status simulation. Every transition is deterministic and monotonic.
        stages=["PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]
        status="CANCELLED" if row["cancelled"] else stages[min(4,int(elapsed//15))]
        return Order(order_id=row["id"],status=status,created_at=row["created_at"],cart=Cart.model_validate_json(row["snapshot"]),city=row["city"],address=row["address"])
    def track(self,user,order_id):
        with self.tx() as db:
            row=db.execute("SELECT * FROM orders WHERE id=? AND user_id=?",(order_id,user)).fetchone()
            if not row:fail("NOT_FOUND","Order not found",404)
            return self._order(row)
    def orders(self,user):
        with self.tx() as db:return [self._order(r) for r in db.execute("SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC LIMIT 100",(user,))]
    def cancel(self,user,order_id):
        with self.tx(True) as db:
            row=db.execute("SELECT * FROM orders WHERE id=? AND user_id=?",(order_id,user)).fetchone()
            if not row:fail("NOT_FOUND","Order not found",404)
            order=self._order(row)
            if order.status=="CANCELLED":return order
            if order.status not in {"PLACED","ACCEPTED"}:fail("CANCEL_NOT_ALLOWED","Order can only be cancelled before preparation",409)
            db.execute("UPDATE orders SET cancelled=1 WHERE id=? AND user_id=?",(order_id,user))
            return order.model_copy(update={"status":"CANCELLED"})


    def memory(self,user):
        """Derive preference memory from owned, non-cancelled orders; never copy raw chat or secrets."""
        with self.tx() as db:
            p=self._profile(db,user)
            settings=db.execute("SELECT enabled,since FROM memory_settings WHERE user_id=?",(user,)).fetchone()
            enabled=bool(settings["enabled"]) if settings else False
            since=settings["since"] if settings else 0
            scores={}
            if enabled:
                for row in db.execute("SELECT snapshot FROM orders WHERE user_id=? AND cancelled=0 AND created_at>? ORDER BY created_at DESC LIMIT 100",(user,since)):
                    for item in Cart.model_validate_json(row["snapshot"]).items:
                        d=self.catalog.dishes.get(item.dish_id)
                        if d and not self.catalog.blocked(d,p) and d.price<=p.budget:
                            if d.id not in scores:scores[d.id]={"dish_id":d.id,"name":d.name,"restaurant_id":d.restaurant_id,"restaurant":self.catalog.restaurants[d.restaurant_id].name,"order_count":0}
                            scores[d.id]["order_count"]+=1
            return {"enabled":enabled,"favorites":sorted(scores.values(),key=lambda x:-x["order_count"])[:10]}
    def memory_settings(self,user,enabled,forget=False):
        with self.tx(True) as db:
            self._user(db,user)
            row=db.execute("SELECT enabled,since FROM memory_settings WHERE user_id=?",(user,)).fetchone()
            # New opt-in starts now; disabling or forgetting excludes previous orders.
            since=self.clock() if forget or not enabled or not row or not row["enabled"] else row["since"]
            db.execute("INSERT INTO memory_settings VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET enabled=excluded.enabled,since=excluded.since",(user,int(enabled),since))
        return self.memory(user)
    def load_agent_context(self,user):
        with self.tx() as db:
            row=db.execute("SELECT constraints FROM genie_context WHERE user_id=?",(user,)).fetchone()
            return json.loads(row["constraints"]) if row else None
    def save_agent_context(self,user,constraints):
        with self.tx(True) as db:
            self._user(db,user)
            db.execute("INSERT INTO genie_context VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET constraints=excluded.constraints",(user,json.dumps(constraints,separators=(",",":"))))
