# CMS-05C — targeted cleanup and correctness

Baseline: 6531514. No new modules, dependencies, schema or API endpoints.

- Count Unicode code points for browser model text limits to match Python/Pydantic rather than UTF-16 code units. Existing HTML maxlength attributes remain conservative browser input limits; this change primarily prevents valid backend records from being rejected during hydration.
- Reuse the published-project lookup and filtered project list. Avoid repeated full-list scans for lead status totals and project names using one status-count pass and one project-ID map.
- A successful single lead update changes its own controls and the summary, rather than rebuilding every lead editor. Other unsaved notes and status selections survive that update.
- Route rendering distinguishes an actual hash navigation from a state refresh. Avoid resetting consultation selection and scrolling after a data save; the initial bootstrap no longer configures the enquiry twice.
- Preserve explicit mode isolation, storage keys, data contracts, security guards, publication logic and existing reset semantics.

Verification: ten isolated helper assertions executed during patch generation and five static wiring checks. Two new Node test groups authored against repository models; committed suite not executed here. Browser behavior (including focus, navigation and multiple lead editors) still needs runtime checks. No measured performance benchmark, no complete frontend/backend validation parity claim.
