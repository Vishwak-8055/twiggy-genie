# GENIE Zenith — contextual selection and India night atlas

## Correctness
- Exact selection is a bounded grammar for **any** index 1–500, including ordinal/cardinal references, number sign, polite prefixes, and explicitly supported Hindi, Telugu and Hinglish phrases. This grammar does not contain catalogue items, prices, or hard-coded ordering answers. A user can select a currently displayed dish without another model request.
- The result list is scoped to the authenticated token, cart version and ten-minute expiry. The agent resolves the index against that list, calls the real MCP menu, rechecks item eligibility and total, uses the versioned MCP cart mutation and then preview. The order is not placed until explicit consent. Invalid, tentative, negative and ambiguous multi-index requests do not mutate the cart.
- Free-form requests still use the configured provider with code-based guardrails. A fast exact request may display “Fast MCP · AI configured” when an LLM is configured, or “Fast MCP · local mode” without one. Configuration does not prove a functioning provider. No key is embedded.
- Prior authentication, profile, allergy/diet safeguards, group ordering, receipts, saved addresses, live status simulation, marketplace and multilingual functionality remain in place.

## Source image, not AI-created geography
NASA Earth Observatory / NASA Science, **Black Marble 2016 Color**, native 500 m global tiled composite:
https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/
Source JPEG tiles, 21,600 × 21,600 each:
- https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144898/BlackMarble_2016_C1.jpg
  SHA-256 446fcc72755ebc3625f96d39f2bcb247016038b74c90c655a65991e6de71b3b5
- https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144898/BlackMarble_2016_D1.jpg
  SHA-256 449fdd6b2f6eec087f56b5a0dcee5ab3213ea0ade75ec746f38cea76f3acd442

Native regional crop: 66°E–99°E, 6°N–37°N, 240 pixels per degree, combined **7,920 × 7,440** without upscaling, with 3,960 × 3,720 and 1,980 × 1,860 downsampled previews. 8K image opens from the map's visible 8K link. Embedded local files: no NASA requests when the website runs. Map and pins use the same coordinate bounds. This is historical satellite imagery, not current lights, a street navigation map, or a political boundary map. The six city backgrounds are still generated illustrations, not verified photography.

## Food illustrations
Twelve new original biryani photographs generated as illustrations: four chicken, four veg, two paneer, one egg, one mutton. A stable dish ID maps to one of the family variants; the same item shows the same photo in results, cart, details and menus. No unrelated food image is assigned. All 3,000 catalogue names resolve to one of 58 assets. These are **not original restaurant photos**, verified ingredients or exact sizes. The synthetic competition dataset does not provide those facts. Repeated images remain possible across items, and images must not be used to infer allergen safety.

## Reproduce
```bash
python -m scripts.selection_regression
python -m scripts.stress_genie
node web/assets/orbit/tests/photos.test.cjs
python web/assets/orbit/tests/validate_assets.py
node web/assets/orbit/tests/logic.test.cjs
python -m scripts.certify
```
No actual transactions, provider requests or personal data are used by these tests. Live provider and actual microphone permission/latency require verification on the user's own browser. Browser automation is optional; the existing Chromium wrapper had no executable, and an attempted headless-shell setup returned HTTP 403. DOM and image-dimension checks are not visual browser certification. Hidden evaluator not accessible. Five strict reference-intent failures concern absent exact dataset matches, not claimed passes.

## Executed results
- 131 Python unit/integration tests passed.
- 26 separate real HTTP/MCP selection journeys passed, 3,000 parser index checks passed, and no order was placed in the selection suite.
- 25,361 deterministic stress cases passed, zero failures; 13 existing multi-turn MCP regression turns passed.
- Asset dimensions, all 3,000 dish/photo mappings, and Orbit navigation checks passed.
- Full certification passed: authenticated HTTP/MCP DOM integration, profile and group controls, checkout and persistence after service restart.
- Official evaluation: **35/40 strict**, zero constraint violations; 40/40 on the separately labeled feasibility-aware measure. Average 3.92 tool calls, 634.3 ms local latency on this execution host, $0 provider cost in local mode. See `ZENITH_EVAL_RESULTS.json`. Not a live LLM benchmark.
