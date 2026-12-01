# Case study — FORM & FIELD

## Problem and intended users

A small property business needs to maintain listings and campaign content without repeatedly editing code. A site visitor needs to explore the published collection and submit an enquiry; a content operator needs to draft, preview and publish content, manage images and follow up on recorded enquiries.

FORM & FIELD is an independent fictional portfolio exercise inspired by this workflow, not a commissioned client system. It demonstrates how a narrow CMS can support an end-to-end content and marketing process without a full page builder, CRM or advertising platform.

## Solution

The visitor-facing website combines cinematic architectural imagery, editorial typography and responsive layouts. The CMS exposes five task-oriented views: Overview, Projects, Campaigns, Website settings and Leads. Drafts are excluded from the public collection; optional content sections appear only when populated. The editor allows controlled composition and previews unsaved content without writing it to the public state.

The same UI serves a low-friction public demonstration and a local authenticated FastAPI application. The static edition persists in localStorage; the local edition validates REST payloads and stores data in SQLite. A visitor can test the workflow online without running a server, while an engineering reviewer can inspect and exercise actual persistence, authorization and migrations locally.

## Business workflow

```mermaid
flowchart LR
  A[Create draft] --> B[Add content and images]
  B --> C[Preview and save]
  C --> D[Publish property]
  D --> E[Link campaign]
  E --> F[Generate tagged enquiry URL]
  F --> G[Record synthetic enquiry]
  G --> H[Update lead status]
  H --> I[Review derived counts]
```

The CMS records campaign labels and counts matching enquiries. It does not collect impressions, clicks, revenue or real customer details. The local edition serves published property pages and campaign entry points without proxying external destinations.

## Engineering decisions and trade-offs

| Decision | Reason and trade-off |
| --- | --- |
| Shared vanilla frontend | Small runtime footprint and no build framework; growing UI logic needs disciplined modularization |
| Browser-local static edition | No paid hosting or backend setup for reviewers; changes are not globally shared |
| SQLite and one local API worker | Simple operation and atomic writes; intentionally limited concurrency model |
| BLOB image storage | One database snapshot includes content and media; quota needed to bound growth |
| Curated image keys and bounded uploads | Avoid arbitrary URL fetching and path-based uploads; less flexibility than a general media platform |
| Fixed-layout editor | Preserve design quality and validated structure; not a drag-and-drop builder |
| Session and CSRF checks | Protect local authenticated actions; sessions are process-local and not distributed |
| Staged validation and backups | Prevent invalid media references and verify restorable snapshots; no automatic or encrypted recovery |

## Verification evidence

The [December 1, 2026 baseline CI](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46605678270) passed 37 Python integration tests, 10 JavaScript model tests, two browser smoke tests and two targeted Chromium audit scenarios. The audit covers 54 view/viewport combinations across static and local editions. The [baseline Pages deployment](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46605674221) also succeeded.

At revision 7623cbc, the static allowlisted frontend totals 204,843 uncompressed bytes excluding remotely hosted stock photos (79,102 CSS and 68,838 JS bytes). This is a measured repository footprint, not a real-world transfer measurement, Lighthouse score or user-speed improvement.

Tests cover authentication, CSRF, input validation, publication, migration, media reference integrity, backup and reopen, content previews, attribution and responsive navigation. See [architecture](ARCHITECTURE.md), [release gates](RELEASE.md) and the current Actions run for evidence.

## What the project demonstrates

Full-stack integration, translating business workflows into bounded data contracts, CRUD and publication lifecycle, relational persistence, transaction-aware validation, secure local image processing, responsive UI, repeatable automated verification and technical documentation.

## Limitations and future scope

No real client adoption or commercial outcome is claimed. The system is not production-ready for public internet hosting, has no multi-user permissions or stale-write conflict resolution, and does not send real advertising events. Manual Windows, cross-browser, stock-photo delivery and visual review remain outstanding. Screenshots from the automated local environment depict bundled illustrations rather than externally loaded photography.

Feature scope is frozen for portfolio release. Subsequent changes should address demonstrable defects and verification gaps rather than add unrelated features.
