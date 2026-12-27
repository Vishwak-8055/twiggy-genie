import asyncio, unittest
from twiggy.languages import detect_language,direct_request,validate_incoming,transaction_text
from twiggy.agent import Genie, Provider
from twiggy.models import Profile

class LanguageTests(unittest.TestCase):
    def test_detection(self):
        for phrase,lang in [("चिकन बिरयानी","hi-IN"),("చికెన్ బిర్యానీ","te-IN"),("chicken biryani","en-IN")]:
            self.assertEqual(detect_language(phrase),lang)
        self.assertEqual(detect_language("chicken biryani","hi-IN"),"hi-IN")
    def test_exact_consent_and_negation(self):
        for phrase in ("हाँ","అవును","avunu"):
            self.assertEqual(direct_request(phrase),"yes")
        for phrase in ("हाँ लेकिन नहीं","అవును కానీ వద్దు"):
            self.assertIsNone(direct_request(phrase))
        self.assertEqual(direct_request("ఎంపిక १३"),"choose option 13")
    def test_validation_rejects_missing_constraints(self):
        validate_incoming("मूंगफली के बिना ₹३००","without peanuts under ₹300")
        for source,translated in [("मूंगफली के बिना ₹३००","under ₹300"),("పల్లీలు లేకుండా 300","peanuts under 300"),("₹३००","₹400")]:
            with self.assertRaises(ValueError):validate_incoming(source,translated)
    def test_critical_messages(self):
        result={"kind":"preview","cart":{"items":[{"name":"Idli","quantity":2}],"total":286,"eta_minutes":23}}
        for lang in ("hi-IN","te-IN"):
            text=transaction_text(result,lang)
            self.assertIn("Idli × 2",text);self.assertIn("₹286",text);self.assertIn("23",text)
    def test_provider_translation_cannot_confirm(self):
        class Fake:
            enabled=True
            async def translate(self,*a,**k):return "yes",{}
        async def run():
            g=Genie(provider=Fake());s=g.state("u");s.pending={"confirmation_id":"secret"}
            async def forbidden(*a,**k):raise AssertionError("Must not reach commerce")
            g._chat=forbidden
            data=await g.chat("u","token",Profile(city="Hyderabad",diet="veg",budget=500),"हाँ लेकिन कुछ और दिखाओ")
            self.assertEqual(data["kind"],"clarify");self.assertIsNone(s.pending)
        asyncio.run(run())
    def test_general_native_request_reaches_normal_engine(self):
        class Fake:
            enabled=True
            async def translate(self,text,lang,*,incoming):
                return ("show vegetarian food under 300 without peanut" if incoming else "शाकाहारी विकल्प ₹300",{"total_tokens":10})
        async def run():
            g=Genie(provider=Fake())
            async def engine(*args):
                self.assertEqual(args[3],"show vegetarian food under 300 without peanut")
                return {"kind":"cart","message":"Vegetarian options ₹300","usage":{"total_tokens":5}}
            g._chat=engine
            result=await g.chat("u","token",Profile(city="Hyderabad",diet="veg",budget=500),"मूंगफली के बिना शाकाहारी खाना 300")
            self.assertEqual(result["message"],"शाकाहारी विकल्प ₹300")
            self.assertEqual(result["usage"]["total_tokens"],25)
            self.assertEqual(result["message_english"],"Vegetarian options ₹300")
        asyncio.run(run())
