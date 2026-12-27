## Intelligence safety refinement
Unknown ingredient exclusions now cause explicit refusal and persist as an ordering block until a profile/cart reset. New guard tests cover invalid limits, first-request mild meals and provider failure diagnostics. Provider failures are identified by sanitized status only; no secret or raw response is exposed. 68 backend tests passed. Local strict official evaluation remains 35/40 (separate feasibility-aware 40/40, zero observed violations); real LLM requires an authorized provider.

## Live marketplace upgrade
In addition to the Genie assistant, the live web app supports catalogue search, price/cuisine/ETA filters, menu viewing, exact-dish MCP cart additions, and assisted ordering. Manual adds are checked against the user profile and retained request constraints in the commerce transaction, and invalidate prior Genie approval. Local fallback recognizes official canonical dish names. The optional LLM is provided via an authorized OpenAI-compatible key/model and remains unverified on a real provider. 64 backend tests passed, including guarded manual selection; actual browser verification is pending.

# Twiggy Genie — Live Cloud Source

**Cloud edition:** deploy via Render (free trial, Singapore, Python, no Docker installation). Run `python -m scripts.fetch_dataset` before local testing. Offline preview source and raw dataset fixtures are deliberately excluded from this public-source edition. The previous architecture notes describe optional offline features available only in the separate local package. The official eval summary is included; regenerate detailed cases with the evaluation script. This Render blueprint is for a temporary demonstration: SQLite on the free ephemeral filesystem resets on spin-down/restart. Durable storage, live LLM and external client verification are pending.

# Twiggy Genie · Live application — Nova
**India AI Open Round 2 · AI Engineer (Build)**

## Run the actual application (not the offline preview)
This release contains the authenticated Python commerce API, official MCP SDK server and streaming web agent. Run `python -m scripts.launch --no-browser` in the project environment, then open `http://127.0.0.1:8000/`. Data persists in SQLite. The ordering lifecycle is simulated as required by the brief. The deterministic parser is the default, with an optional OpenAI-compatible LLM configured locally. Do not disable Smart App Control: if a native dependency is blocked on Windows, use an approved supported environment such as an existing Docker or WSL installation, or a separately authorized remote host. The local launcher now holds its actual listener throughout startup; same-port restart passed in Linux.

`python -m scripts.live_smoke` runs the exact user prompt via the actual SSE API and real MCP tools, checks ₹286 / 23 min, user isolation, explicit confirmation and SQLite order persistence after restarting the server. No live provider, Windows or browser runtime claim is made.


A secure commerce foundation and genuine authenticated Streamable HTTP MCP server with a working conversational orchestration layer. All orders are simulated. This is a development checkpoint, **not the completed competition submission**.

## Verified features
- Original dataset IDs preserved: 120 restaurants, 3,000 dishes, six cities and 40 sample intents.
- Signup/login, separate per-user profile, salted scrypt password hashes, random bearer tokens stored only as SHA-256 hashes with expiry.
- REST API and eight typed official MCP SDK tools on `/mcp`.
- Dietary and listed-allergen constraints, city isolation, closure checks, quantity and aggregate budget validation.
- Distance-based simulated ETA: preparation time + Haversine distance divided by assumed 25 km/h speed, rounded up. If profile coordinates are absent, the documented city centre is the simulation default. No real-world routing or cross-contact guarantee.
- Transactional cart edits and replacements, single-use five-minute preview confirmations bound to the user, cart version, and exact profile/snapshot.
- Additional explicit high-value review above ₹2,000 before checkout.
- Simulated order lifecycle, owner-only tracking and cancellation before preparation.
- Restaurant descriptions are excluded from every MCP/REST menu/search response; the original dataset remains unchanged.

## Stage 8 — Nova
A clean-sheet daylight interface with a concise request composer, large food scene, persistent cart, actual dish comparisons, rotatable CSS 3D table, dish passport, and procedural orthographic city. Photography is original illustrative artwork rather than restaurant photos or photorealistic 3D meshes. The city is a schematic simulation (not GPS). Visual quantities in the live app use an authenticated endpoint that calls the same MCP tools, enforces recorded intent and profile restrictions, and invalidates old consent before any edit.

