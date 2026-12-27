# Twiggy Genie TRINITY
Three live experiences share the same authenticated user, cart, MCP checks, confirmation and order history. The intro creates an isolated guest token only after explicit dietary/allergen/budget review; existing authenticated profiles are reused. Location change preserves diet and allergies, with explicit warning if it clears the cart or address. Temporary profile connection failures do not discard the saved token. Sign-up/login/profile controls are retained.

## Catalogue provenance
The 120 restaurants and 3,000 dishes are the supplied challenge data (not an independently verified real restaurant directory). The restaurant directory includes all entries for the selected city or approximate zone; exact dataset coordinates and ratings are shown, not fabricated street addresses/real reviews. The 46 rendered food families are newly generated illustrative images, not original venue/restaurant/item photographs and not verification of ingredients, portion weights, packaging, allergy or cross-contact. Size labels are supplied catalogue names. Honest simulated-order feedback is kept. Menu eligibility and open status come from the actual authenticated menu API, and adds use the existing MCP-backed endpoint.

## Chat
General culinary explanation requests are display-only language-model calls, not ordering actions. No tools, credentials or restaurant descriptions are passed to that model request. Catalog-specific questions remain grounded in actual menu/cart facts; no verified ingredients or numeric nutrition data are fabricated. Food education can be unavailable if no provider is configured. Existing guards, explicit checkout, and order tracking are unchanged.

## Verify in a private Codespace
- Run python -m scripts.certify (isolated DB and local deterministic eval).
- With a local server running, run node scripts/trinity_smoke.js http://127.0.0.1:8000 and node scripts/trinity_guest_smoke.js http://127.0.0.1:8000. They create isolated test profiles and do not place orders. The former expects local mode for its educational fallback check.
- Run python -m scripts.certify --live-conversation with a configured model for live contextual interpretation.
- Run the browser opt-in certification and inspect ORBIT -> chat -> restaurant -> marketplace on desktop and mobile. DOM smoke tests are not visual browser tests.
- No claims of real delivery/payment: order lifecycle remains the competition's simulator.
