"""Adversarial tests for persistence, isolation, consent and cross-channel safeguards."""
import tempfile, unittest
from pathlib import Path
from twiggy.agent import local_intent,explicit_limit_error
from twiggy.commerce import Commerce,CommerceError
from twiggy.models import Profile

class Reliability(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.c=Commerce(Path(self.tmp.name)/"isolated.sqlite3")
        self.p=Profile(city="Hyderabad",diet="veg",budget=5000)
        self.token=self.c.new_eval_user(self.p)
        self.u=self.c.authenticate(self.token)[0]
        self.safe=next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,self.p))
    def tearDown(self):self.tmp.cleanup()
    def fails(self,code,f,*args,**kwargs):
        with self.assertRaises(CommerceError) as cm:f(*args,**kwargs)
        self.assertEqual(cm.exception.code,code)
    def test_natural_allergy_wording(self):
        for query,allergen in [("Get me dosa, I have a peanut allergy","peanut"),("I can't eat dairy. Suggest lunch","dairy"),("dosa with allergens: peanut","peanut"),("I am allergic to shellfish","shellfish")]:
            with self.subTest(query=query):self.assertIn(allergen,local_intent(query).exclude)
        self.assertEqual(local_intent("I am allergic to peanuts").action,"clarify")
    def test_strict_ambiguity_and_numbers(self):
        for q in ["dosa under -100","order 2.5 dosa","order 0 dosa"]:
            self.assertIsNotNone(explicit_limit_error(q),q)
        self.assertEqual(local_intent("dosa under 500 and under 100").budget,100)
        self.assertEqual(local_intent("vegetarian in Mumbai under 300").city,"Mumbai")
        self.assertEqual(local_intent("remove dosa").action,"remove")
        self.assertEqual(local_intent("I don't want dosa").action,"clarify")
        self.assertEqual(local_intent("add 2 dosas").quantity,2)
        self.assertEqual(local_intent("I want 2 dosas").quantity,2)
    def test_request_cap_every_channel(self):
        self.c.save_agent_context(self.u,{"budget":self.safe.price})
        self.c.add(self.u,self.safe.id)
        self.fails("REQUEST_BUDGET_EXCEEDED",self.c.add,self.u,self.safe.id)
        self.assertEqual(self.c.cart(self.u).total,self.safe.price)
        old=self.c.preview(self.u)
        self.c.save_agent_context(self.u,{"budget":self.safe.price-1})
        self.fails("REQUEST_BUDGET_EXCEEDED",self.c.preview,self.u)
        self.fails("REQUEST_BUDGET_EXCEEDED",self.c.place,self.u,old.confirmation_id)
        self.assertEqual(self.c.add(self.u,self.safe.id,0,"set").total,0)
    def test_allergy_guard_persisted(self):
        dish=next(d for d in self.c.catalog.dishes.values() if "peanut" in d.allergens and not self.c.catalog.blocked(d,self.p))
        self.c.save_agent_context(self.u,{"exclude":["peanut"]})
        self.fails("REQUEST_CONSTRAINT_VIOLATION",self.c.add,self.u,dish.id)
        self.assertFalse(self.c.cart(self.u).items)
    def test_unknown_exclusions_block_preview_but_not_removal(self):
        self.c.add(self.u,self.safe.id,2)
        review=self.c.preview(self.u)
        self.c.save_agent_context(self.u,{"unverified_exclusions":["unknown ingredient"]})
        self.fails("UNVERIFIED_EXCLUSION",self.c.preview,self.u)
        self.fails("UNVERIFIED_EXCLUSION",self.c.place,self.u,review.confirmation_id)
        self.assertEqual(self.c.add(self.u,self.safe.id,1,"set").items[0].quantity,1)
        self.assertFalse(self.c.add(self.u,self.safe.id,0,"set").items)
    def test_context_change_revokes_previous_review(self):
        self.c.add(self.u,self.safe.id)
        review=self.c.preview(self.u)
        self.c.save_agent_context(self.u,{"budget":5000})
        self.fails("INVALID_CONFIRMATION",self.c.place,self.u,review.confirmation_id)
    def test_stale_cart_and_context_cannot_return_after_reset(self):
        _,_,version=self.c.agent_snapshot(self.u)
        self.c.clear_cart(self.u)
        self.fails("STALE_CART",self.c.add,self.u,self.safe.id,expected_cart_version=version)
        self.fails("STALE_CART",self.c.preview,self.u,expected_cart_version=version)
        self.fails("STALE_CART",self.c.save_agent_context,self.u,{"exclude":["peanut"]},version)
        self.assertIsNone(self.c.load_agent_context(self.u))
    def test_external_checkout_resets_context(self):
        self.c.save_agent_context(self.u,{"budget":self.safe.price})
        self.c.add(self.u,self.safe.id)
        self.c.place(self.u,self.c.preview(self.u).confirmation_id)
        self.assertIsNone(self.c.load_agent_context(self.u))
    def test_revoke_one_session_only(self):
        other=self.c.new_eval_user(self.p)
        self.c.revoke_session(self.token)
        self.assertIsNone(self.c.authenticate(self.token))
        self.assertIsNotNone(self.c.authenticate(other))
    def test_batch_rolls_back_if_second_dish_fails(self):
        before=self.c.cart(self.u)
        self.fails("NOT_FOUND",self.c.add_batch,self.u,[{"dish_id":self.safe.id,"quantity":1},{"dish_id":"D-invalid","quantity":1}])
        self.assertEqual(before,self.c.cart(self.u))
    def test_batch_checks_persisted_budget_and_allergens(self):
        second=next(d for d in self.c.catalog.dishes.values() if d.id!=self.safe.id and not self.c.catalog.blocked(d,self.p))
        self.c.save_agent_context(self.u,{"budget":self.safe.price})
        self.fails("REQUEST_BUDGET_EXCEEDED",self.c.add_batch,self.u,[{"dish_id":self.safe.id},{"dish_id":second.id}])
        self.assertFalse(self.c.cart(self.u).items)
        self.c.save_agent_context(self.u,{"exclude":["peanut"]})
        unsafe=next(d for d in self.c.catalog.dishes.values() if not self.c.catalog.blocked(d,self.p) and "peanut" in d.allergens)
        self.fails("REQUEST_CONSTRAINT_VIOLATION",self.c.add_batch,self.u,[{"dish_id":self.safe.id},{"dish_id":unsafe.id}])
        self.assertFalse(self.c.cart(self.u).items)
    def test_batch_single_revision_and_stale_replay(self):
        other=next(d for d in self.c.catalog.dishes.values() if d.id!=self.safe.id and not self.c.catalog.blocked(d,self.p))
        before=self.c.cart(self.u)
        lines=[{"dish_id":self.safe.id,"quantity":2},{"dish_id":other.id,"quantity":1}]
        after=self.c.add_batch(self.u,lines,expected_cart_version=before.version)
        self.assertEqual(after.version,before.version+1)
        self.assertEqual(after.total,self.safe.price*2+other.price)
        self.fails("STALE_CART",self.c.add_batch,self.u,lines,expected_cart_version=before.version)
        self.assertEqual(after,self.c.cart(self.u))