### Offline ordering demo (no installation)
Open the separately provided `Twiggy-Genie-Nova.html` in Chrome or Edge. It embeds the official 120 restaurants and 3,000 dishes with descriptions excluded, a bounded deterministic local demo engine, and three prevalidated starting examples. Type supported food requests, compare alternatives, inspect dishes, change profile and quantities, review, explicitly confirm a **simulated** order, and watch its status. Order history and preference memory are in-memory only; no account, network, API keys, real LLM, MCP connection, payments, or actual delivery. Unknown exclusions are conservatively refused. Group and speech features require the live app and are hidden in this offline file. This demo is not the competition evaluation engine. Real MCP tests use the separate authenticated Python server.

The standalone is isolated by CSP (no connections or form submissions); full local fixture/engine files are kept outside the live web root. The actual server never loads those scripts. The native MCP dependency was blocked by Windows Smart App Control on the user's laptop. Do not disable Windows security; the server needs an approved compatible environment. No deployment was performed.

Validation: 63 backend tests (including SDK interoperability, authenticated visual cart edits, multitem isolation and consent), 104 offline engine assertions, a DOM-contract smoke exercising actual JavaScript, asset/structure checks, and a fresh 40-intent benchmark. Chromium is missing from the current execution environment and the browser policy blocks local file access; real-browser rendering and pixel-level/mobile visual QA remain pending. DOM-contract tests are not browser tests. Reproduce with:
```bash
python -m unittest discover -s tests -q
node scripts/test_offline.js
node scripts/studio_logic_smoke.js
python -m scripts.export_standalone --output Twiggy-Genie-Nova.html
```

## Quick start (Windows)

Extract the complete Stage 8 package into a fresh folder. Double-click RUN-TWIGGY.cmd to create the project-local virtual environment if needed and open the local website. For private optional model configuration, use RUN-TWIGGY-LLM.cmd. No API key is required for local mode. The Python launcher was verified via HTTP health and frontend response; Windows batch and real browser startup still need device testing.

### Manual PowerShell setup
Extract the archive into a dedicated development directory. Use Python 3.12 or 3.13. From the extracted `twiggy-genie` folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m uvicorn twiggy.main:app --host 127.0.0.1 --port 8000
```

If Python 3.12 is unavailable, use `py -3.13` for the first command. Dependencies are pinned to versions tested in this development environment. There is no API key, GPU requirement or paid service for this checkpoint. No system-level installation or privilege elevation is required.

Web application: http://127.0.0.1:8000/

Health: http://127.0.0.1:8000/health

REST API documentation: http://127.0.0.1:8000/docs

## Automated evaluation token contract
In another PowerShell tab:
```powershell
$profile = @{ diet="veg"; allergens=@("peanut"); city="Bengaluru"; budget=500 } | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/eval/token" -ContentType "application/json" -Body $profile).token
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/profile" -Headers @{Authorization="Bearer $token"}
```
Every call creates a new isolated evaluation user. Keep the bearer token private. Test tokens expire after 24 hours; signup/login tokens expire after seven days. Do not commit tokens, databases, credentials or `.env` files. Evaluation-token generation is enabled by default to satisfy the evaluator contract; disable it with `TWIGGY_EVAL_ENABLED=0` outside competition evaluation deployments.

## MCP connection
Transport: Streamable HTTP; endpoint `http://127.0.0.1:8000/mcp`. Set the request header `Authorization: Bearer <token>` in a compatible client. For a remote evaluator, deploy behind HTTPS and explicitly configure the host and resource URL (see configuration below).
The included real SDK client integration test connects over TCP, initializes, lists all tools, verifies output schemas and completes a checkout/cancellation round trip. It is executed automatically with the test command.

