# Case study — FORM & FIELD

## Problem

A small property business needs to manage listings and marketing content without editing source code for routine changes. An operator should be able to draft, publish, maintain media, link campaigns and review enquiries, while a visitor should see only published content.

FORM & FIELD is an independent fictional portfolio project developed through AI-assisted iterative implementation. It is not a commissioned system and does not claim client adoption, commercial results or production scale.

## Approach

A narrow, fixed-layout CMS supports the core business lifecycle without a general page builder or CRM.

```mermaid
flowchart LR
  A[Draft property] --> B[Content and media]
  B --> C[Preview and publish]
  C --> D[Link sample campaign]
  D --> E[Generate tagged enquiry URL]
  E --> F[Synthetic enquiry]
  F --> G[Update status and export]
```

The shared responsive interface serves two environments: a browser-only online demo and an authenticated local FastAPI application. The online version reduces the barrier to trying the project; the local version demonstrates actual API boundaries, database persistence and operational recovery.

## Engineering challenges and decisions

| Challenge | Implementation | Trade-off |
| --- | --- | --- |
| Content consistency | Canonical models, validated draft/publication status and fixed-layout settings | Less flexibility than arbitrary HTML editing |
| Two persistence modes | Shared frontend, explicit mode marker; combined browser content document and Web Locks versus SQLite transactions | Browser writes need a secure context and cooperating tabs |
| Concurrent edits | Resource-specific content tokens checked inside SQLite write transactions | Identical-state ABA is not detected; bearer compatibility retained |
| Media integrity | Bounded image decode/re-encode, validated references, transactional deletion guard, BLOB storage | Local media quota; historical images are not pinned |
| Content migration | Versioned JSON exports, strict package validation, reviewed atomic replacement and CSV reporting | JSON does not include image bytes; it is not a database backup |
| Recovery | Before/after revisions, bounded retention and confirmed single-resource restoration | No complete timeline rewind or immutable audit log |
| Deployment | Local launchers, version constraints, deterministic allowlisted archives and checksums | Python installation and initial package download still required |

The local API uses opaque administrator sessions, same-origin and CSRF checks, bounded request bodies and loopback hosting. No authentication or credentials are shared with the public static demo.

## Evidence

The [verified application revision 35e7681](https://github.com/tutranz1124-source/CMS-Showcase/commit/35e7681eb8fef2fffee975c1521044a2d2a0863a) passed [CI](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525) on December 1, 2026:

- 62 Python integration/packaging tests and 16 JavaScript tests.
- Four Chromium browser smoke tests and two targeted audit scenarios spanning 54 view/viewport combinations.
- Clean extracted application rehearsals on Windows and Ubuntu, including startup, conditional writes, restart persistence, token invalidation, backup reopen and occupied-port rejection.
- Thirty deployed assets matched the static package byte-for-byte; 48 live view/viewport/browser checks passed in Chromium, Firefox and WebKit, including responsive hero decoding.
- Deterministic release archive generation, and [successful Pages deployment](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621465347).

The [release evidence](RELEASE.md) links to the downloadable archive, screenshots and audit report. These test counts and outcomes are verification evidence, not customer usage, revenue or measured business impact.

## What to demonstrate in an interview

Explain the distinction between public and admin data, why the edit token must be checked inside the write transaction, how a media deletion is prevented while active content references it, and why a portable JSON package differs from a full SQLite backup. Demonstrate one publication workflow and one rejected stale or invalid write. Review the code and run the demo before representing any capability as personal expertise.

## Remaining limitations

Local-only single-admin architecture, no multi-tenant permissions or public hosting hardening, no real customer intake, no real advertising events, no encrypted backup or automatic database recovery. Chromium checks are targeted automated checks rather than accessibility certification or live performance measurements. Manual Windows wrapper, macOS installation, actual Safari and real-device inspection remain open. Automated Firefox and WebKit live checks are verified; no human visual review is claimed.

Feature scope is frozen for the portfolio candidate. Prefer demonstrable fixes and verification over further feature expansion.
