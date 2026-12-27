"""Authenticated profile extras and favourites. No payment credentials or external dispatch."""
import json, hmac, sqlite3, uuid, hashlib
from datetime import date
from typing import Literal
from fastapi import Header
from pydantic import BaseModel, ConfigDict, Field
from .commerce import fail, password_hash, digest
from .agent import local_intent, explicit_limit_error

class Strict(BaseModel):
    model_config=ConfigDict(extra="forbid")
class Settings(Strict):
    phone:str=Field(default="",max_length=25,pattern=r"^[0-9+ ()-]*$")
    contact_email:str=Field(default="",max_length=254,pattern=r"^(?:[^\s@]+@[^\s@]+\.[^\s@]+)?$")
    birthday:date|None=None
    language:Literal["auto","en-IN","hi-IN","te-IN"]="auto"
    appearance:Literal["light","dark","system"]="system"
    notifications:bool=True
class Password(Strict):
    current:str=Field(min_length=1,max_length=128)
    new:str=Field(min_length=8,max_length=128)
class Claim(Strict):
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password:str=Field(min_length=8,max_length=128)
class Ticket(Strict):
    kind:Literal["feedback","report","help"]
    message:str=Field(min_length=5,max_length=2000)
class Search(Strict):
    scope:Literal["restaurants","marketplace"]
    message:str=Field(min_length=1,max_length=500)
class Referral(Strict):
    code:str=Field(min_length=12,max_length=12,pattern=r"^[a-f0-9]+$")