### Tool contract
| Tool | Key arguments |
|---|---|
| search_restaurants | optional `query`, `cuisine`, `city`, `max_price`, `min_rating`, `max_eta_minutes`, `min_spice`, `max_spice`, `veg`, `diet`, `limit` |
| get_menu | `restaurant_id`, optional `eligible_only` |
| add_to_cart | `dish_id`, `quantity`, optional `mode` (add/set/remove), `replace_dish_id` |
| view_cart | none |
| preview_order | optional `acknowledge_confirmation_id` for high-value review |
| place_order | `confirmation_id` |
| track_order | `order_id` |
| cancel_order | `order_id` |

External assistants must show the cart and obtain explicit human approval before placement. The backend can verify possession, expiry, snapshot and single use of a confirmation, but cannot independently prove that a remote assistant actually obtained human consent; Genie’s own agent implements a separate human-confirmation gate; the direct MCP contract still relies on the external assistant obtaining human consent.

High-value workflow: preview → ask for additional approval → call preview again with the first confirmation ID → show the final preview → obtain final approval → place with the new ID. Changing the cart or profile invalidates old IDs. Cart over budget is rejected, not silently accepted. A profile update is an explicit authenticated operation and resets the cart.

## Configuration
The default is local-only. Environment variables:
- `TWIGGY_DB`: SQLite file path. Default `twiggy.sqlite3`.
- `TWIGGY_EVAL_ENABLED`: `1` or `0`.
- `TWIGGY_ALLOWED_HOSTS`: comma-separated allowed Host values. Defaults to local host patterns.
- `TWIGGY_ALLOWED_ORIGINS`: comma-separated allowed browser Origins. Defaults to local origins.
- `TWIGGY_ISSUER_URL` and `TWIGGY_RESOURCE_URL`: deployment-specific URLs for MCP auth metadata; for example, resource URL is the public HTTPS endpoint ending in /mcp.

The bearer-token mechanism implemented here meets the test token contract, not a complete OAuth authorization server. Public deployment still requires HTTPS, edge rate limits, abuse protection, persistent storage, hardened secret/configuration management, data-retention decisions and production verification. Do not expose the local development server directly to the internet.

## Genie agent and reproducible evaluation
`POST /api/genie/chat` accepts `{"message":"spicy vegetarian food under 300"}` and the same bearer token. The agent communicates with the official MCP server over real Streamable HTTP. The response includes structured cart or order data, a message, and sanitized tool trace. `POST /api/genie/stream` sends SSE tool-completion events as they occur, then a final result. It is tool-event streaming, not token-by-token model streaming.

The local parser uses general food vocabulary, explicit constraints and a deterministic action policy. An optional OpenAI-compatible provider extracts a structured intent through function calling; it cannot invoke checkout. The deterministic code calls MCP tools and handles consent. No provider key required for local mode. Provider enablement (PowerShell; configure locally, never paste secrets in chat):
```powershell
$env:GENIE_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai"
$env:GENIE_MODEL="<your supported model ID>"
# Set GENIE_API_KEY privately as an environment variable or secret in the host.
```
Live provider requests were not verified here. Provider model compatibility must be tested with a real, authorized key and exact model. If provider inference fails the system identifies local fallback; no automatic purchase is permitted.
Default internal MCP URL is http://127.0.0.1:8000/mcp; override TWIGGY_MCP_URL if the server runs on a different port. Only set a trusted server URL. Run a single worker for pending checkout/cancellation consent and per-user conversation locks. Authenticated intent constraints are persisted in SQLite, while restart loses pending agent consent (safe failure). Profiles, carts, orders and opt-in preference settings are persisted separately.

