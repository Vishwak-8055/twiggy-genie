import unittest,asyncio,json
from unittest.mock import patch
from twiggy.agent import Provider,Intent,reconcile_intent,local_intent,eligible,valid_cart,ceiling,explicit_limit_error
from twiggy.models import Profile
from twiggy.commerce import Commerce,CommerceError
from pathlib import Path
import tempfile
class AgentTests(unittest.TestCase):
    def test_extract_constraints(self):
        i=local_intent("spicy vegetarian under ₹300 within 30 minutes no peanuts")
        self.assertEqual((i.diet,i.budget,i.eta,i.min_spice,i.exclude),("veg",300,30,4,["peanut"]))
    def test_mild_language_not_spicy(self):
        for phrase in ("nothing too spicy","not too spicy","not very spicy","mild","no spice"):
            i=local_intent("Surprise me with a vegetarian dinner under ₹350. "+phrase)
            self.assertEqual((i.action,i.min_spice,i.max_spice),("discover",None,2),phrase)
        self.assertEqual(local_intent("non-vegetarian dinner").diet,"nonveg")
        self.assertEqual(local_intent("something nice").action,"clarify")
    def test_model_cannot_override_explicit_mild_constraint(self):
        text="Surprise me with a delicious vegetarian dinner under ₹350 in Hyderabad. Nothing too spicy."
        class FakeClient:
            async def __aenter__(self):return self
            async def __aexit__(self,*args):pass
            async def post(self,*args,**kwargs):
                class Response:
                    def raise_for_status(self):pass
                    def json(self):
                        return {"choices":[{"message":{"tool_calls":[{"function":{"name":"interpret_request","arguments":json.dumps({"action":"discover","query":"vegetarian dinner","min_spice":4,"budget":999})}}]}}],"usage":{}}
                return Response()
        provider=Provider();provider.key="test-only";provider.model="test-only"
        with patch("twiggy.agent.httpx.AsyncClient",return_value=FakeClient()):
            intent,_=asyncio.run(provider.parse(text,{},local_intent(text)))
        self.assertEqual((intent.query,intent.min_spice,intent.max_spice,intent.budget), (None,None,2,350))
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
    def test_unknown_ingredient_and_limits(self):
        self.assertEqual(local_intent("dosa without peanuts and sesame").unverified_exclusions,["sesame"])
        self.assertEqual(local_intent("vegetarian without peanut and dairy").unverified_exclusions,[])
        self.assertEqual(local_intent("dosa no more than ₹300").budget,300)
        self.assertEqual(local_intent("under ₹2,000").budget,2000)
        self.assertEqual(local_intent("no meat biryani").diet,"veg")
        for request in ("order 101 dosa","under 0","under 300.5","within 300 minutes"):
            self.assertIsNotNone(explicit_limit_error(request),request)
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

    def test_live_prompt_model_conflicting_interpretation(self):
        text="Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts"
        bad=Intent(action="discover",query="peanuts",cuisine="vegetarian",restaurant="something",exclude=["peanuts","tree_nut"],unverified_exclusions=["without peanuts","peanut allergy"],budget=100,eta=15,quantity=30,min_spice=5)
        out=reconcile_intent(text,local_intent(text),bad)
        self.assertEqual(out.model_dump(),local_intent(text).model_dump())
    def test_unknown_ingredient_remains_fail_closed(self):
        text="Order dosa without peanuts and sesame"
        out=reconcile_intent(text,local_intent(text),Intent(action="discover",exclude=["peanuts"],unverified_exclusions=[]))
        self.assertEqual(out.exclude,["peanut"])
        self.assertIn("sesame",out.unverified_exclusions)
    def test_model_recognized_extra_grounded_allergy(self):
        text="Order dosa; cashews give me a reaction"
        out=reconcile_intent(text,local_intent(text),Intent(action="discover",exclude=["tree_nut","soy"]))
        self.assertEqual(out.exclude,["tree_nut"])
    def test_information_request_does_not_reuse_invented_option_number(self):
        for text in ("What allergen labels are listed on my choice?", "What is the price of my food?", "How spicy is my current cart?"):
            with self.subTest(text=text):
                out=reconcile_intent(text,local_intent(text),Intent(action="inspect",option=2))
                self.assertEqual(out.action,"inspect")
                self.assertIsNone(out.option)
    def test_information_request_preserves_explicit_option_number(self):
        text="What are the allergens in option 1?"
        out=reconcile_intent(text,local_intent(text),Intent(action="inspect",option=2))
        self.assertEqual(out.option,1)
    def test_model_missing_explicit_quantity_and_limit(self):
        text="Order 2 dosas under ₹500"
        out=reconcile_intent(text,local_intent(text),Intent(action="discover",quantity=99,budget=1000))
        self.assertEqual((out.quantity,out.budget),(2,500))
    def test_model_query_cannot_echo_exclusion_or_generic_request(self):
        text="Find me something spicy and vegetarian under ₹300, arriving within 30 minutes, without peanuts"
        for query in ("without peanuts","something spicy and vegetarian under","peanuts","spicy and vegetarian"):
            with self.subTest(query=query):
                out=reconcile_intent(text,local_intent(text),Intent(action="discover",query=query))
                self.assertIsNone(out.query)
