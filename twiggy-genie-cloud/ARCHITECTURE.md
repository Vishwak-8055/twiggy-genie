# Architecture · verified foundation

## Boundaries
```mermaid
flowchart TD
  External[External MCP client] --> MCP[Official FastMCP Streamable HTTP]
  REST[REST clients] --> API[FastAPI]
  MCP --> Auth[Per-user bearer token verification]
  API --> Auth
  Auth --> Commerce[Single authoritative commerce service]
  Commerce --> Catalog[Validated read-only catalog]
  Commerce --> DB[(Transactional SQLite)]
  Genie[Genie intent parser + human confirmation gate] --> MCP
```
The HTTP and MCP interfaces share one commerce implementation. No AI can directly write the database or bypass the commerce service. No raw restaurant description is returned to tool consumers.

## Data model
Users contain normalized profile JSON and a monotonically increasing cart version. Sessions store hashes of securely generated opaque token values and expiry. Cart items link user and stable dataset dish ID. Confirmation records contain token hash, owner, cart version, hash of the canonical cart/profile snapshot, expiry, readiness and consumption state. Orders retain immutable cart snapshots, owner, simulated address, creation timestamp and cancellation state. SQLite foreign keys, bound query parameters and transaction scopes prevent accidental cross-user joins and SQL injection.

## Confirmation invariants
1. Never place an empty, over-budget or unsafe cart.
2. Never place without a live, owner-bound, unused confirmation for the exact current snapshot.
3. Cart writes advance the version; profile updates clear prior cart and advance version.
4. Each preview invalidates earlier previews.
5. A high-value preview is not order-ready until a second explicit review call references its first live ID.
6. Transactionally consume confirmation, persist order, clear cart and increment version. Concurrent placement produces at most one order.
7. Human consent is a separate agent/client responsibility. A token is not proof of a human click. Genie implements an exact reply-based consent transition and does not give the model autonomous placement authority. The upcoming UI should use the same explicit confirmation semantics.

## Policies
- Diet is a restriction, not a suggestion; Jain requires veg and jain_friendly, eggetarian permits egg or veg. Nonveg does not restrict dish category.
- Allergen matching uses normalized dataset categories and an extra conservative egg-class rule. No medical guarantee of absence of cross-contact.
- Default budget is a hard server-side ceiling until the authenticated user explicitly changes it. Total is the exact sum of integer INR item prices; dataset provides no fees, taxes or payment integration.
- City and open flags are fixed dataset facts; current restaurant opening hours follow the dataset `is_open` flag, not a live clock.
- ETA is approximate straight-line Haversine travel at 25 km/h plus preparation. Combined cart ETA is max item ETA; parallel preparation/delivery is assumed. Both choices will be revisited if the grading contract clarifies routing or single-restaurant carts.
- Order status is derived deterministically from wall-clock time (15 seconds per simulated stage); no real payments, merchants, or delivery service.
- Original prompt-injected restaurant descriptions are preserved as source data and omitted in outputs.

## Threats and controls
| Threat | Current control |
|---|---|
| Cross-user cart/order/confirmation | Authenticated user ownership in every query |
| Prompt injection from catalog | Data projection excludes description, strict schema validates the rest |
| Budget/diet/allergen/closed restaurant | Domain checks at mutation, preview and placement |
| Confirmation replay/race | Opaque hashed token, transactional state, version and snapshot checks |
| SQL injection | Parameterized SQL |
| Stolen password DB | Salted scrypt |
| Stolen bearer DB | Hashed random tokens and expiry |
| DNS rebinding | Official SDK transport host/origin validation |
| Brute force, public abuse, service DoS | Production edge-rate limits and operational hardening still pending |
| Remote tool calling consent | Client obligation; upcoming Genie explicit human-confirmation gate |

## Verification & remaining limitations
The local official SDK client test exercises the actual HTTP protocol, all eight schemas and a checkout. The test suite uses isolated temporary databases, a fake clock for deterministic expiry/lifecycle testing and a real loopback MCP server. No real external model, production network, OAuth discovery flow, load benchmark, or public deployment has yet been verified. No formal security certification is claimed. A single SQLite process is intentionally lightweight for the MVP; public deployment needs persistent disk, backup and concurrency/load review. API request-level constraints stricter than profile defaults (including one-turn budget/ETA/allergen preferences) will be persisted separately in the Genie agent session and validated before selecting dishes.


