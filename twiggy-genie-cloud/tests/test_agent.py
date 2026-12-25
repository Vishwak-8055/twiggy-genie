import unittest
from twiggy.agent import local_intent,eligible,valid_cart,ceiling
from twiggy.models import Profile
from twiggy.commerce import Commerce,CommerceError
from pathlib import Path
import tempfile
class AgentTests(unittest.TestCase):
    def test_extract_constraints(self):
        i=local_intent("spicy vegetarian under ₹300 within 30 minutes no peanuts")
        self.assertEqual((i.diet,i.budget,i.eta,i.min_spice,i.exclude),("veg",300,30,4,["peanut"]))
    def test_qty(self):
        self.assertEqual(local_intent("make it two").quantity,2)
        self.assertEqual(local_intent("chicken biryani for two").quantity,2)
    def test_swap(self):
        self.assertEqual(local_intent("swap paneer for something less spicy").action,"swap")
        self.assertIsNone(local_intent("swap paneer for something less spicy").query)
    def test_conservative_egg(self):
        p=Profile(city="Pune",diet="nonveg",allergens=["egg"])
        self.assertFalse(eligible({"veg_type":"egg","allergens":[]},local_intent("egg fried rice"),p))
    def test_hard_turn_budget_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Commerce(Path(tmp)/"test.sqlite")
            p=Profile(city="Bengaluru",diet="veg",budget=10000)
            u=c.authenticate(c.new_eval_user(p))[0]
            d=next(d for d in c.catalog.dishes.values() if not c.catalog.blocked(d,p))
            with self.assertRaises(CommerceError):c.add(u,d.id,max_total=d.price-1)
            self.assertEqual(c.cart(u).total,0)


    def test_hinglish(self):
        i=local_intent("mujhe teekha veg khana 300 ke andar 30 minute mein bina moongfali")
        self.assertEqual((i.diet,i.budget,i.eta,i.exclude,i.min_spice),("veg",300,30,["peanut"],4))
        self.assertEqual(local_intent("do kar do").quantity,2)
    def test_multiple_allergens(self):
        self.assertEqual(set(local_intent("vegetarian without peanut and dairy").exclude),{"peanut","dairy"})
    def test_atomic_request_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            c=Commerce(Path(tmp)/"test.sqlite");p=Profile(city="Bengaluru",diet="nonveg",budget=10000)
            u=c.authenticate(c.new_eval_user(p))[0]
            d=next(d for d in c.catalog.dishes.values() if not c.catalog.blocked(d,p) and d.veg_type=="nonveg")
            with self.assertRaises(CommerceError):c.add(u,d.id,guard={"diet":"veg"})
            self.assertEqual(c.cart(u).total,0)
    def test_memory_privacy_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=[1000.]
            path=Path(tmp)/"test.sqlite"
            c=Commerce(path,clock=lambda:now[0]);p=Profile(city="Bengaluru",diet="veg",budget=10000)
            u=c.authenticate(c.new_eval_user(p))[0];v=c.authenticate(c.new_eval_user(p))[0]
            d=next(d for d in c.catalog.dishes.values() if not c.catalog.blocked(d,p))
            self.assertFalse(c.memory(u)["enabled"])
            c.memory_settings(u,True);now[0]+=1
            c.add(u,d.id);order=c.place(u,c.preview(u).confirmation_id)
            self.assertEqual(c.memory(u)["favorites"][0]["dish_id"],d.id)
            self.assertEqual(c.memory(v)["favorites"],[])
            c.save_agent_context(u,{"budget":300})
            c=Commerce(path,clock=lambda:now[0])
            self.assertEqual(c.load_agent_context(u),{"budget":300})
            self.assertEqual(c.memory(u)["favorites"][0]["dish_id"],d.id)
            now[0]+=1;c.memory_settings(u,True,forget=True)
            self.assertEqual(c.memory(u)["favorites"],[])
            self.assertEqual(len(c.orders(u)),1)
    def test_memory_cancelled_not_learned(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=[1000.]
            c=Commerce(Path(tmp)/"test.sqlite",clock=lambda:now[0]);p=Profile(city="Bengaluru",diet="veg",budget=10000)
            u=c.authenticate(c.new_eval_user(p))[0];c.memory_settings(u,True);now[0]+=1
            d=next(d for d in c.catalog.dishes.values() if not c.catalog.blocked(d,p))
            c.add(u,d.id);order=c.place(u,c.preview(u).confirmation_id);c.cancel(u,order.order_id)
            self.assertEqual(c.memory(u)["favorites"],[])
