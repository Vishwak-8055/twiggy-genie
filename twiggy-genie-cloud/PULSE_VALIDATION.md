# PULSE — control placement, addresses, shared ordering

This installer requires the verified OMNI source baseline. It only replaces the exact listed source files and creates automatic backups. It does not alter Git, credentials, dependencies, catalogue data or the database at installation. The existing application creates two new empty tables on startup if needed (saved_addresses, group_details), preserving all existing rows and orders. Rolling back the source does not remove those tables or their saved records.

## Improvements
- Consistent custom control icons, visible labels, high-contrast primary/secondary actions, keyboard focus, responsive nav and clear mic/send placement. The mic retains its existing browser speech recognition flow and does not send or confirm an order automatically. "Mic" becomes "Stop" during recording.
- Profile settings now include a private saved address book; the current location button opens it. Save Home/Work or custom labels, select existing delivery addresses, or remove only the saved entry. Optional manual coordinates are supported; no actual geocoding or newly requested location permission. Missing coordinates use the city centre. Same address causes no cart-version churn; a changed address atomically validates the current cart against stored profile, group and request limits, preserves valid items, and invalidates previous confirmations. Conflicts reject the entire change without silently clearing items or safety rules.
- Genie Together has group names, anonymous participant tiles and contribution totals, personal quantities, combined total, invitation revoke/reissue (host only, existing participants remain), pasteable full links and automatic view refresh every 5 seconds while the group tab is visible. No group member diet, allergy, address, account IDs or bearer token are returned in the participant summary. The invitation secret is only received on creation or reissue. Existing groups keep their data and default to "Shared table."
- Actual stored order snapshot displayed as a receipt with order ID, delivery address, items and total. The simulation does not collect payments.
- Time-aware optional food prompts use Asia/Kolkata local clock and catalogue queries for the meal period, with normal guardrails. They are suggestions, not automatic orders or guaranteed restaurant availability.
- Existing eight typed MCP tools, photos, restaurant menus, subgroup safety, language support, rate limits and checkout flow remain intact.

## Tests
- 131 unit/integration tests passed, including 8 new address/group/REST cases. The final focused rerun also passed.
- 25,361 deterministic stress cases passed (no actual model requests).
- 13 OMNI HTTP/MCP regression turns passed.
- Actual API + DOM stub interaction: authenticated catalogue, 3 workspaces, 3,000 mapped image records, order review and placement, receipt, named group, invite reissue/revocation, address save and activation, labeled mic/send; guest and synthetic voice state-machine checks passed.
- Official sample evaluation rerun: 35/40, zero constraint violations, 40/40 separate feasibility-aware metric, mean 3.92 tool calls. Five missing exact dataset matches (5,15,20,29,34) are unchanged. Local model cost $0; production costs and latency not certified. Timing on the test host was 253.8 ms average, not a live-provider benchmark.
- Browser pixel/layout and physical microphone checks remain unverified: no working Chromium executable in this testing workspace. No claim that visuals are 8K or real restaurant/food photographs.
- Still to complete: external judge-connected remote MCP, deployed HTTPS and production persistence/security, live multilingual model/physical microphone verification, authentic high-detail India source, additional innovations (advanced meal optimization, consent-based explicit taste feedback, weather source, delivery visual refinement) and final submission. Do not claim 100% official score or guaranteed rank.

Run:
```sh
python -m unittest discover -s tests -p test_pulse.py -q
python -m scripts.omni_regression
python -m scripts.certify
```
