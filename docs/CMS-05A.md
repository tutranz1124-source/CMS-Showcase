# CMS-05A — correctness stabilization

Scope: feature freeze. Reviewed the project editor, enquiry context, local API mutation handling and session transitions at ed0ba1a.

- Static demo: clearing an existing slug previously regenerated it from the title. Preserve the previous slug unless an explicit replacement is entered.
- Enquiry: a missing or draft project deep link previously silently became a general enquiry. Require deliberate selection; reject submission while the context is unavailable. If a selection disappears during a refresh, retain an unavailable placeholder.
- Local project writes: merging a returned record into stale cached projects could cause duplicate-slug validation after a successful database write. Refresh the authoritative admin project list after a confirmed create/update/delete; distinguish a committed mutation from a failed refresh.
- Requests: prevent conflicting local UI operations while a request is in flight using inert regions and a shared pending gate. A network error, server error, or protected mutation returning 403 requires reload before another write; no automatic mutation retries. Logout remains available.
- Lead intake: the local backend enforces its own 500-record limit; do not block it using stale frontend counts. If an accepted lead cannot be refreshed, explicitly report that it was saved and require reload.

Verification: 10 isolated model assertions executed during patch generation, plus 5 static wiring checks. Added three Node regression test groups against repository model sources, not executed here. Full browser and API tests remain pending. No production data was touched. Multi-tab edits are still last-write-wins; optimistic concurrency and real public deployment are outside this patch. No new dependencies or schema changes.
