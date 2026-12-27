# Twiggy Genie Identity

This release adds an authenticated profile hub, independent per-user favourites, guest-to-registered conversion without dropping the cart, password rotation (other sessions revoked), contact details (unverified), birthday, theme/language/notification preferences, simulated rewards/referral tracking, and local support tickets. Existing address, ordering, and payment simulation are reused. No payment data, third-party support delivery, cash rewards or real coupons are provided.

The Restaurant and Marketplace Genie assistants search only. Marketplace users can explicitly press Add; server-side checkout controls remain unchanged. Search uses the local interpreter and can invoke the configured model to interpret unrecognized search wording; neither path places orders. Food safety uses catalogue labels, not guaranteed ingredient/cross-contact verification.

Run:
- python -m scripts.profile_hub_regression
- python -m unittest discover -s tests -q
- python -m scripts.visual_regression
- node scripts/genie_voice_smoke.js
- Optional: CHROMIUM_PATH=/path/to/chromium python -m scripts.profile_hub_browser (Playwright and Chromium required).

Verification in build environment: 135 existing Python tests, new isolated profile regression, existing DOM/HTTP/image tests and speech mock tests. Browser executable was unavailable (installed launcher points at missing binary); full pixel-level certification and physical microphone testing are pending. Browser speech recognition depends on supported Web Speech implementations/permissions; explicit microphone tap interrupts speech output. Continuous automatic acoustic barge-in during synthesized speech is not enabled to avoid feeding back Genie's own voice. Profile menu is original Twiggy navy/gold/ivory design; no GitHub UI copied.