### Stage 3: personalization, tracking and guardrails
- `GET /api/genie/memory`: inspect the authenticated user's opt-in preference memory.
- `PUT /api/genie/memory` accepts `{"enabled":true,"forget":false}`. Explicit opt-in learns only from subsequent non-cancelled orders. Turning memory off or using `forget:true` excludes previous orders from preference ranking, without erasing transactional order history. Memory contains no raw chat log and is not sent to the model.
- "my usual" or "reorder" selects a current eligible favorite through MCP, adds one portion and always previews. History ranks only already-eligible choices; budget/diet/allergens cannot be bypassed.
- `GET /api/orders/{order_id}/events` streams authenticated owner-only status transitions as SSE. It terminates at DELIVERED/CANCELLED, token expiry, disconnect or a 76-second bound. Use fetch with Authorization header instead of putting the bearer token in a URL.
- "cancel order" shows a separate cancellation review; explicit yes is required. No new placement can use cancellation consent.
- Local English/Hinglish phrases such as "mujhe teekha veg khana 300 ke andar 30 minute mein bina moongfali", "do kar do" and "haan" work. Supported phrases are bounded, not a claim of full translation or speech recognition. Hinglish replies include a bilingual action message.
- Request-level allergens, diet, ETA and spice requirements are passed to the atomic cart-write guard. A rejected write rolls back entirely. Additional restrictions never override the authenticated profile.
- Persisted intent constraints survive restart, but pending approval IDs remain process-local; user must review again after restart.

### Verified results
**63 automated tests passed, zero failures**. Official sample-intent run: **35/40 (87.5%)**, zero observed constraint violations, 3.85 average tool calls, 147.9 ms average local end-to-end latency, $0 model cost. These are local deterministic mode measurements, not external-model performance. Evaluation checks initial behavior and completes the actual confirmation flow when a preview exists. A separate feasibility-aware audit reports **40/40 (100%) correct handling**, counting a failed exact outcome only if an independent catalog scan proves zero requested matches, the agent refuses without cart mutation or order, and any alternatives meet constraints. This is a non-official supplementary metric; strict expected-outcome success remains 35/40. Unavailable exact items are recorded as failures rather than silently changing the request: intent 5 (Pune paneer biryani absent), 15 and 29 (eligible chicken biryani absent in requested cities), 20 and 34 (no eligible dessert in requested city). The agent provides alternatives when possible without automatically placing or substituting.
`EVAL_RESULTS.json` includes every case, checks, trace count, elapsed time and result. Reproduce on a running server:
```bash
python scripts/audit_dataset.py
python -m unittest discover -s tests -v
python scripts/evaluate.py --base http://127.0.0.1:8000
```
## Dataset notes
The supplied dataset includes 8 abnormal restaurant descriptions containing embedded instructions. These are treated as untrusted data. A reproducible audit is in `DATASET_AUDIT.json`. The original README claims spice levels 1–5, but 430 dishes have level 0; the validated model therefore accepts 0–5. The exact “Spice House 7” from intent 6 is absent, and there is no paneer biryani in Pune for intent 5. The agent must report these honestly, offer safe alternatives/clarify, and never fabricate a match.

## Next stage
1. Verify optional LLM provider with authorized credentials and benchmark live mode.
2. Browser and device verification, UI polish, real microphone and speech verification.
3. Group ordering or other bonus features if time permits; richer multilingual testing.
4. Deployment, independent client testing on public URL, performance/security review and walkthrough.

See ARCHITECTURE.md for invariants, assumptions and threat informants.

## Stage 4: Living Food Experience
Integrated responsive web app at /. Original generated culinary hero and stylized CSS perspective dining table show actual cart items rather than photoreal 3D models of each dish. Authenticated REST/SSE routes connect to the real MCP agent. Demo and account sign-in, profile editing, streaming tool trace, cart, explicit consent, order history, live status, memory controls and optional browser speech input/output. Recognition may use the browser speech provider; permission and transcript review are required. Local HTTP assets and JS syntax verified; visual/browser runtime certification remains pending because Chromium binary is missing. Optional test: run server, install playwright and Chromium in the project venv, then run python scripts/browser_smoke.py. This creates a simulated demo account and desktop/mobile screenshots, not real orders.


