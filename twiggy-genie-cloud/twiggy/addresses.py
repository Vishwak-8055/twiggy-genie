"""Per-user saved delivery locations. Coordinates are optional and explicit.
No external geocoding, location permission or network calls."""
import uuid
from .models import Strict,City,Profile
from .commerce import CommerceError,fail
from pydantic import Field,model_validator
class AddressInput(Strict):
    label:str=Field(min_length=1,max_length=40)
    address:str=Field(min_length=1,max_length=500)
    city:City
    lat:float|None=Field(default=None,ge=-90,le=90)
    lng:float|None=Field(default=None,ge=-180,le=180)
    @model_validator(mode="after")
    def validate_pair(self):
        self.label=self.label.strip();self.address=self.address.strip()
        if not self.label or not self.address:raise ValueError("Address and label cannot be empty")
        if (self.lat is None)!=(self.lng is None):raise ValueError("Enter both coordinates or leave both blank")
        return self
class AddressBook:
    def __init__(self,c):
        self.c=c
        with c.tx() as db:db.execute("""CREATE TABLE IF NOT EXISTS saved_addresses(
            id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id),data TEXT NOT NULL)""")
    def _get(self,db,user,id):
        row=db.execute("SELECT * FROM saved_addresses WHERE id=? AND user_id=?",(id,user)).fetchone()
        if not row:fail("NOT_FOUND","Saved address not found",404)
        return AddressInput.model_validate_json(row["data"])
    def list(self,user):
        with self.c.tx() as db:
            p=self.c._profile(db,user);out=[]
            for r in db.execute("SELECT id,data FROM saved_addresses WHERE user_id=? ORDER BY rowid",(user,)):
                a=AddressInput.model_validate_json(r["data"])
                active=all(getattr(a,k)==getattr(p,k) for k in ("address","city","lat","lng"))
                out.append({"id":r["id"],**a.model_dump(),"active":active})
            return out
    def save(self,user,data):
        with self.c.tx(True) as db:
            self.c._user(db,user)
            if db.execute("SELECT count(*) FROM saved_addresses WHERE user_id=?",(user,)).fetchone()[0]>=12:fail("ADDRESS_LIMIT","Save up to 12 delivery addresses.")
            id=uuid.uuid4().hex
            db.execute("INSERT INTO saved_addresses VALUES(?,?,?)",(id,user,data.model_dump_json()))
            return {"id":id,**data.model_dump()}
    def delete(self,user,id):
        with self.c.tx(True) as db:
            self._get(db,user,id);db.execute("DELETE FROM saved_addresses WHERE id=? AND user_id=?",(id,user))
            # Deleting an entry does not silently change the active delivery address.
            return {"ok":True}
    def save_active(self,user,data,clear_version=None):
        """Save and activate in a single transaction; failed cart validation saves nothing."""
        with self.c.tx(True) as db:
            self.c._user(db,user)
            if db.execute("SELECT count(*) FROM saved_addresses WHERE user_id=?",(user,)).fetchone()[0]>=12:fail("ADDRESS_LIMIT","Save up to 12 delivery addresses.")
            id=uuid.uuid4().hex
            db.execute("INSERT INTO saved_addresses VALUES(?,?,?)",(id,user,data.model_dump_json()))
            return self._activate(db,user,id,clear_version)
    def activate(self,user,id,clear_version=None):
        with self.c.tx(True) as db:return self._activate(db,user,id,clear_version)
    def _activate(self,db,user,id,clear_version=None):
        a=self._get(db,user,id);u=self.c._user(db,user);p=Profile.model_validate_json(u["profile"])
        if clear_version is not None and u["cart_version"]!=clear_version:fail("STALE_CART","Your cart changed in another tab. Review it before switching again.",409)
        new=p.model_copy(update={k:getattr(a,k) for k in ("address","city","lat","lng")})
        if new==p:return {"profile":p,"cart":self.c._cart(db,user),"constraints":self.c._request_context(db,user)}
        db.execute("UPDATE users SET profile=?,cart_version=cart_version+1 WHERE id=?",(new.model_dump_json(),user))
        cart=self.c._cart(db,user)
        if cart.items:
            # All profile, chat and group restrictions still apply at the new location.
            try:self.c._validate_cart(db,user,cart)
            except CommerceError:
                if clear_version is None:fail("ADDRESS_CART_CONFLICT","This delivery address conflicts with your existing cart or requested ETA. Nothing changed. Keep your cart or explicitly clear it and switch.",409)
                # Version-bound explicit consent; both operations commit or roll back together.
                db.execute("DELETE FROM cart_items WHERE user_id=?",(user,))
                db.execute("DELETE FROM group_checkout WHERE user_id=?",(user,))
                db.execute("DELETE FROM genie_context WHERE user_id=?",(user,))
                cart=self.c._cart(db,user)
        db.execute("UPDATE confirmations SET used=1 WHERE user_id=? AND used=0",(user,))
        return {"profile":new,"cart":cart,"constraints":self.c._request_context(db,user)}
