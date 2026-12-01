# CMS Showcase — FORM & FIELD

A compact full-stack real estate CMS portfolio project inspired by business website publishing and marketing workflows. Built independently with fictional branding, properties, campaigns and leads. No client code, production records, credentials or client media.

**Status: public static demo available; local backend is a portfolio edition.** CMS-06E.3 CI and Pages passed; check current revision results before release. [Live demo](https://tutranz1124-source.github.io/CMS-Showcase/).

[Verification workflow](.github/workflows/verify.yml) · [Release notes](docs/CMS-05F.md) · [Actions](https://github.com/tutranz1124-source/CMS-Showcase/actions)

## Two editions, one interface

| | Static Web Demo | Local Full-stack Edition |
| --- | --- | --- |
| Frontend | HTML, CSS, JavaScript | Same frontend |
| Data | Browser localStorage | REST API + SQLite |
| Administration | Open fictional demo | Single-admin session and CSRF |
| Project URLs | Hash routes | Server-rendered /projects/{slug} |
| Hosting | GitHub Pages | Loopback-only FastAPI |
| Data sharing | Same browser only | Local database |

The static edition is an interactive showcase, not a secure CMS or shared website editor. Its changes are visible only in that browser. Never enter real customer information in either edition.

## Implemented workflows

- Curated media catalog: choose from five image scenes for property covers and the homepage hero; optional cover descriptions; authenticated local uploads of optimized JPEG, PNG and WebP images (stored as JPEG). Static demo remains catalog-only. Both editions persist validated selections.

- Projects: create, edit, delete, draft/publish, stable unique slugs and public listings.
- Website settings: editable branding, homepage, collection and consultation copy, hero imagery, section order and optional artwork/thumbnails. Compact unsaved-content preview and property/site edit-loss protection.
- CMS overview: saved content totals, recent synthetic enquiries and quick actions.
- Campaigns: linked-property inventory, tagged first-party enquiry link generator and recorded enquiry counts. Attach an HTTPS landing URL or a bundled fictional sample. Local /campaigns/{slug} checks project publication before serving a campaign entry point.
- Consultation leads: predefined topics, optional published project, source and bounded UTM labels, status and internal demo notes. Server-generated IDs/timestamps and historical project snapshots.
- Marketing: optional SEO title/description, GA4, Google Ads and Meta Pixel identifier configuration. Tracking is preview only; no live tags or conversion events.
- Local backend: validated REST endpoints, transactional SQLite migrations, authorization, session expiry, CSRF, security response headers and an explicit public-file allowlist.

External landing pages open directly; no domain masking, reverse proxy, provider synchronization or real lead delivery. Static hash routes are not independently indexable SEO pages.

## Run locally

### Static demo

From the repository root, with Python 3.11+:

```sh
python scripts/build_pages.py _site
python -m http.server 8080 --bind 127.0.0.1 --directory _site
```

Open http://127.0.0.1:8080/ and select CMS workspace. The build destination must not already exist; use a fresh directory for another build. This packages only the static frontend, not the backend or repository files.

### Full-stack edition (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
$env:CMS_ADMIN_TOKEN = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))")
.\.venv\Scripts\python.exe -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and select CMS workspace. Enter the generated secret in the login form (view it privately in your shell with `$env:CMS_ADMIN_TOKEN`). Never commit the secret or put it in URLs. /docs links to the local OpenAPI JSON reference without external scripts.

Uploaded images are limited to 5 MiB input, 16 megapixels, 1800px output edge, 2 MiB output, 40 images and 40 MiB total. Only published project covers, galleries and the current hero are publicly served; deletion of referenced images is blocked. Use the verified backup command below with the server stopped.

SQLite data is stored in backend/data/cms.sqlite3 by default; CMS_DB_PATH can override it. Initial fictional records are seeded once. A restart preserves the database but invalidates process-local sessions. Use one loopback-bound worker. Do not expose the server to the internet. No default password, no cloud service.