def register(app,c,U):
    with c.tx() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS hub_settings(user_id TEXT PRIMARY KEY REFERENCES users(id),value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS hub_favourites(user_id TEXT REFERENCES users(id),kind TEXT NOT NULL CHECK(kind IN ('dish','restaurant')),item_id TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(user_id,kind,item_id));
        CREATE TABLE IF NOT EXISTS hub_tickets(id TEXT PRIMARY KEY,user_id TEXT REFERENCES users(id),kind TEXT NOT NULL,message TEXT NOT NULL,created REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS hub_referral_codes(user_id TEXT PRIMARY KEY REFERENCES users(id),code TEXT UNIQUE NOT NULL);
        CREATE TABLE IF NOT EXISTS hub_referrals(user_id TEXT PRIMARY KEY REFERENCES users(id),referrer TEXT NOT NULL REFERENCES users(id));
        """)
    def settings(db,uid):
        row=db.execute("SELECT value FROM hub_settings WHERE user_id=?",(uid,)).fetchone()
        return Settings.model_validate_json(row["value"]).model_dump(mode="json") if row else Settings().model_dump(mode="json")
    def favs(db,uid):
        out=[]
        for row in db.execute("SELECT kind,item_id FROM hub_favourites WHERE user_id=? ORDER BY created DESC",(uid,)):
            kind,id=row["kind"],row["item_id"]
            if kind=="dish":
                d=c.catalog.dishes.get(id)
                if not d:continue
                r=c.catalog.restaurants[d.restaurant_id]
                out.append({"kind":kind,"id":id,"name":d.name,"restaurant":r.name,"restaurant_id":r.id,"city":r.city,"price":d.price})
            else:
                r=c.catalog.restaurants.get(id)
                if r:out.append({"kind":kind,"id":id,"name":r.name,"city":r.city,"cuisine":r.cuisine,"rating":r.rating})
        return out
    @app.get("/api/hub")
    def hub(uid:U):
        with c.tx() as db:
            c._user(db,uid)
            return {"settings":settings(db,uid),"favourites":favs(db,uid)}
    @app.put("/api/hub/settings")
    def update(data:Settings,uid:U):
        if data.birthday and data.birthday>date.today():fail("INVALID_BIRTHDAY","Birthday cannot be in the future.")
        with c.tx(True) as db:
            c._user(db,uid)
            db.execute("INSERT INTO hub_settings VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET value=excluded.value",(uid,data.model_dump_json()))
        return data.model_dump(mode="json")
    @app.put("/api/hub/favourites/{kind}/{item_id}")
    def favourite(kind:Literal["dish","restaurant"],item_id:str,uid:U):
        source=c.catalog.dishes if kind=="dish" else c.catalog.restaurants
        if item_id not in source:fail("NOT_FOUND","Catalogue item not found.",404)
        with c.tx(True) as db:
            c._user(db,uid)
            db.execute("INSERT OR IGNORE INTO hub_favourites VALUES(?,?,?,?)",(uid,kind,item_id,c.clock()))
            return favs(db,uid)
    @app.delete("/api/hub/favourites/{kind}/{item_id}")
    def unfavourite(kind:Literal["dish","restaurant"],item_id:str,uid:U):
        with c.tx(True) as db:
            c._user(db,uid);db.execute("DELETE FROM hub_favourites WHERE user_id=? AND kind=? AND item_id=?",(uid,kind,item_id))
            return favs(db,uid)
    @app.post("/api/hub/password")
    def change(data:Password,uid:U,authorization:str=Header()):
        with c.tx(True) as db:
            u=c._user(db,uid);stored=u["password_hash"]
            if not stored:fail("GUEST","Register this profile first.",409)
            if not hmac.compare_digest(stored,password_hash(data.current,stored.split("$")[0])):fail("INVALID_CREDENTIALS","Current password is incorrect.",403)
            db.execute("UPDATE users SET password_hash=? WHERE id=?",(password_hash(data.new),uid))
            db.execute("DELETE FROM sessions WHERE user_id=? AND token_hash<>?",(uid,digest(authorization.split()[1])))
        return {"ok":True}
    @app.post("/api/hub/register")
    def claim(data:Claim,uid:U):
        with c.tx(True) as db:
            if c._user(db,uid)["email"]:fail("REGISTERED","This profile already has a login.",409)
            try:db.execute("UPDATE users SET email=?,password_hash=? WHERE id=?",(data.email.casefold(),password_hash(data.password),uid))
            except sqlite3.IntegrityError:fail("ACCOUNT_EXISTS","Email already registered. Use login instead.",409)
        return {"ok":True}
    @app.post("/api/hub/support")
    def submit(data:Ticket,uid:U):
        if len(data.message.strip())<5:fail("EMPTY","Enter a meaningful message.")
        id=uuid.uuid4().hex
        with c.tx(True) as db:
            c._user(db,uid);db.execute("INSERT INTO hub_tickets VALUES(?,?,?,?,?)",(id,uid,data.kind,data.message.strip(),c.clock()))
        return {"id":id,"status":"saved_locally"}
    @app.get("/api/hub/activity")
    def activity(uid:U):
        orders=[o.model_dump() for o in c.orders(uid)]
        with c.tx(True) as db:
            c._user(db,uid)
            db.execute("INSERT OR IGNORE INTO hub_referral_codes VALUES(?,?)",(uid,hashlib.sha256(("twiggy-referral:"+uid).encode()).hexdigest()[:12]))
            code=db.execute("SELECT code FROM hub_referral_codes WHERE user_id=?",(uid,)).fetchone()["code"]
            count=db.execute("SELECT COUNT(*) FROM hub_referrals WHERE referrer=?",(uid,)).fetchone()[0]
            used=bool(db.execute("SELECT 1 FROM hub_referrals WHERE user_id=?",(uid,)).fetchone())
            tickets=[dict(r) for r in db.execute("SELECT id,kind,message,created FROM hub_tickets WHERE user_id=? ORDER BY created DESC LIMIT 50",(uid,))]
        return {"orders":orders,"refunds":[{"order_id":o["order_id"],"amount":0,"status":"No money charged"} for o in orders if o["status"]=="CANCELLED"],"coupons":[],"points":10*sum(o["status"]=="DELIVERED" for o in orders)+10*count,"referral_code":code,"referrals":count,"referral_used":used,"tickets":tickets}
    @app.post("/api/hub/referral")
    def redeem(data:Referral,uid:U):
        with c.tx(True) as db:
            c._user(db,uid);r=db.execute("SELECT user_id FROM hub_referral_codes WHERE code=?",(data.code,)).fetchone()
            if not r or r["user_id"]==uid:fail("INVALID_REFERRAL","Use another valid profile's code.")
            try:db.execute("INSERT INTO hub_referrals VALUES(?,?)",(uid,r["user_id"]))
            except sqlite3.IntegrityError:fail("ALREADY_REDEEMED","A referral has already been recorded.",409)
        return {"ok":True}
    @app.post("/api/hub/search")
    async def search(data:Search,uid:U):
        p=c.profile(uid);i=local_intent(data.message)
        if explicit_limit_error(data.message) or i.unverified_exclusions:
            return {"message":"I cannot verify these constraints. Try a specific dish or a known allergen label.","restaurants":[]}
        if i.action in {"quantity","remove","review","track","cart","usual","select"}:
            return {"message":"This assistant searches only. Use Ask Genie for ordering and checkout.","restaurants":[]}
        t=data.message.casefold().strip()
        name=next((r.name for r in c.catalog.restaurants.values() if r.city==p.city and r.name.casefold() in t),None)
        query=i.query
        # Model only interprets otherwise unrecognized search phrasing. No tools or user data.
        if not query and not name and not any([i.cuisine,i.diet,i.budget,i.eta,i.min_spice is not None,i.max_spice is not None,i.rank,i.exclude]) and getattr(app.state,"genie",None) and app.state.genie.provider.enabled:
            try:
                inferred,_=await app.state.genie.provider.parse(data.message,{},i)
                if inferred.unverified_exclusions:
                    return {"message":"I cannot verify these ingredient exclusions from the catalogue.","restaurants":[]}
                if inferred.action in {"browse","discover","clarify"}:
                    i=inferred;query=i.query
            except Exception:
                pass  # Unavailable model must not remove safety checks.
        if not query and not name and not any([i.cuisine,i.diet,i.budget,i.eta,i.min_spice is not None,i.max_spice is not None,i.rank,i.exclude]) and t not in {"all","show all","nearby","near me","restaurants","food","show restaurants","show dishes"}:
            return {"message":"Tell me a dish, restaurant, cuisine, price or delivery time to search.","restaurants":[]}
        if i.city and i.city!=p.city:return {"message":"Change the delivery location first.","restaurants":[]}
        rows=c.search(uid,query=query,cuisine=i.cuisine,restaurant_name=name or i.restaurant,diet=i.diet,veg_type="nonveg" if i.diet=="nonveg" else None,exclude_allergens=i.exclude,max_price=i.budget,max_eta_minutes=i.eta,min_spice=i.min_spice,max_spice=i.max_spice,sort=i.rank or "rating",limit=120,match_limit=25)
        return {"message":f"Found {len(rows)} eligible restaurants with {sum(r.match_count for r in rows)} matching dishes. No cart changes.","restaurants":[r.model_dump() for r in rows]}
