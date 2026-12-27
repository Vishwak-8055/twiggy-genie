# Atlas upgrade
Location-first branding, clearer original satellite asset, less crowded home, compact filter disclosure, optional Meal Studio, cart counter, account dashboard and safe checkout method selection. Existing catalogue, MCP tools, voice/multilingual, group ordering and conversation features retained.

## Checkout
Cash on delivery, UPI, card, wallet, net banking are **simulated methods**. No real money, card fields, PINs, bank account numbers, payment gateway or payment credentials. The server stores only the method, binds it into the preview snapshot and invalidates prior confirmation when it changes. All existing price, diet, allergen, ownership and high-value rules continue to apply. Old orders use a default COD label when no method was recorded. New tables are added on server startup, without deleting prior data.

## Reproduce
- `python -m scripts.atlas_regression`: isolated REST and official MCP SDK integration against a fresh database, all five methods, confirmation invalidation, real MCP simulated placement, account isolation and persistence, logout and login; no external LLM.
- `python -m unittest discover -s tests -q`: 131 tests passed in the verification environment.
- `python -m scripts.visual_regression`: 58 WebP assets, 3,000 catalogue item associations, location flow and DOM-level functional checks, including cart counter, account dashboard and payment control. No browser layout/pixel certification: Chromium unavailable.
- Existing strict evaluation 35/40 is not changed or re-scored by this upgrade. Live model and microphone need verification on the target Codespace.
- Satellite asset is the existing 7920x7440 image; not new 8K satellite capture. Removed presentation tint and added full-resolution link.
