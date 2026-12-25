# Walkthrough preparation — explain with genuine evidence

## 5–7 minute live demo
1. Open the actual deployed application. Explain catalog dimensions, simulation disclaimer and real Streamable HTTP MCP.
2. Create a profile: veg + peanut allergy + Bengaluru + ₹500. Ask for a spicy meal under ₹300 in 30 min. Show real tool calls, cart entries, ETA and budget.
3. Try "make it two", "swap for something less spicy". Show constraint-aware edit or refusal; no silent budget increase.
4. Request preview, demonstrate no order exists before consent. Confirm once; show ordering status transition. Demonstrate tracking and cancellation consent.
5. Try allergen and diet traps, altered/stale confirmation, injected restaurant description. Show the test cases, not a fabricated demo.
6. Enable opt-in memory and repeat a previous eligible meal. For Together, create a group, share a link with a second authenticated profile in same city, each adds an eligible dish, host imports and reviews. Only host can place after explicit confirmation.
7. Show real evaluation artifact and separate strict vs feasibility-aware scores. Explain five catalog gaps with IDs and zero matches, plus why refusal is correct.
8. If live LLM/voice and public remote MCP have been verified, demonstrate them. Otherwise state limitations; do not present local parser performance as LLM accuracy.

## Likely questions
**Why is confirmation ID implemented in code?** It is random, hashed, per-user, expiring (five minutes), single-use, tied to current cart version and canonical profile/cart hash, with transactionally enforced consumption and placement. The model is unable to create a placement action in Genie. High totals require two distinct review transitions. Remote MCP clients must obtain human approval; server verifies preview permission, not the human's internal intent.

**How does Genie decide to ask vs act?** Model adapter extracts a bounded intent; fallback parser handles supported requests. Commerce filters are deterministic. Missing specifics, empty/ambiguous edits, impossible requests, and unsafe items require clarification or refusal. Cart mutations validate profile and request-level constraints inside a transaction. Placement only accepts exact explicit confirmation input tied to the most recent pending preview.

**One eval failure and what changed?** The requested paneer biryani in Pune does not exist. Instead of fabricating a menu, the agent offers alternative eligible dishes if found and explains no exact match. The independent catalog audit documents zero requested matches; results still show the strict expected-outcome failure and a separate feasibility-aware correct-handling result.

**Why SQLite?** Lightweight single-process MVP with transactions, reproducible local runs and no subscription. A horizontally scaled production service would need persistent Postgres or equivalent, distributed locking, durable consent state and secure deployment infrastructure.

**How is group ordering safe?** Invite codes are opaque and hashed with expiration. Membership required for reads/edits; group cart validates all current participants. Host-only import atomically copies to a separate empty cart, binds group restrictions and never places. Host still completes normal preview/consent. Current group participant restrictions are checked again at checkout.

**What is not real?** Restaurant stock/open flags, ETA travel assumption, delivery and payment are simulated. Actual cross-contact is not guaranteed. Voice recognition depends on browser; provider and remote deployment must be live-tested before claims. Discuss the browser environment limitation honestly.