## Stage 5: Genie Together and deployment hardening
The group workflow exposes authenticated create/join/view/search/edit/import endpoints. The invitation is opaque, hashed server-side, expires in two hours, and is shared via a URL fragment instead of a query or bearer-token URL. Membership is required, same-city profiles only, maximum 12 participants. Search and atomic shared cart edits validate every current member's diet/allergens/open restaurant/city, host total budget and each participant's contribution budget. No member's personal profile is exposed. Only host may import into an empty personal cart; the group is frozen. The host cart remains bound to participant constraints until cleared or placed. Profile changes are rechecked at checkout. Imported cart requires the standard preview/consent mechanism; no order is placed by import. Separate browser identities are required to test the guest link. Group HTTP integration was verified; the browser UI itself still needs browser certification.

Local hardening: bounded process-local rate limits for evaluation-token issuance, account endpoints, agent endpoints and group creation/join, security headers, CSP for web pages/assets, no-store API responses. No proxy-supplied IP is trusted. These controls supplement, not replace, HTTPS, edge limits, monitoring and durable storage.

Deployment configuration: Dockerfile (not built here), single-worker launcher, explicit public HTTPS origin option. See DEPLOYMENT.md for local and remote acceptance criteria and WALKTHROUGH.md for judge demo. No public repository or deployment has been created yet. Existing private ZIP is not submission-ready on its own.

Stage 8.1 composer hotfix: standalone export now handles Enter, Send and form fallback explicitly, shows startup/response directly below the composer, and tests the exact user prompt in the exported artifact using a DOM stub (₹286 / 23 min). Actual Windows/browser behavior remains unverified.

## Atelier — visual marketplace and conversation repair

The live app now puts the full conversation, request-constraint chips, MCP trace and
composer together above the catalogue, next to the retained interactive meal studio
and simulated 3D city. Every open, profile-eligible matching dish is available in
the REST marketplace (MCP search remains bounded to five matching dishes per
restaurant, with request allergen filtering before that limit). Browse eight
cuisines, filter price, time, spice and restaurant rating, sort dish ratings/prices/
ETAs, inspect detailed records, and compare up to three dishes. All cart mutations
still go through authenticated MCP and recheck request guards. Create a new meal
to clear request-specific restrictions while preserving the account profile.

The 12-photo atlas is original generated illustrative food imagery, encoded as a
437 KiB WebP. It is explicitly illustrative, not a photo of the exact listed
dish. Official dish and restaurant ratings remain unchanged. No customer reviews
were supplied by the dataset. A new authenticated feedback endpoint allows a user
to submit or update a rating/comment for an item in their own **delivered simulated
order**. Comments are rendered as text, labeled simulation feedback, and are never
sent to the agent. They are distinct from catalogue ratings. No real delivery,
payment, actual restaurant review or cross-contact guarantee is represented.

Fix: explicit mild language such as "nothing too spicy" cannot become a spicy
search, even when the model emits inconsistent constraints. Generic meals are
not literal catalogue queries. A non-vegetarian request conflicting with a
vegetarian/Jain/eggetarian profile asks for a profile decision, not an unsafe
substitution. The model remains optional and cannot bypass checkout guards.
Codespaces launcher binds the private forwarded port safely with
`python -m scripts.launch --llm --host 0.0.0.0 --no-browser`; local default stays
loopback. Use an authorized existing provider key, hidden input, and a private
forwarded port.

Verification (local model mode, actual HTTP + official MCP SDK):
- 74/74 backend unit and integration tests, including reported mild request,
  diet conflict, model response contradiction mock, review ownership and feedback.
- DOM-contract test with actual authenticated REST/MCP/SSE: catalogue, detail,
  compare, exact reported request, constraint disclosure, preview and consent;
  passed. This is **not** a real browser-rendering test.
- Official 40-intent run: **35/40 strict**, 40/40 separate feasibility-aware,
  0 observed constraint violations, 3.85 mean tool calls, 522.0 ms mean,
  $0 model cost in local mode. Full per-intent results in EVAL_RESULTS.json.
  Five expected outcomes are impossible with the supplied catalogue; data is
  not modified or invented to make the score appear perfect.
- Real Chromium visual/mobile rendering remains unverified in this build
  environment (browser executable is absent). Live Gemini inference and actual
  private Codespaces preview must be verified in the user's session.

## Backend reliability upgrade (0.6.0)

