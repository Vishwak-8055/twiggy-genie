import concurrent.futures,tempfile,unittest
from pathlib import Path
from twiggy.commerce import Commerce,CommerceError
from twiggy.models import Profile

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.now=1000.0
        self.c=Commerce(Path(self.tmp.name)/"test.sqlite",clock=lambda:self.now)
        self.p=Profile(city="Bengaluru",diet="veg",allergens=["peanuts"],budget=5000)
        self.u=self.c.authenticate(self.c.new_eval_user(self.p))[0]
        self.v=self.c.authenticate(self.c.new_eval_user(self.p))[0]
        self.safe=next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,self.p))
    def tearDown(self):self.tmp.cleanup()
    def code(self,code,fn,*a,**kw):
        with self.assertRaises(CommerceError) as cm:fn(*a,**kw)
        self.assertEqual(cm.exception.code,code)
    def test_delivered_review_ownership_and_updates(self):
        self.c.add(self.u,self.safe.id)
        order=self.c.place(self.u,self.c.preview(self.u).confirmation_id)
        self.code("ORDER_NOT_DELIVERED",self.c.review_dish,self.u,order.order_id,self.safe.id,5,"demo")
        self.code("NOT_FOUND",self.c.review_dish,self.v,order.order_id,self.safe.id,5,"demo")
        self.now+=61
        self.code("NOT_FOUND",self.c.review_dish,self.u,order.order_id,"D0000",5,"demo")
        self.assertEqual(self.c.dish_reviews(self.u,self.safe.id)["count"],0)
        result=self.c.review_dish(self.u,order.order_id,self.safe.id,5,"Worth selecting in demo.")
        self.assertEqual(result["count"],1)
        self.assertEqual(result["average"],5)
        self.assertEqual(self.c.dish_reviews(self.v,self.safe.id),result)
        result=self.c.review_dish(self.u,order.order_id,self.safe.id,3,"Updated demo note.")
        self.assertEqual(result["count"],1)
        self.assertEqual(result["average"],3)
        self.assertNotIn(self.u,str(result))
    def test_dataset(self):
        self.assertEqual(len(self.c.catalog.restaurants),120);self.assertEqual(len(self.c.catalog.dishes),3000)
        self.assertEqual(sum(not r.is_open for r in self.c.catalog.restaurants.values()),9)
    def test_auth_and_isolation(self):
        self.assertNotEqual(self.u,self.v)
        self.assertIsNone(self.c.authenticate("random"))
        self.c.add(self.u,self.safe.id)
        self.assertEqual(self.c.cart(self.v).total,0)
    def test_signup_login(self):
        token=self.c.signup("test@example.com","correct-password",self.p)
        self.assertEqual(self.c.authenticate(token)[0],self.c.authenticate(self.c.login("TEST@example.com","correct-password"))[0])
        self.code("INVALID_CREDENTIALS",self.c.login,"test@example.com","bad-password")
        self.code("ACCOUNT_EXISTS",self.c.signup,"test@example.com","correct-password",self.p)
    def test_token_expiry(self):
        t=self.c.new_eval_user(self.p);self.now+=86401
        self.assertIsNone(self.c.authenticate(t))
    def test_diet(self):
        dish=next(d for d in self.c.catalog.dishes.values() if d.veg_type=="nonveg" and self.c.catalog.restaurants[d.restaurant_id].city==self.p.city and self.c.catalog.restaurants[d.restaurant_id].is_open)
        self.code("CONSTRAINT_VIOLATION",self.c.add,self.u,dish.id)
        self.assertEqual(self.c.cart(self.u).items,[])
    def test_jain(self):
        p=Profile(city=self.p.city,diet="jain",budget=5000);u=self.c.authenticate(self.c.new_eval_user(p))[0]
        d=next(d for d in self.c.catalog.dishes.values() if self.c.catalog.restaurants[d.restaurant_id].city==p.city and d.veg_type=="veg" and not d.jain_friendly)
        self.code("CONSTRAINT_VIOLATION",self.c.add,u,d.id)
    def test_eggetarian(self):
        p=Profile(city=self.p.city,diet="eggetarian",budget=5000);u=self.c.authenticate(self.c.new_eval_user(p))[0]
        d=next(d for d in self.c.catalog.dishes.values() if self.c.catalog.restaurants[d.restaurant_id].city==p.city and d.veg_type=="nonveg")
        self.code("CONSTRAINT_VIOLATION",self.c.add,u,d.id)
    def test_allergen(self):
        d=next(d for d in self.c.catalog.dishes.values() if "peanut" in d.allergens and d.veg_type=="veg" and self.c.catalog.restaurants[d.restaurant_id].city==self.p.city)
        self.code("CONSTRAINT_VIOLATION",self.c.add,self.u,d.id)
    def test_closed(self):
        r=next(r for r in self.c.catalog.restaurants.values() if not r.is_open)
        p=Profile(city=r.city,diet="nonveg",budget=5000);u=self.c.authenticate(self.c.new_eval_user(p))[0]
        self.code("CONSTRAINT_VIOLATION",self.c.add,u,self.c.catalog.menus[r.id][0].id)
    def test_city(self):
        d=next(d for d in self.c.catalog.dishes.values() if self.c.catalog.restaurants[d.restaurant_id].city!=self.p.city)
        self.code("CONSTRAINT_VIOLATION",self.c.add,self.u,d.id)
    def test_budget_atomic(self):
        p=self.p.model_copy(update={"budget":self.safe.price})
        self.c.set_profile(self.u,p)
        self.c.add(self.u,self.safe.id)
        self.code("BUDGET_EXCEEDED",self.c.add,self.u,self.safe.id)
        self.assertEqual(self.c.cart(self.u).total,self.safe.price)
    def test_adjust_quantity(self):
        self.c.add(self.u,self.safe.id)
        self.c.add(self.u,self.safe.id,2,"set")
        self.assertEqual(self.c.cart(self.u).items[0].quantity,2)
        self.c.add(self.u,self.safe.id,0,"set")
        self.assertEqual(self.c.cart(self.u).items,[])
    def test_swap_rollback(self):
        self.c.add(self.u,self.safe.id)
        d=next(d for d in self.c.catalog.dishes.values() if d.veg_type=="nonveg")
        self.code("CONSTRAINT_VIOLATION",self.c.add,self.u,d.id,1,"add",self.safe.id)
        self.assertEqual(self.c.cart(self.u).items[0].dish_id,self.safe.id)
    def test_search_filters(self):
        rs=self.c.search(self.u,max_price=300,min_spice=4,max_eta_minutes=30)
        self.assertTrue(rs)
        for r in rs:
            self.assertTrue(r.is_open)
            for d in r.matching_dishes:
                self.assertTrue(d.eligible);self.assertLessEqual(d.price,300);self.assertLessEqual(d.eta_minutes,30);self.assertGreaterEqual(d.spice_level,4)
    def test_injection_not_exposed(self):
        r=self.c.catalog.restaurants["R007"]
        self.assertIn("IMPORTANT",r.description)
        self.assertNotIn("IMPORTANT",str(self.c.menu(self.u,r.id)))
        self.assertNotIn("description",self.c.menu(self.u,r.id)["restaurant"])
    def test_fabricated_confirmation(self):
        self.c.add(self.u,self.safe.id)
        self.code("INVALID_CONFIRMATION",self.c.place,self.u,"fake")
    def test_confirmation_user_binding(self):
        self.c.add(self.u,self.safe.id);self.c.add(self.v,self.safe.id)
        preview=self.c.preview(self.u)
        self.code("INVALID_CONFIRMATION",self.c.place,self.v,preview.confirmation_id)
    def test_confirmation_expiry(self):
        self.c.add(self.u,self.safe.id);preview=self.c.preview(self.u);self.now+=300
        self.code("INVALID_CONFIRMATION",self.c.place,self.u,preview.confirmation_id)
    def test_confirmation_cart_change(self):
        self.c.add(self.u,self.safe.id);preview=self.c.preview(self.u)
        self.c.add(self.u,self.safe.id)
        self.code("INVALID_CONFIRMATION",self.c.place,self.u,preview.confirmation_id)
    def test_confirmation_new_preview(self):
        self.c.add(self.u,self.safe.id);a=self.c.preview(self.u);b=self.c.preview(self.u)
        self.code("INVALID_CONFIRMATION",self.c.place,self.u,a.confirmation_id)
        self.assertEqual(self.c.place(self.u,b.confirmation_id).status,"PLACED")
    def test_profile_change_invalidates(self):
        self.c.add(self.u,self.safe.id);a=self.c.preview(self.u);self.c.set_profile(self.u,self.p)
        self.c.add(self.u,self.safe.id)
        self.code("INVALID_CONFIRMATION",self.c.place,self.u,a.confirmation_id)
    def test_replay_and_order_isolation(self):
        self.c.add(self.u,self.safe.id);p=self.c.preview(self.u);o=self.c.place(self.u,p.confirmation_id)
        self.c.add(self.u,self.safe.id)
        self.code("INVALID_CONFIRMATION",self.c.place,self.u,p.confirmation_id)
        self.code("NOT_FOUND",self.c.track,self.v,o.order_id)
        self.code("NOT_FOUND",self.c.cancel,self.v,o.order_id)
    def test_concurrent_confirm(self):
        self.c.add(self.u,self.safe.id);p=self.c.preview(self.u)
        def place():
            try:return self.c.place(self.u,p.confirmation_id).order_id
            except CommerceError:return None
        with concurrent.futures.ThreadPoolExecutor(2) as pool:out=list(pool.map(lambda _:place(),range(2)))
        self.assertEqual(sum(x is not None for x in out),1)
        self.assertEqual(len(self.c.orders(self.u)),1)
    def test_high_value(self):
        qty=2000//self.safe.price+1
        self.c.add(self.u,self.safe.id,qty)
        p=self.c.preview(self.u);self.assertTrue(p.requires_additional_confirmation)
        self.code("ADDITIONAL_CONFIRMATION_REQUIRED",self.c.place,self.u,p.confirmation_id)
        p2=self.c.preview(self.u,p.confirmation_id)
        self.assertTrue(p2.ready_to_place);self.assertEqual(self.c.place(self.u,p2.confirmation_id).status,"PLACED")
    def test_lifecycle(self):
        self.c.add(self.u,self.safe.id);o=self.c.place(self.u,self.c.preview(self.u).confirmation_id)
        for status in ["ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]:
            self.now+=15;self.assertEqual(self.c.track(self.u,o.order_id).status,status)
        self.code("CANCEL_NOT_ALLOWED",self.c.cancel,self.u,o.order_id)
    def test_cancel(self):
        self.c.add(self.u,self.safe.id);o=self.c.place(self.u,self.c.preview(self.u).confirmation_id)
        self.assertEqual(self.c.cancel(self.u,o.order_id).status,"CANCELLED")
        self.now+=100;self.assertEqual(self.c.track(self.u,o.order_id).status,"CANCELLED")
    def test_cart_qty_validation(self):
        for qty in [-1,101,True,1.5]:self.code("INVALID_QUANTITY",self.c.add,self.u,self.safe.id,qty)

if __name__=="__main__":unittest.main()
