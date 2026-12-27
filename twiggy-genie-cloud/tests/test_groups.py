import tempfile,unittest
from pathlib import Path
from twiggy.commerce import Commerce,CommerceError
from twiggy.groups import Groups
from twiggy.models import Profile

class GroupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.now=1000.
        self.c=Commerce(Path(self.tmp.name)/"db.sqlite",clock=lambda:self.now);self.g=Groups(self.c)
        self.p=Profile(city="Bengaluru",diet="veg",budget=5000)
        self.host=self.user(self.p);self.friend=self.user(self.p);self.stranger=self.user(self.p)
    def tearDown(self):self.tmp.cleanup()
    def user(self,p):return self.c.authenticate(self.c.new_eval_user(p))[0]
    def code(self,code,fn,*args):
        with self.assertRaises(CommerceError) as cm:fn(*args)
        self.assertEqual(cm.exception.code,code)
    def room(self):
        a=self.g.create(self.host);self.g.join(self.friend,a["invite_code"]);return a
    def test_isolation(self):
        a=self.room();gid=a["group_id"]
        self.code("NOT_FOUND",self.g.view,self.stranger,gid)
        self.code("GROUP_NOT_FOUND",self.g.join,self.stranger,"fake")
        self.assertNotIn("invite_code",self.g.view(self.friend,gid))
    def test_join_city(self):
        a=self.g.create(self.host);u=self.user(Profile(city="Mumbai"))
        self.code("GROUP_CITY",self.g.join,u,a["invite_code"])
    def test_group_checkout(self):
        a=self.room();gid=a["group_id"];d=self.g.search(self.friend,gid)[0]
        self.g.edit(self.friend,gid,d["dish_id"],2)
        self.assertEqual(self.g.view(self.host,gid)["total"],d["price"]*2)
        self.code("OWNER_ONLY",self.g.import_cart,self.friend,gid)
        cart=self.g.import_cart(self.host,gid);self.assertEqual(cart.total,d["price"]*2)
        self.assertEqual(self.c.orders(self.host),[])
        self.assertTrue(self.g.view(self.friend,gid)["closed"])
        self.code("GROUP_CLOSED",self.g.import_cart,self.host,gid)
        order=self.c.place(self.host,self.c.preview(self.host).confirmation_id)
        self.assertEqual(order.cart.total,cart.total)
    def test_member_restrictions_and_group_guard(self):
        a=self.g.create(self.host);gid=a["group_id"]
        p=Profile(city="Bengaluru",diet="jain",allergens=["peanut"],budget=5000)
        u=self.user(p);self.g.join(u,a["invite_code"])
        bad=next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,self.p) and self.c.catalog.blocked(d,p))
        self.code("GROUP_CONSTRAINT",self.g.edit,self.host,gid,bad.id,1)
        d=self.g.search(u,gid)[0];self.g.edit(u,gid,d["dish_id"],1);self.g.import_cart(self.host,gid)
        self.code("GROUP_CONSTRAINT",self.c.add,self.host,bad.id)
        self.assertEqual(len(self.c.cart(self.host).items),1)
        self.c.clear_cart(self.host);self.c.add(self.host,bad.id)
    def test_expiration(self):
        a=self.g.create(self.host);self.now+=7201
        self.code("GROUP_NOT_FOUND",self.g.join,self.friend,a["invite_code"])
        self.code("GROUP_CLOSED",self.g.search,self.host,a["group_id"])
    def test_budget_rollback(self):
        a=self.room();gid=a["group_id"];d=self.g.search(self.friend,gid)[0]
        qty=5000//d["price"]+1
        self.code("GROUP_BUDGET",self.g.edit,self.friend,gid,d["dish_id"],qty)
        self.assertEqual(self.g.view(self.host,gid)["total"],0)
    def test_profile_change_rechecked_before_checkout(self):
        a=self.room();gid=a["group_id"]
        d=next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,self.p) and "peanut" in d.allergens)
        self.g.edit(self.friend,gid,d.id,1);self.g.import_cart(self.host,gid)
        preview=self.c.preview(self.host)
        self.c.set_profile(self.friend,Profile(city="Bengaluru",diet="veg",allergens=["peanut"],budget=5000))
        self.code("GROUP_CONSTRAINT",self.c.place,self.host,preview.confirmation_id)
        self.assertEqual(self.c.orders(self.host),[])
    def test_member_budget_rechecked_after_import(self):
        a=self.room();gid=a["group_id"];d=self.g.search(self.friend,gid)[0]
        self.g.edit(self.friend,gid,d["dish_id"],2)
        self.g.import_cart(self.host,gid)
        review=self.c.preview(self.host)
        self.c.set_profile(self.friend,self.p.model_copy(update={"budget":d["price"]}))
        self.code("GROUP_BUDGET",self.c.place,self.host,review.confirmation_id)
        self.c.add(self.host,d["dish_id"],1,"set")
        self.assertEqual(self.c.preview(self.host).cart.total,d["price"])
    def test_expired_group_view_closed(self):
        gid=self.room()["group_id"]
        self.now+=7201
        self.assertTrue(self.g.view(self.host,gid)["closed"])