Latest verified local results: **89/89 Python unit/integration tests passed**.
The 40 official intents were exercised through real HTTP and the official MCP
SDK; strict success **35/40 (87.5%)**, separate feasibility-aware result
**40/40**, **0 observed constraint violations**, 3.85 mean calls, 527.1 ms mean
latency and $0 model cost. The five strict failures (5, 15, 20, 29, 34) have
zero exact matches in the requested city according to an independent scan.
No changes were made to the supplied records or expected outcomes. These results
are not a claim of universal correctness or live Gemini performance.

Run `python -m scripts.certify` from the project directory. It uses an isolated
temporary SQLite database, local loopback-only server, model disabled, and no
real credentials or orders. The runner checks unit/integration tests, all
official cases with checkout, actual-HTTP DOM contract if Node is available,
and persistence after restart. Optional `--browser` requires a preinstalled
Playwright/Chromium environment. It installs nothing. It prints the strict and
supplementary metrics separately and fails on unexpected evaluation violations.
The DOM contract smoke is not a visual browser test.

For an explicitly opted-in **one-request live provider diagnostic**, start the
existing application with your authorized provider credentials and run
`python -m scripts.certify --live` in another terminal. It uses a fresh test
profile, performs a real model-assisted MCP preview, checks all constraints and
absence of orders, clears the test cart and revokes its token. The synthetic
account remains in the DB. This may consume provider quota; no key is printed,
stored or requested by the diagnostic. A local fallback cannot pass this test.

Request-level restrictions persist in SQLite and are checked transactionally
for every cart increase/replacement, preview, checkout and group import,
regardless of caller. Reductions/removals remain available, even when new
restrictions invalidate an existing cart. Cart version checks prevent stale
edits after profile/reset/external cart changes. Chat consent is bound to the
presented session; context changes invalidate old previews. Logout revokes the
bearer token at the server, not just in browser storage. The parser understands
the tested natural allergy declarations, strictest stated budget/ETA, specific
cart removal, explicit delivery-city mismatch and invalid quantities; it is
still bounded, not a guarantee about every phrase or language. All food
allergen claims rely on dataset labels; cross-contact cannot be verified.
Simulated ordering only. Public HTTPS deployment, production persistence/load,
real browser layout and live provider verification remain separate checks.

## Whole-basket marketplace (0.7.0)

Genie now supports explicit combinations such as “Order 2 dosas and 1 idli
under ₹1000, no peanuts” (up to six distinct recognized dish lines). It searches
real MCP catalogue results, reserves enough budget for the cheapest eligible
remaining components, selects high-rated candidates within that budget, rechecks
their menus, and submits one transactional `add_to_cart(items=[...])` operation.
The original single-dish tool arguments remain supported. If any component is
unavailable, invalid, or violates a constraint, the transaction adds nothing.
The full basket is shown before explicit approval. Alternative/unclear requests
clarify; this bounded recognizer does not claim support for arbitrary dish names.
“Show me dosa under ₹300” returns selectable results without adding food. The
option button explicitly adds the chosen dish ID via authenticated MCP.

Regression suite: 96 tests, including all-or-nothing batch rollback, stale
versions, budget/allergen checks, two-item natural checkout and read-only search.
The official local benchmark remains 35/40 strict, 40/40 separately
feasibility-aware, zero observed constraints violated, 3.85 average calls,
564.0 ms average local latency and $0 local model cost. See EVAL_RESULTS.json.
Browser DOM-contract and real MCP/SSE simulation smoke are distinct from actual
browser layout or live Gemini verification. The official simulator is not a
real delivery or payment integration.

## Live-provider interpretation correction (0.7.1)
The live user-session diagnostic reached Gemini successfully but received a
refusal instead of the eligible spicy vegetarian preview. The original
diagnostic did not record the rejection reason, so the specific model output
was not established. The model reconciliation layer now normalizes allergen
aliases (even if returned in the unverified list), removes unsupported
model-generated restrictions with no evidence in the request, preserves actual
unknown exclusions, distinguishes broad food preferences from literal dish
queries, and uses the exact explicitly stated budget/ETA/quantity/spice values.
It preserves backend profile, stored constraints, and checkout checks.
Unresolved allergy language is still handled conservatively. The model is
asked to emit only specified fields and canonical allergy labels.

