"""Shared, authenticated, expiring group cart. No network/payment side effects."""
import secrets,uuid
from .commerce import digest,fail
from .models import Profile
DDL="""
CREATE TABLE IF NOT EXISTS meal_groups(id TEXT PRIMARY KEY,owner_id TEXT NOT NULL REFERENCES users(id),invite_hash TEXT UNIQUE NOT NULL,expires_at REAL NOT NULL,closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS group_members(group_id TEXT REFERENCES meal_groups(id),user_id TEXT REFERENCES users(id),PRIMARY KEY(group_id,user_id));
CREATE TABLE IF NOT EXISTS group_items(group_id TEXT REFERENCES meal_groups(id),user_id TEXT REFERENCES users(id),dish_id TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity BETWEEN 1 AND 100),PRIMARY KEY(group_id,user_id,dish_id));
"""
class Groups:
    def __init__(self,c):
        self.c=c
        with c.tx() as db:db.executescript(DDL)
    def _group(self,db,gid,user,allow_closed=False):
        row=db.execute("SELECT g.* FROM meal_groups g JOIN group_members m ON m.group_id=g.id WHERE g.id=? AND m.user_id=?",(gid,user)).fetchone()
        if not row:fail("NOT_FOUND","Group not found",404)
        if not allow_closed and (row["closed"] or row["expires_at"]<=self.c.clock()):fail("GROUP_CLOSED","Group is closed or expired",409)
        return row
    def _profiles(self,db,gid):
        return {r["user_id"]:self.c._profile(db,r["user_id"]) for r in db.execute("SELECT user_id FROM group_members WHERE group_id=?",(gid,))}
    def _allowed(self,d,profiles):
        return all(not self.c.catalog.blocked(d,p) for p in profiles.values())
    def _validate(self,db,g):
        profiles=self._profiles(db,g["id"]);owner=profiles[g["owner_id"]];total=0;individual={}
        if any(p.city!=owner.city for p in profiles.values()):fail("GROUP_CITY","Group participants must share the same city.")
        for row in db.execute("SELECT * FROM group_items WHERE group_id=?",(g["id"],)):
            d=self.c.catalog.dishes[row["dish_id"]]
            if not self._allowed(d,profiles):fail("GROUP_CONSTRAINT","Dish conflicts with a current participant's restrictions.")
            cost=d.price*row["quantity"];total+=cost;individual[row["user_id"]]=individual.get(row["user_id"],0)+cost
        if total>owner.budget or any(amount>profiles[user].budget for user,amount in individual.items()):fail("GROUP_BUDGET","Group total or a participant contribution exceeds the applicable budget.")
        return profiles
    def _view(self,db,g,user):
        profiles=self._profiles(db,g["id"]);p=profiles[g["owner_id"]];items={}
        for row in db.execute("SELECT * FROM group_items WHERE group_id=? ORDER BY dish_id",(g["id"],)):
            d=self.c.catalog.dishes[row["dish_id"]];r=self.c.catalog.restaurants[d.restaurant_id]
            item=items.setdefault(d.id,{"dish_id":d.id,"name":d.name,"restaurant":r.name,"unit_price":d.price,"quantity":0,"my_quantity":0,"eta_minutes":self.c.catalog.eta(d,p),"eligible":self._allowed(d,profiles)})
            item["quantity"]+=row["quantity"]
            if row["user_id"]==user:item["my_quantity"]+=row["quantity"]
        return {"group_id":g["id"],"host":g["owner_id"]==user,"expires_at":g["expires_at"],"closed":bool(g["closed"]),"city":p.city,"participant_count":len(profiles),"budget":p.budget,"total":sum(x["unit_price"]*x["quantity"] for x in items.values()),"items":list(items.values())}
    def create(self,user):
        with self.c.tx(True) as db:
            self.c._user(db,user);gid="GR-"+uuid.uuid4().hex;invite=secrets.token_urlsafe(24)
            db.execute("INSERT INTO meal_groups VALUES(?,?,?,?,0)",(gid,user,digest(invite),self.c.clock()+7200))
            db.execute("INSERT INTO group_members VALUES(?,?)",(gid,user))
            return self._view(db,self._group(db,gid,user),user)|{"invite_code":invite}
    def join(self,user,code):
        with self.c.tx(True) as db:
            p=self.c._profile(db,user);g=db.execute("SELECT * FROM meal_groups WHERE invite_hash=?",(digest(code),)).fetchone()
            if not g or g["closed"] or g["expires_at"]<=self.c.clock():fail("GROUP_NOT_FOUND","Invitation invalid or expired",404)
            if p.city!=self.c._profile(db,g["owner_id"]).city:fail("GROUP_CITY","Choose the same city as the host.")
            if not db.execute("SELECT 1 FROM group_members WHERE group_id=? AND user_id=?",(g["id"],user)).fetchone():
                if len(self._profiles(db,g["id"]))>=12:fail("GROUP_FULL","Group is full.")
                db.execute("INSERT INTO group_members VALUES(?,?)",(g["id"],user));self._validate(db,g)
            return self._view(db,g,user)
    def view(self,user,gid):
        with self.c.tx() as db:return self._view(db,self._group(db,gid,user,True),user)
    def search(self,user,gid,query=""):
        with self.c.tx() as db:
            g=self._group(db,gid,user);profiles=self._profiles(db,gid);owner=profiles[g["owner_id"]];view=self._view(db,g,user)
            remaining=min(owner.budget-view["total"],profiles[user].budget-sum(x["unit_price"]*x["my_quantity"] for x in view["items"]))
            options=[]
            for d in self.c.catalog.dishes.values():
                r=self.c.catalog.restaurants[d.restaurant_id]
                if d.price<=remaining and self._allowed(d,profiles) and query.casefold() in (d.name+" "+r.cuisine+" "+r.name).casefold():
                    options.append({"dish_id":d.id,"name":d.name,"restaurant":r.name,"price":d.price,"eta_minutes":self.c.catalog.eta(d,owner),"rating":d.rating})
            return sorted(options,key=lambda x:(-x["rating"],x["eta_minutes"],x["price"]))[:20]
    def edit(self,user,gid,dish_id,quantity):
        if type(quantity) is not int or not 0<=quantity<=100:fail("INVALID_QUANTITY","Quantity must be 0–100")
        with self.c.tx(True) as db:
            g=self._group(db,gid,user)
            if dish_id not in self.c.catalog.dishes:fail("NOT_FOUND","Dish not found",404)
            if quantity:db.execute("INSERT INTO group_items VALUES(?,?,?,?) ON CONFLICT(group_id,user_id,dish_id) DO UPDATE SET quantity=excluded.quantity",(gid,user,dish_id,quantity))
            else:db.execute("DELETE FROM group_items WHERE group_id=? AND user_id=? AND dish_id=?",(gid,user,dish_id))
            # Removal must stay possible even if another member changed profile.
            if quantity:self._validate(db,g)
            return self._view(db,g,user)
    def import_cart(self,user,gid):
        """Freeze group and copy its validated aggregate into an empty host cart.
        Import never places orders or creates checkout permission."""
        with self.c.tx(True) as db:
            g=self._group(db,gid,user)
            if g["owner_id"]!=user:fail("OWNER_ONLY","Only the host may import the group cart",403)
            self._validate(db,g)
            if self.c._cart(db,user).items:fail("CART_NOT_EMPTY","Review or clear the host's existing cart before importing.")
            rows=db.execute("SELECT dish_id,SUM(quantity) AS qty FROM group_items WHERE group_id=? GROUP BY dish_id",(gid,)).fetchall()
            if not rows:fail("EMPTY_GROUP","The group cart is empty.")
            if any(r["qty"]>100 for r in rows):fail("INVALID_QUANTITY","Group quantity exceeds cart limits.")
            for r in rows:db.execute("INSERT INTO cart_items VALUES(?,?,?)",(user,r["dish_id"],r["qty"]))
            db.execute("UPDATE users SET cart_version=cart_version+1 WHERE id=?",(user,))
            db.execute("INSERT OR REPLACE INTO group_checkout VALUES(?,?)",(user,gid))
            cart=self.c._cart(db,user);self.c._validate_cart(db,user,cart)
            db.execute("UPDATE meal_groups SET closed=1 WHERE id=?",(gid,))
            return cart
