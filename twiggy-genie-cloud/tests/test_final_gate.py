import unittest,asyncio
from twiggy.agent import local_intent, exclusion_terms, reconcile_intent, Intent, Provider
from twiggy.languages import validate_incoming

class FinalSafetyTests(unittest.TestCase):
    def test_hinglish_suffix_exclusion(self):
        for spelling in ("moongphali","moongfali","mungphali","mungfali","peanuts"):
            for negative in ("nahi","nahin","bilkul nahi","bilkul bhi nahi"):
                i=local_intent(f"Bhai kuch teekha veg dikhao, ₹300 ke andar, {spelling} {negative}")
                self.assertEqual(i.action,"browse")
                self.assertEqual(i.exclude,["peanut"])
                self.assertEqual(i.budget,300)
                self.assertEqual(i.min_spice,4)
                self.assertEqual(reconcile_intent(f"{spelling} {negative}",i,Intent(action="discover")).exclude,["peanut"])
    def test_ingredient_negative_and_unknown(self):
        self.assertEqual(exclusion_terms("don't add peanuts")[0],["peanut"])
        self.assertEqual(exclusion_terms("sesame bilkul nahi")[1],["sesame"])
        self.assertEqual(local_intent("haan lekin ek hata do").action,"remove")
    def test_native_translation_negation_direction(self):
        for source in ("मूंगफली के बिना ₹300","పల్లీలు లేకుండా ₹300"):
            validate_incoming(source,"without peanuts under ₹300",exclusion_terms)
            with self.assertRaises(ValueError):
                validate_incoming(source,"with peanuts but no spice under ₹300",exclusion_terms)

    def test_provider_connections_reused_and_closed(self):
        async def run():
            provider=Provider()
            # Dummy values in-memory only; no requests are made.
            provider.key="test-only";provider.model="test-only"
            async with provider.lifespan():
                async with provider.connection() as first:
                    async with provider.connection() as second:self.assertIs(first,second)
                self.assertFalse(first.is_closed)
            self.assertTrue(first.is_closed)
            self.assertIsNone(provider._http)
        asyncio.run(run())