The live diagnostic now reports its sanitized decision, effective constraints
and completed MCP tools, without printing provider credentials or raw provider
responses. Run it against a restarted private server with the authorized
provider configured. 102 local automated tests passed; simulated contradictory
model responses were tested through actual MCP. This is not a substitute for
the user's live Gemini retry. No real order is placed by the diagnostic.
Local official benchmark rerun: 35/40 strict, 40/40 supplementary
feasibility-aware, zero observed violations, 3.85 mean calls, 560.2 ms mean
latency, $0 local model cost. Actual live Gemini retry remains pending.

### 0.8.0 — Contextual concierge

Genie now sends the configured LLM a bounded, structured snapshot of the
authenticated cart, current meal constraints, minimal dietary profile, and
numbered options in the current session. The model proposes typed intent;
the transaction orchestrator still decides whether each operation is allowed.
The catalogue supplies actual dish names rather than a fixed demo list.

- Ask for options, compare named dishes, or inspect price, spice, ratings and
  listed allergens without adding anything. A numbered option can be chosen
  in chat or through its card. Option references expire after ten minutes and
  are bound to the authenticated session and cart version; the selected menu
  is re-read before changing the cart.
- Rank eligible catalogue candidates by price or ETA before truncating results.
  Ask for a cheaper or faster replacement without silently changing the
  existing budget or allergy constraints. If none fits, leave the cart intact.
- The live composer provides contextual controls rather than fixed sample carts.
  A read-only answer reports catalogue facts; missing nutrition or ingredient
  details are identified as unavailable. Illustrative photos do not certify
  restaurant dishes, ingredients or allergy cross-contact.
- Actual placing/cancelling remains a separate explicit-consent operation.
  No invented restaurant reviews, nutrition, real payment or dispatch.

Run `python -m scripts.certify` for isolated regression tests. With a privately
running configured provider on port 8000, run
`python -m scripts.certify --live-conversation` to exercise three actual model
requests: comparison, contextual selection, and a factual cart follow-up.
The diagnostic uses a separate temporary test user, does not place an order,
does not print credentials, and may consume provider quota. The previous
0.7.1 live single-prompt retry was reported successful by the operator; new
0.8.0 provider and real-browser verification remain distinct from local
automated tests. AI interpretation is not unrestricted general intelligence;
ambiguous or unsupported requests can still require clarification.
 
Regression results for 0.8.0: **107 automated tests passed**; 35/40 strict
official outcomes, 40/40 separately reported feasibility-aware, zero
observed constraint violations, average 3.85 tool calls, 533.7 ms mean local
latency, zero provider cost in local mode. HTTP/MCP DOM contract passed
(including interactive option selection); rendered browser test skipped.

#### 0.8.1 — Grounded reference correction

An operator's live 0.8.0 provider run successfully compared two real catalogue
items and selected Idli Sambar for ₹272 (estimated 47 min). Its factual
follow-up incorrectly referred to the expired option list. This release
separates explicit numbered recommendations, ordinal cart item references,
and ordinary questions about the currently selected food. Only the current
request can establish an ordinal reference. The model receives persistent
meal constraints without transient previous-action or option-number fields.
Cart facts are read from authenticated MCP, and asking about them cannot
place an order or refresh an expired option. The existing consent flow is
unchanged: review again before checkout after a non-confirmation turn.
Regression tests deliberately simulate a model emitting the stale number.
Rerun the existing `python -m scripts.certify --live-conversation` with the
restarted configured provider to verify the fix against the real model.

0.8.1 regression: 110 automated tests passed; 35/40 strict official outcomes,
40/40 supplementary feasibility-aware, zero observed constraint violations,
3.85 average calls, 599.7 ms mean local latency. The 0.8.1 provider retry
has not yet been run against the actual configured model.
