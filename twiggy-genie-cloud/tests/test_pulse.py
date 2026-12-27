import tempfile,unittest
from pathlib import Path
from twiggy.commerce import Commerce,CommerceError
from twiggy.models import Profile
from twiggy.addresses import AddressBook,AddressInput
from twiggy.groups import Groups
from fastapi.testclient import TestClient
from twiggy.server import create_app
class PulseTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)/"db.sqlite";self.c=Commerce(self.path)
    self.p=Profile(city="Hyderabad",diet="veg",allergens=["peanut"],budget=5000)
    self.u=self.user();self.v=self.user();self.w=self.user();self.a=AddressBook(self.c);self.g=Groups(self.c)
 def tearDown(self):self.tmp.cleanup()
 def user(self):return self.c.authenticate(self.c.new_eval_user(self.p))[0]
 def address(self,city="Hyderabad",address="Test home",**kw):return AddressInput(label="Home",address=address,city=city,**kw)
 def code(self,code,fn,*args):
    with self.assertRaises(CommerceError) as cm:fn(*args)
    self.assertEqual(cm.exception.code,code)
 def dish(self):return next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,self.p))
 def test_address_ownership_persistence(self):
    a=self.a.save(self.u,self.address())
    self.assertEqual(AddressBook(Commerce(self.path)).list(self.u)[0]["id"],a["id"])
    self.assertEqual(self.a.list(self.v),[])
    self.code("NOT_FOUND",self.a.activate,self.v,a["id"])
    self.code("NOT_FOUND",self.a.delete,self.v,a["id"])
 def test_eligible_cart_retained_confirmation_revoked(self):
    dish=self.dish();cart=self.c.add(self.u,dish.id)
    old=self.c.preview(self.u);a=self.a.save(self.u,self.address())
    fresh=self.a.activate(self.u,a["id"])
    self.assertEqual(fresh["cart"].items,cart.items)
    self.assertGreater(fresh["cart"].version,cart.version)
    self.assertEqual(fresh["profile"].allergens,["peanut"])
    self.code("INVALID_CONFIRMATION",self.c.place,self.u,old.confirmation_id)
    self.assertEqual(self.c.place(self.u,self.c.preview(self.u).confirmation_id).address,"Test home")
 def test_city_conflict_rolls_back(self):
    self.c.add(self.u,self.dish().id);cart=self.c.cart(self.u);a=self.a.save(self.u,self.address("Mumbai"))
    old=self.c.preview(self.u)
    self.code("ADDRESS_CART_CONFLICT",self.a.activate,self.u,a["id"])
    self.assertEqual(self.c.profile(self.u),self.p);self.assertEqual(self.c.cart(self.u),cart)
    self.assertEqual(self.c.place(self.u,old.confirmation_id).city,"Hyderabad")
 def test_explicit_clear_and_switch_atomic_version_guard(self):
    old_cart=self.c.add(self.u,self.dish().id)
    old_preview=self.c.preview(self.u)
    address=self.address("Mumbai")
    self.code("ADDRESS_CART_CONFLICT",self.a.save_active,self.u,address)
    self.assertEqual(self.a.list(self.u),[])
    self.assertEqual(self.c.cart(self.u),old_cart)
    self.code("STALE_CART",self.a.save_active,self.u,address,old_cart.version+1)
    self.assertEqual(self.a.list(self.u),[])
    fresh=self.a.save_active(self.u,address,old_cart.version)
    self.assertEqual(fresh["profile"].city,"Mumbai")
    self.assertEqual(fresh["profile"].allergens,["peanut"])
    self.assertEqual(fresh["cart"].items,[])
    self.assertEqual(len(self.a.list(self.u)),1)
    self.code("EMPTY_CART",self.c.place,self.u,old_preview.confirmation_id)
    mumbai=self.c.profile(self.u)
    compatible=next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,mumbai))
    self.c.add(self.u,compatible.id)
    self.code("INVALID_CONFIRMATION",self.c.place,self.u,old_preview.confirmation_id)
    self.assertEqual(self.c.profile(self.v),self.p)
 def test_compatible_address_keeps_cart_even_with_version_consent(self):
    cart=self.c.add(self.u,self.dish().id)
    result=self.a.save_active(self.u,self.address(),cart.version)
    self.assertEqual(result["cart"].items,cart.items)
 def test_address_eta_revalidation(self):
    d=self.dish();cart=self.c.add(self.u,d.id)
    self.c.save_agent_context(self.u,{"eta":cart.eta_minutes})
    a=self.a.save(self.u,self.address(lat=28.61,lng=77.2))
    self.code("ADDRESS_CART_CONFLICT",self.a.activate,self.u,a["id"])
    self.assertEqual(self.c.cart(self.u),cart)
 def test_identical_address_preserves_version(self):
    a=self.a.save(self.u,self.address());r=self.a.activate(self.u,a["id"])
    self.assertEqual(self.a.activate(self.u,a["id"])["cart"].version,r["cart"].version)
    self.a.delete(self.u,a["id"]);self.assertEqual(self.c.profile(self.u).address,"Test home")
 def test_group_subtotals_and_name_no_private_profiles(self):
    a=self.g.create(self.u,"Friday dinner");gid=a["group_id"];self.g.join(self.v,a["invite_code"])
    d=self.g.search(self.u,gid)[0]
    self.g.edit(self.u,gid,d["dish_id"],1);self.g.edit(self.v,gid,d["dish_id"],2)
    r=self.g.view(self.v,gid)
    self.assertEqual(r["name"],"Friday dinner");self.assertEqual(r["my_subtotal"],2*d["price"])
    self.assertEqual(sum(x["subtotal"] for x in r["participants"]),r["total"])
    self.assertEqual(set(r["participants"][0]),{"label","you","subtotal"})
    self.assertNotIn("invite_code",r)
 def test_rotate_and_revoke(self):
    a=self.g.create(self.u);gid=a["group_id"];self.g.join(self.v,a["invite_code"])
    self.code("OWNER_ONLY",self.g.invitation,self.v,gid,True)
    rotated=self.g.invitation(self.u,gid,True)
    self.code("GROUP_NOT_FOUND",self.g.join,self.w,a["invite_code"])
    self.g.invitation(self.u,gid,False)
    self.code("GROUP_NOT_FOUND",self.g.join,self.w,rotated["invite_code"])
    self.assertFalse(self.g.view(self.v,gid)["invite_active"])
    new=self.g.invitation(self.u,gid,True);self.g.join(self.w,new["invite_code"])
    self.assertEqual(self.g.view(self.u,gid)["participant_count"],3)
 def test_rest_endpoints_and_old_bodyless_group_create(self):
    with TestClient(create_app(self.path,eval_enabled=True)) as client:
      h={"Authorization":"Bearer "+client.post("/api/eval/token",json=self.p.model_dump()).json()["token"]}
      a=client.post("/api/addresses",headers=h,json=self.address().model_dump());self.assertEqual(a.status_code,201)
      aid=a.json()["id"]
      self.assertEqual(client.post("/api/addresses/"+aid+"/activate",headers=h).status_code,200)
      self.assertEqual(client.get("/api/addresses",headers=h).json()[0]["active"],True)
      old=client.post("/api/groups",headers=h);self.assertEqual(old.status_code,200)
      named=client.post("/api/groups",headers=h,json={"name":"Study night"});self.assertEqual(named.json()["name"],"Study night")
      gid=named.json()["group_id"]
      self.assertEqual(client.delete("/api/groups/"+gid+"/invite",headers=h).json()["invite_active"],False)
      self.assertEqual(client.post("/api/groups/"+gid+"/invite",headers=h).status_code,200)
      self.assertEqual(client.get("/api/addresses").status_code,401)
if __name__=="__main__":unittest.main()
