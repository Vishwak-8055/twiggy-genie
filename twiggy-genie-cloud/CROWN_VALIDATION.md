# Crown — integrated home and checkout

The user-supplied Twiggy reference informed the navy / cream / amber layout. Crown adds the real composer in the hero, nearby catalogue dishes, three separate shopping modes, a sticky live basket, a compact payment panel, saved/manual delivery address and opt-in device location. Device location coordinates are reported with browser accuracy; no reverse geocoder is used. Manual addresses use city-centre estimates unless coordinates are supplied. Restaurant/dish details remain competition catalogue data and photos are illustrative.

The web app opts into `checkout_flow`. External MCP and existing evaluation API behavior are unchanged. On reviewing or requesting placement, the agent asks for address if missing, then a simulated payment method. An explicit payment selection is bound to session and current cart version; a fresh final preview is created via MCP. No payment details are collected, and no real money is charged. High-value and ordinary confirmation enforcement remain server-side. Saved address changes are transactional and revalidate the current cart; free-form explicit full address commands use the stated supported city or current city without geocoding. A bare city request opens the address form.

Voice: after one-time consent, final transcript submits when the recognition engine ends or after 3.5 seconds without a result. Hands-free mode is opt-in, pauses for replies/speech and open dialogs, stops on failure, page hide, order placement or manual stop. Browser voice support and permission remain external dependencies. Speech is not guaranteed to be available on every device.

Validation in development environment:
- Existing Python unit/integration tests: 135 passed.
- Crown isolated HTTP + real MCP checkout: passed.
- Existing UI/photo and new Crown DOM handler tests: passed (DOM emulation, not pixel rendering).
- Voice state machine mock recognition/output: passed.
- Actual Chromium, physical microphone, GPS permission/accuracy and live Gemini post-upgrade must be tested in the user's browser; Chromium binary unavailable here.
- No new official evaluation score claimed; previous strict score 35/40 with five catalogue feasibility discrepancies remains unchanged.
- No live provider charges or real transactions were attempted.
