# Genie Apex — validation and performance

This upgrade is based on the installed Multilingual release. It preserves the
same official catalogue, database, profile, authentication, MCP tool contract,
three workspaces, and simulated order confirmation system.

## What changed

* An India-first satellite map with coordinate-derived pins, no continuous
  rotating-globe GPU render loop. It reuses NASA Black Marble imagery (8192×4096
  global source); the India crop is not native 16K imagery. The six city photos
  remain illustrative 1672×941 assets. No fabricated satellite detail, real
  storefront photos or external navigation data.
* Exact catalogue lookups and fixed numbered selection use the deterministic
  authenticated MCP path without unnecessary LLM inference. Free-form
  interpretation and translation retain the connected model. The fast path is
  anchored and deliberately excludes complex constraints. A natural request
  to see or explore dishes is read-only rather than an accidental cart change.
* Progress SSE events identify genuine processing phases separately from tool
  traces, with transport heartbeats during long replies. Draft typing remains
  available. Complete returned cart snapshots avoid a redundant read; errors
  and responses without a cart still synchronize with the API.
* Hidden marketplace rendering is deferred until its workspace is opened.
  The decision lens compares genuine eligible results by price, delivery and
  rating without mutating the cart. Spoken English result summaries are shorter.
  Actual native microphone and playback capabilities remain browser dependent.

## Reproducible certification

```bash
python -m scripts.stress_genie
python -m scripts.stress_mcp_conversations
python -m scripts.certify
node scripts/genie_voice_smoke.js
node web/assets/orbit/tests/logic.test.cjs
node web/assets/orbit/tests/bridge.test.cjs
python web/assets/orbit/tests/validate_assets.py
```

Local deterministic stress matrix: 25,361 distinct cases; zero failures:
24,000 dish/profile safety and ETA cases, 384 complete search-oracle cases,
672 adversarial structured intent reconciliations, 24 invalid quantities,
46 fast lookup cases, 230 complex requests excluded from fast routing,
5 ambiguous confirmations. No LLM calls: these are not 25,361 live model
conversations.

Independent local server: 24 multi-turn journeys (144 turns) across the six
cities and four dietary profiles. Zero provider calls or orders placed; exact
candidate coverage, selection, budget rejection, consent revocation and
per-user isolation verified in the isolated service.

Regression certification: 123 unit, REST, concurrency, group and real MCP
integration tests passed. Official outcome: 35/40 strict (87.5%), 0 constraint
violations. Separate feasibility-aware measure: 40/40; five cases have no
exact catalogue match (5, 15, 20, 29, 34). Unchanged official score.
The local run averaged 3.92 tools and 650.1 ms per official intent; no provider
cost. These are host-specific local-mode measurements, not live LLM latency.

The DOM harness exercises actual HTTP/MCP, including the decision lens, profile
handoff, 3 workspaces, 25-item restaurant menus, an authenticated shared cart,
and simulated confirmation. Browser speech event and voice selection tests
use mocks, not a live microphone. The optional real Chromium test could not
launch in the build environment (the Chromium executable was absent). Visual
and audio verification on the actual user's browser is still required. The
provider was not called by this upgrade's local validation. Before submission,
re-run the live conversation and language scripts against the running service
with the existing model configured.

Remaining launch work: independent external MCP client verification, final
deployment and security review, stable storage (production database), live
browser/mobile performance, and confirmed live model behavior. Catalogue
allergen labels are not complete recipes or guarantees against cross-contact.
