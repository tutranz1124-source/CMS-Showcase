# Portfolio release evidence and gates

Baseline verified on December 1, 2026: commit 7623cbcc257f4c9c57c7b462edc21a54935131d3.

| Gate | Status / evidence |
| --- | --- |
| Backend | 37 passed in [baseline CI](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46605678270) |
| JS | 10 passed, same run |
| Browser smoke | 2 passed, same run |
| Targeted browser audit | 2 passed, 54 combinations, same run |
| Resource budgets | 204,843 total / 262,144 limit; CSS 79,102 / 98,304; JS 68,838 / 98,304 bytes |
| Public Pages | [Baseline deployment succeeded](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46605674221) |
| Current revision | Check current Actions result; no result is claimed in advance |
| Screenshot artifact | Portfolio baseline cf39b7a CI succeeded and generated artifacts |
| Live visual review and actual stock-photo delivery | Ten verified self-hosted derivatives promoted; latest deployment/browser verification pending |
| Windows run and restore rehearsal | Launcher implementation added; Windows runner verification and manual double-click/restore rehearsal pending |
| Firefox / Safari / real device checks | Pending |
| Full accessibility / performance certification | Not claimed |
| Recorded video | Not yet created |

The current release is a portfolio candidate, not an internet-facing production release. The existing branch-root Pages deployment is separate from the optional manual allowlisted workflow; source configuration has not been changed. Never add local data, secrets or screenshot artifacts containing private information to a published branch.

## CV-ready wording

**FORM & FIELD — Full-stack CMS Showcase | Independent portfolio project**

- Developed a property content management showcase with shared JavaScript UI, FastAPI REST endpoints and SQLite persistence, supporting draft/publication workflows, configurable website content and reusable image galleries.
- Implemented bounded image ingestion, transactional media reference protection, local administrator authentication and verified database snapshots.
- Connected campaign-linked property publishing to synthetic enquiry tracking, and established automated API, model and Chromium regression checks in GitHub Actions.

These bullets describe the implemented project, not paid client delivery, production metrics or unaided authorship. The project was developed through AI-assisted iterative implementation; be prepared to explain and demonstrate the architecture, constraints and tests yourself.

[Live demo](https://tutranz1124-source.github.io/CMS-Showcase/) · [Case study](CASE_STUDY.md) · [Architecture](ARCHITECTURE.md)

## Distribution

Main-branch CI packages only after regression and both launcher matrix jobs succeed. Download cms-release-packages from the successful workflow artifacts. Verify SHA256SUMS.txt; each ZIP has RELEASE-MANIFEST.json. Artifacts expire after 30 days and are not permanent GitHub Releases. Packages are deterministic for identical inputs and revision; dependency versions are constrained, not hash-pinned. Manual operational verification remains pending.

## Operational verification gate

Baseline aa3aa3e passed all CI jobs (62 Python tests, 16 JS tests, four browser smoke tests, two audit scenarios, Windows/Ubuntu installation and archive generation). [Release artifact](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46618315257/artifacts/15469893984) expires December 31, 2026. The new operational test builds the same deterministic archive from the checked-out commit on each platform, installs in a temporary directory with spaces, starts the packaged launcher on a disposable loopback port, verifies cookie/CSRF/If-Match authentication, writes content and an enquiry, restarts with a rotated token, validates persistence and backup reopen, and checks occupied-port rejection. Publication of new archives depends on this test. New results pending; Windows process-tree termination is not a manual graceful shutdown rehearsal, and macOS/real-device checks are not claimed.
