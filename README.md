# FORM & FIELD — CMS Showcase

**A full-stack portfolio project for property publishing, website content management and campaign enquiry workflows.**

[**Explore the live website**](https://tutranz1124-source.github.io/CMS-Showcase/) · [**Try the CMS**](https://tutranz1124-source.github.io/CMS-Showcase/#admin) · [**Download verified release archives**](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15473296324)

[![CMS verification](https://github.com/tutranz1124-source/CMS-Showcase/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/tutranz1124-source/CMS-Showcase/actions/workflows/verify.yml)

Independent, AI-assisted fictional portfolio project. No real client data, production delivery or advertising integration. The public demo edits only your browser; the authenticated local edition uses a real API and SQLite database.

## Explore in five minutes

| Workflow | What to demonstrate |
| --- | --- |
| Properties | Draft, add images and structured content, publish and view the public listing |
| Website settings | Change copy, hero artwork and section order; preview unsaved edits |
| Campaigns | Link a sample landing page and generate an attributed enquiry URL |
| Leads | Submit a fictional enquiry, update its status, export CSV |
| Overview | Inspect saved totals, export content JSON, review and confirm an import |
| Local content history | Inspect before/after revisions and restore a historical snapshot |

Start with a fresh browser profile and use fictional data only. Follow the [guided demo](docs/DEMO_WALKTHROUGH.md) for a repeatable tour.

## Technical architecture

**HTML · CSS · JavaScript · FastAPI · Pydantic · SQLite · Pillow · Playwright · GitHub Actions**

| | Online demo | Local full-stack edition |
| --- | --- | --- |
| Persistence | Browser localStorage; combined content document and Web Locks | SQLite schema v7, transactions and conditional writes |
| Administration | Open fictional workspace | Single-admin sessions, CSRF and bearer API access |
| Media | Bundled WebP photography and SVG illustrations | Bundled illustrations and bounded JPEG uploads |
| Portability | JSON content import/export and enquiry CSV | Same workflows, server validation and transactional replacement |
| Recovery | Content export/import | Bounded revision history, reviewed recovery and verified SQLite backups |
| Runtime | GitHub Pages | Single loopback-bound FastAPI worker |

Design priorities: fixed-layout content editing, shared frontend, validated data contracts, no paid infrastructure, no mandatory external requests at runtime.

[Architecture and data model](docs/ARCHITECTURE.md) · [Technical case study](docs/CASE_STUDY.md)

## Engineering evidence

Release candidate (source revision, not a Git tag): [35e7681](https://github.com/tutranz1124-source/CMS-Showcase/commit/35e7681eb8fef2fffee975c1521044a2d2a0863a), December 1, 2026.

| Verification | Result |
| --- | --- |
| Python integration and packaging | 62 tests passed |
| JavaScript models | 16 tests passed |
| Chromium browser smoke | 4 tests passed |
| Chromium targeted audit | 2 scenarios, 54 view/viewport combinations passed |
| Windows and Ubuntu | Clean packaged installation, startup, restart and separate backup recovery passed |
| Distribution | Verified release archives produced |
| Deployment | GitHub Pages succeeded; 30 deployed assets match the static package byte-for-byte |
| Live browser audit | 48 checks passed across Chromium, Firefox and WebKit at 375px and 1440px |

[CI evidence](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525) · [Deployment evidence](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621465347) · [Browser audit artifact](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15472942984) · [Desktop/mobile screenshots](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15472757974) · [Live browser report and captures](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525/artifacts/15471614875)

These are automated engineering results, not customer outcomes or production performance metrics. Artifacts require GitHub access and expire; see [release evidence](docs/RELEASE.md) for the dates and remaining manual checks.

## Run locally

Install Python 3.11+ (CI baseline: 3.12). Extract the local ZIP or clone the repository.

- Windows: double-click **Start CMS.cmd**.
- macOS/Linux: run `sh start-cms.sh`.
- Alternatively: `python scripts/launch_local.py`.

First startup installs dependencies using the runtime version constraints. Open the printed loopback URL and enter the generated admin token. Stop with Ctrl+C. New installations use the OS user-data directory; existing legacy databases are reused, never silently moved.

[Installation, maintenance and backup instructions](docs/INSTALL.md)

For the static edition, extract the static ZIP and serve it with `python -m http.server 8080 --bind 127.0.0.1`. Browser content writes require HTTPS or localhost and Web Locks support.

## Build and verify from source

```sh
python -m pip install -r backend/requirements-dev.txt -c backend/requirements-lock.txt "playwright>=1.50,<2"
python scripts/build_styles.py --check
python -m unittest discover -s tests -v
node --test tests/test_project_model.cjs
python -m playwright install chromium
python tests/browser_smoke.py
python tests/browser_audit.py
```

The tests use disposable databases. From a clean source checkout, create static assets using `python scripts/build_pages.py _site`, or both release ZIPs using `python scripts/build_release.py release-dist --revision <full-commit-sha>`. CI gates packaging on regression and both platform operational rehearsals. CSS is maintained in [ordered source sections](styles/README.md); regenerate with `python scripts/build_styles.py` after edits.

## Scope

The local service is intentionally loopback-only, single-admin and single-worker. No live customer intake, ad tracking, payments, arbitrary page builder, multi-tenant permissions or public production deployment. Content-based concurrency tokens do not detect identical-state ABA; legacy bearer clients may omit tokens. Backups are plaintext and historical image references may be unavailable. Automated live checks passed in Chromium, Firefox and WebKit; manual visual inspection, actual Safari, real-device testing, macOS installation and Windows wrapper/graceful shutdown remain outstanding. [Image credits](docs/IMAGE_CREDITS.md) · [Release limitations and CV wording](docs/RELEASE.md).
