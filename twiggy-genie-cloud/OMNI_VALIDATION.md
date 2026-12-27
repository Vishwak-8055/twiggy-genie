# OMNI — first implementation checkpoint
This is an additive, source-hash-guarded update to the Apex installation. The official dataset, backend database, account tokens, photos, dependencies and existing Git history are not replaced.

## Reported defects corrected
- A bare dish name with a conversational prefix (now, and now, also, instead show me) remains discovery rather than cart mutation, including vegetarian aliases. A fresh explicitly requested temporary diet is permitted only for a compatible saved profile and an empty cart; persistent dietary and allergy rules remain mandatory. Earlier exclusions remain in force.
- "Show me cheaper" retains the previous dish/cuisine/restaurant constraints, ranks matching results by price, and does not add items.
- "Add the second", "what is my total", "proceed to checkout", and exact affirmative placement phrases operate on the current state. An edit following a pending preview invalidates it; a remaining eligible cart receives a fresh preview. An intervening read also revokes consent. Placement-specific phrases cannot confirm cancellation.
- Standalone explicit profile edit requests open the existing authenticated review UI rather than adding an unrelated meal. Saved profile changes remain deliberate.
- Returning to the map shows prefilled editable preferences with a new allergen-label acknowledgement. Identical settings avoid a profile write and preserve the cart. Changed settings require explicit approval where a diet/allergy exclusion changes or the existing cart would be cleared.
- Mic is adjacent to Send (keyboard/dictation fallback retained); existing recognition and language support retained. Similar dish variants continue to share the same illustrative image. Match cards expose actual diet label, listed allergens, price and estimated ETA, not verified ingredient or safety guarantees.
- India opening improves satellite raster contrast, high-DPI canvas sampling and pin legibility. Source imagery remains the existing global 8192×4096 NASA image; cropping/upscaling cannot create real India-specific 8K detail.

## Reproducible tests
Run from the existing project venv:
```sh
python -m scripts.omni_regression
python -m scripts.stress_genie
python -m scripts.certify
```
Regression uses an isolated temporary SQLite database and actual HTTP/MCP tools; no provider credentials, external orders, or paid model requests. The new 13-turn journey covers full chicken/veg result sets, changing directions both ways, ranked refinement, selection, quantity, conditional edit, cart inspection, stale and repeated approval, and simulated placement exactly once. The 32 parser cases challenge read-only fast routing. The stress matrix contains 25,361 deterministic cases, not 25,361 live LLM conversations. Existing unit/integration, visual DOM and official-intent checks are not a substitute for microphone/browser and remote production testing. The independent official score remains 35/40, zero constraint violations; five infeasible cases (5, 15, 20, 29, 34) are disclosed.

## Audit and remaining work by rubric
| Area | Existing implementation observed in source | Not yet certified or complete |
|---|---|---|
| Auth | scrypt hashes, hashed expiring bearer tokens, per-user isolation, logout revocation, profile persisted in SQLite | Named user account, multi-address book, consent-based precise location, public hosting review |
| Commerce | official catalogue; conjunctive filtering; distance-based ETA; cart versions; atomic add/set/swap/batch; confirmations; order status simulation and persistence | Request idempotency key for external clients without expected version; new address workflow preserving a safe cart; comprehensive browse ratings/restaurant data review |
| MCP | Streamable HTTP, 8 typed tools, bearer verifier, real local SDK client and HTTP integration | Judge-accessible HTTPS endpoint and a separate real external MCP client walkthrough |
| Agent | real optional LLM, deterministic execution, persistent request constraints, numbered options; clarification, cart editing, review, tracking | Live LLM regression on user's current provider; broader natural-language and multilingual challenge corpus; actual mic/TTS validation |
| Guardrails | server-side profile and request constraints, fail-closed unknown exclusions, prompt-injection description omission, high-value extra review, single-use expiry | Further red-team checks, network/production load/security verification, real ingredient validation unavailable |
| Innovations | atomic multi-dish bundle, opt-in order-based memory, diagnostics/alternatives, menu workspace, group order membership/invite expiry, status tracking, reason cards | richer meal optimization, explicit taste feedback, group names/revocation/subtotals/live push, weather source, complete delivery visual journey, authentic higher-resolution India imagery |
| Engineering | Docker/Render instructions, documented tests, simulator not real payments | pixel-level browser certification, deploy, public repo after approval, final external tests |
 
Do not claim a 100% official pass or competition rank, verified real restaurant photos, genuine 8K India imagery, real payments/delivery or verified microphone performance. The brief explicitly calls for simulated commerce.