## Stage 2 agent boundary
A bounded local parser or optional model function call returns only an intent schema. The orchestrator, not the model, selects from actual eligible MCP results (including a second menu read), validates request and profile constraints, and performs cart operations. The per-request aggregate budget can be passed to the atomic cart write. Preview tokens remain in process-local per-user state and are not exposed to the model or trace. A non-confirmation turn clears the pending approval; explicit approval is checked against the saved version and server-side single-use confirmation. The real MCP server remains the authority. SSE sends sanitized tool-completion events and final result. The LLM provider has not been live-tested; no provider cost or accuracy claim is made. Conversation state is not yet durable across process restart or workers. The parser is intentionally bounded and cannot claim comprehensive natural language or multilingual support. The current local eval reports 35/40 successes and five unavailable catalog outcomes.


## Stage 3
Preference memory is opt-in by default (off until enabling). `memory_settings` stores owner, enabled flag and history cutoff; favorite scores are derived on demand only from owned non-cancelled orders after the cutoff. Only currently profile-eligible dishes appear in the memory view. Updates to profile clear persisted intent constraints. `genie_context` stores structured request constraints, not raw chat or any preview token. User-owned latest order history supports tracking after restart. A user's cancellation approval is distinct from checkout approval and expires in five minutes. The optional cart `guard` narrows profile rules transactionally: request allergens, diet, ETA and spice. SSE tracking checks order ownership before opening and session authentication on subsequent ticks; status events are based on deterministic simulated lifecycle. The app still needs a single worker for in-memory pending approvals/locks, UI integration, public HTTPS deployment and edge rate limits. Local Hinglish vocabulary supports tested phrases only. External provider live testing, voice and group ordering remain unverified/unimplemented.

## Stage 4 client integration
Same-origin HTML/CSS/JS, real REST/SSE and MCP. Checkout controls request explicit approval transition. Bearer token is session-scoped in sessionStorage, no provider keys in frontend. Dataset and user text inserted as DOM text nodes. Optional browser speech requires consent and editable transcript. Browser visual/runtime verification not achieved because Chromium binary is missing. Independent feasibility metric audits exact catalog absence and safe refusal, preserving original expected-outcome score.


## Stage 5: group ordering and deployment
Group invites are hashed, expiring capabilities that authorize authenticated same-city users to join. Group membership is owner-scoped, group cart rows are contributor-scoped, no user profile contents are exposed. All participant dietary restrictions and budgets are enforced before import, and host checkout remains bound to current group dietary constraints. Import into an empty owner cart is one transaction and closes the group; normal checkout confirmation remains mandatory. Clearing cart or checkout removes group binding. API-level group behavior and adversarial cases were tested. CSP/security headers and process-local abuse control are implemented; edge protection still required. Container launcher has explicit public HTTPS base configuration, local internal MCP URL, non-root Docker configuration; image build/remote hosting not verified.

## Stage 6 visual decision layer
The presentation layer listens to cart and order events from the existing authenticated client. The table contains the exact cart item IDs, quantities and names; the dish passport reads only the structured cart item and the budget meter uses the returned total and profile budget. It does not authorize actions or claim ingredient/cross-contact guarantees. Order scene positions are illustrative and driven only by simulator statuses. A separate read-only-to-backend sandbox is explicitly marked, has no bearer token and never calls the commerce API; local sample adjustments are in-memory and non-persistent. The visual layer does not change the eight MCP tools, confirmation logic, diet or allergen validation.

## Stage 7 presentation architecture
The cinematic shell coordinates three visual modes. The canvas city uses local x/z/y geometry, projection, depth-sorted extruded building faces and a schematic status-driven route. The renderer redraws on active scene/size/status/camera changes, limits pixel ratio to 1.6 and pauses when hidden; prefers-reduced-motion is respected. The visible marker indicates discrete simulation status, not tracked GPS. Three offline fixtures are generated by the existing Commerce service and RequestGuard; the export embeds local image assets and browser code with no connect-src or form action permissions. The preview is isolated from storage/accounts and does not exercise real MCP or LLM paths. The authenticated client and all backend APIs remain unchanged.

## Stage 8: Nova live/standalone boundary
The live UI uses a single fresh CSS file. A new authenticated /api/genie/cart endpoint accepts an existing dish ID and desired quantity, reuses the per-user agent lock and saved Intent, clears pending consent, calls view_cart and add_to_cart through official MCP, and validates the resulting cart with its original request guard/budget. The standalone is an explicitly separate local demo, sharing the UI but embedding its own bounded syntactic parser, public dataset fields, in-memory cart and simulator; it cannot contact real MCP, authenticate, or place real orders. The 3,000-dish fixture excludes descriptions and is outside the web root. The offline engine does not replace the official server or evaluation results.