## Back up the local edition

Stop the local server, activate the existing Python environment, and run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.backup_db backend/data/cms.sqlite3 cms-backup.sqlite3
```

Use a new destination filename in an existing private directory outside the repository when possible. The command uses SQLite's backup API, verifies database integrity, validates stored content and checks image references. It refuses to overwrite any file and removes a failed snapshot. For a restore rehearsal, point `CMS_DB_PATH` at a separate copy of the verified snapshot before starting the server. To restore the live database, stop the server and preserve the current database separately before replacing it; never restore over a running database. Sessions and admin secrets are not included in snapshots. No automatic restore or encrypted backup is provided.

## Verify

In the repository root, inside the Python environment:

```sh
python -m pip install -r backend/requirements-dev.txt "playwright>=1.50,<2"
python -m unittest discover -s tests -v
node --test tests/test_project_model.cjs
python -m playwright install chromium
python tests/browser_smoke.py
python tests/browser_audit.py
```

Python integration tests and browser tests use disposable storage. The static browser test uses the same allowlisted package as Pages, mounted under a project-site subpath. GitHub Actions runs syntax checks, API/model tests and browser smoke tests. Passing CI, local Windows verification and desktop/mobile visual review are release gates; no passing result is claimed until verified.

The Chromium audit checks three viewport widths, one visible main and H1, native control labels, action names, duplicate IDs, image alt attributes, horizontal overflow, and external requests. It records local resource sizes and descriptive timing metrics in `audit-results/browser-audit.json`; GitHub Actions uploads the report. Package budgets are 256 KiB total, 96 KiB CSS and 96 KiB JavaScript, excluding remote stock photos. This is not a Lighthouse score or full accessibility compliance audit. Remote photos are blocked during tests, and no timing threshold is asserted.

## Deployment

Static demo only. Configure Settings → Pages → Source → GitHub Actions. After reviewing the release gates, manually run **CMS verification** on main with the publish option enabled. The deployment job requires the regression job to succeed and uploads only the allowlisted static artifact. See [release notes](docs/CMS-05F.md). The repository currently also has an active Pages deployment; see the live demo above and Actions for the exact revision.

## Design decisions and limitations

Keep the architecture intentionally small: one frontend, one local FastAPI process, SQLite, no ORM, no paid hosting, no live analytics. Browser-only demo data is isolated from the local database. The local edition is a portfolio demonstration, not a hardened public service; no rate limiter, multi-worker session sharing or multi-user permissions. Multi-tab editing remains last-write-wins for content updates; image-reference integrity is enforced transactionally. Ordinary JSON writes are limited to 64 KiB; login and binary image uploads retain their separate limits. All campaign and lead data must remain fictional.

Development reviews: [correctness](docs/CMS-05A.md), [security](docs/CMS-05B.md), [cleanup](docs/CMS-05C.md), [presentation](docs/CMS-05D.md), [verification](docs/CMS-05E.md).

The approved visual refresh uses locally bundled fictional architectural SVG illustrations and an olive admin sidebar. Local full-stack operation uses bundled assets; the static demo also uses licensed remote photography with bundled fallbacks. See [visual refresh](docs/VISUAL_REFRESH.md).

The public static demo now uses [licensed architectural photography](docs/IMAGE_CREDITS.md) with SVG fallbacks and restrained CSS motion. Local full-stack operation remains offline-capable; no third-party image requests from local mode.

The public presentation uses an architecture-editorial composition, with overlapping hero, asymmetric project gallery and contrasting consultation chapter. See [art direction](docs/EDITORIAL_REFRESH.md).

See [image sources](docs/IMAGE_CREDITS.md) and [Atelier component refinement](docs/ATELIER_REFINEMENT.md) for the current art direction.

Property details support optional classifications, extended text, five highlights and three illustrative gallery images. Media references are protected in both draft and published records.
