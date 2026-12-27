# Twiggy Genie — Release candidate verification

## Scope
Commerce API, authenticated Streamable HTTP MCP, and streaming web agent on the unchanged official catalogue. All purchases, payments, order lifecycles and ETAs are simulations or estimates; no real food delivery or merchant integration. No fabricated customer feedback or restaurant photographs. Food images are illustrative.

### Current validation (local isolated processes, no model keys)
- 135 unit/integration tests passed together, including the connection-pool lifecycle test.
- 25,361 deterministic safety/ETA/search/parser cases, zero failures; 2,000 compound option checks, zero failures. These are not 27,361 live-model conversations.
- 24 multi-turn HTTP/MCP journeys (144 chat turns) across six cities and four diets. Seven additional multi-option journeys.
- Official MCP Python SDK independently connected to /mcp, listed all eight typed tools, exercised search/menu/cart/preview/place/track/cancel, forged token, cross-user refusal, high-value two-stage approval and replay rejection. One simulated order.
- Account/payment integration, five simulated methods, logout/login, durable SQLite across local restart, actual SSE tracking, group invites, all 58 locally served illustrations and 3,000 dish image associations, DOM event tests, multilingual voice state-machine tests passed.
- Real browser pixel/layout, physical microphone/speaker, fresh live LLM and public HTTPS deployment have not been certified here. The installed Chromium wrapper points to a missing binary. No public repository or hosting changes were made.

## Rubric traceability
| Area (points) | Evidence | Remaining |
| --- | --- | --- |
| Auth/data (10) | signup/login/logout, auth expiry, user-scoped SQLite, profiles, address book, isolated account/order tests | durable hosted volume needed |
| Commerce (15) | 120 restaurants, 3,000 dishes; diet/allergen/price/rating/city/ETA/open filters; cart operations; time-based order lifecycle | dataset limitations; no real logistics |
| MCP (20) | eight required typed tools, bearer auth, official SDK remote-capable HTTP, confirmation expiry/snapshot/single-use | public HTTPS external client retest |
| Agent (20) | local+optional LLM interpreter, genuine tool execution, numbered lists, batch edits, clarification, compare, swap, preview, explicit consent | arbitrary live-language requests not exhaustively verified |
| Guardrails (15) | enforced server-side, stored request exclusions, injected descriptions omitted, high-value double review, same-user transactions | hidden evaluator not accessible; allergy labels do not establish cross-contact safety |
| Evals (10) | all 40 official intents, reproducible local result and supplementary feasibility audit | strict 35/40, not 40/40 |
| Engineering (10) | reproducible tests, Docker/Render configuration, architecture and README, rollback installer | deploy, public repo review, real browser and live model checks |
| Bonus | group order, voice state machine, Hindi/Telugu/Hinglish, opt-in memory, live SSE | installed voices/browser permission/device tests need target browser |

## Latest official evaluation
35/40 strict (87.5%), 0 observed constraint violations, 3.92 average tool calls, 711.7 ms mean end-to-end latency, $0 local model cost. Independent feasibility-aware handling 40/40, a supplementary metric, not the official result. Results in RELEASE_EVAL_RESULTS.json. Case 5: paneer biryani in Pune absent and saved ₹400 budget conflicts with high-value expected outcome. Cases 15/29: chicken biryani absent in Delhi/Pune. Cases 20/34: dessert cuisine and dessert dishes absent in Mumbai/Hyderabad. No catalogue changes or special-cased customer responses. Run scripts.official_feasibility to reproduce exact data counts.

## Reproduce
```bash
python -m scripts.release_gate
```
For actual Chromium layout/interaction coverage at desktop, tablet, and phone sizes, install Playwright and its Chromium browser through an authorized setup and run `python -m scripts.release_gate --browser`. Set CHROMIUM_PATH to an actual compatible executable if necessary. No install is performed by the upgrade. Optional live model checks (against an already running private localhost:8000 server): `python -m scripts.certify --live`, `python -m scripts.certify --live-conversation`, `python -m scripts.live_languages`. These consume provider quota. Test actual voice using browser microphone permissions and installed English/Hindi/Telugu voices; transcript is reviewed before sending. No automatic voice checkout.

## Deployment and submission
1. Keep Codespace port private until code review. Use `git status --short` and `git diff --stat` to inspect source changes. Never stage .env, tokens, SQLite databases, user data, upgrade installers, or private personal files. Review each staged path and secret scan before making the repo public. The contract requires a public repository created after unlock.
2. Existing render.yaml specifies a temporary free service; its /tmp DB is **ephemeral**. A production deployment must mount durable writable storage and set TWIGGY_DB to a path on it (e.g. /data/twiggy.sqlite3); persistence after a real deployment restart must be measured. Do not purchase storage without consent. If repo is nested, configure service root twiggy-genie-cloud; build using requirements.txt and scripts.fetch_dataset, start scripts.deploy. Set optional provider key through host secret settings, never git or chat. 
3. Use the public HTTPS origin; /health should report 120/3000 and simulated_orders:true. Enable TWIGGY_EVAL_ENABLED=1 for contest evaluation. Disable evaluator issuance outside the contest with explicit access plan; guest onboarding currently relies on that route. Monitor abuse and provider cost where enabled.
4. Run `python -m scripts.release_acceptance --base https://YOUR-HOST` locally with the authorized contest service. This creates two fresh evaluator users and one simulated order, checks all eight tool schemas and transaction safety. Keep the returned session tokens private. This is a separate actual SDK client, not a mock. Also attach MCP Inspector or compatible contest client to the public endpoint with the bearer token obtained via POST /api/eval/token.
5. Update the current README with the latest official results and link RELEASE.md and RELEASE_EVAL_RESULTS.json. This upgrade intentionally does not overwrite customized README/ARCHITECTURE.md.
6. Walkthrough: demonstrate location/profile → fast catalogue search → numbered selection and cart edit → guardrail refusal → simulated payment choice → preview and explicit yes → live status and history. Then show external MCP client and the five strict eval mismatches. Explain that confirmation tokens bind the server-side snapshot, not the model's assertion. Demonstrate unavailable exact choices are not fabricated.

## New release improvements
General Hinglish post-position allergy exclusion parsing (e.g. moongphali bilkul nahi), unknown exclusion handling, read-only "dikhao" discovery, explicit removal phrasing, native translation exclusion-direction checking, reused provider TLS connections with closed lifecycle. Provider HTTP does not inherit ambient proxy settings. No changed dataset, payment behavior, or account data. Actual latency improvement requires measurement with configured provider.
