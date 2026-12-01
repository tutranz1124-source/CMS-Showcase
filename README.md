# FORM & FIELD — CMS Showcase

A full-stack real estate content management portfolio project, demonstrating a small business's workflow from property publishing to campaign enquiries.

[**Open the website**](https://tutranz1124-source.github.io/CMS-Showcase/) · [**Open the CMS**](https://tutranz1124-source.github.io/CMS-Showcase/#admin) · [Case study](docs/CASE_STUDY.md) · [Architecture](docs/ARCHITECTURE.md) · [Demo walkthrough](docs/DEMO_WALKTHROUGH.md)

[![CMS verification](https://github.com/tutranz1124-source/CMS-Showcase/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/tutranz1124-source/CMS-Showcase/actions/workflows/verify.yml)

**Independent, fictional portfolio demonstration.** No client code, customer records or live advertising integration. The online demo is browser-local; the authenticated full-stack edition runs separately on your machine.

## What to try

| Workspace | Demonstrated workflow |
| --- | --- |
| Projects | Create a draft, choose imagery, add optional content, publish and inspect the public property page |
| Website settings | Edit copy, hero image and section composition; preview unsaved changes |
| Media | Choose curated imagery; in local mode, upload optimized images and protect referenced assets |
| Campaigns | Associate a landing page with a property and generate a tagged enquiry URL |
| Leads | Submit a fictional enquiry, retain campaign labels and update its status |
| Overview | Inspect derived content and enquiry totals and use quick actions |

The [walkthrough](docs/DEMO_WALKTHROUGH.md) demonstrates the complete sequence without real contact data. The Overview includes an optional five-step guide. Fresh demo records include fictional extended descriptions, classifications, highlights and galleries; existing saved records are not enriched or overwritten.

## Technical design

**Frontend:** HTML, CSS, vanilla JavaScript with focused presentation modules. **Backend:** Python, FastAPI, Pydantic, SQLite, Pillow. **Verification:** Python unittest, Node test runner, Playwright Chromium, GitHub Actions.

| | Public static demo | Local full-stack edition |
| --- | --- | --- |
| Persistence | Browser localStorage | SQLite with transactional writes and schema migrations |
| Administration | Open fictional workspace | Single-admin opaque session, CSRF and bearer API access |
| Images | Self-hosted licensed WebP photography with bundled SVG fallback | Bundled illustrations plus validated JPEG uploads |
| Public detail routes | Hash navigation | Server-rendered /projects/{slug} and /campaigns/{slug} |
| Deployment | GitHub Pages | One loopback-bound FastAPI worker |
| Enquiries | Synthetic records in this browser | Synthetic records in local SQLite |

The online demo does not modify the shared website or other visitors' browsers. The local edition is not an internet-facing production service.

## Engineering evidence

Verified baseline: [7623cbc](https://github.com/tutranz1124-source/CMS-Showcase/commit/7623cbcc257f4c9c57c7b462edc21a54935131d3), December 1, 2026.

| Check | Baseline result |
| --- | --- |
| Python integration suite | 37 passed |
| JavaScript model tests | 10 passed |
| Browser smoke tests | 2 passed |
| Chromium targeted audit | 2 scenarios passed, 54 viewport/view combinations |
| Static assets | 204,843 bytes (200.0 KiB) before compression, excluding remote photos |
| GitHub Pages | Deployment succeeded |

[Baseline CI evidence](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46605678270) · [Baseline deployment](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46605674221) · [Current runs and screenshot artifacts](https://github.com/tutranz1124-source/CMS-Showcase/actions/workflows/verify.yml)

These are engineering verification results, not customer outcomes or live performance metrics. See the current workflow for newer revisions. The historical baseline screenshots used bundled illustrations. New static captures use committed WebP photography; local captures retain SVGs. Actual live delivery still requires verification.

## Run locally

### Static demo

From the repository root, with Python 3.11+:

```sh
python scripts/build_pages.py _site
python -m http.server 8080 --bind 127.0.0.1 --directory _site
```

Open http://127.0.0.1:8080/ and select CMS workspace. The build destination must not already exist; use a fresh directory for another build. This packages only the static frontend, not the backend or repository files.

### Full-stack edition — quick start

Install Python 3.11+ first. On Windows, double-click **Start CMS.cmd**. On macOS/Linux, run `sh start-cms.sh`. The first run creates the repository's virtual environment and installs dependencies (internet access required). Later runs reuse the environment unless requirements change. Open the loopback URL printed in the console and enter the generated per-run admin token. Keep the console private and stop the server with Ctrl+C.

New launcher databases are stored outside the repository: `%LOCALAPPDATA%\FormFieldCMS\cms.sqlite3` on Windows, `~/Library/Application Support/FormFieldCMS/cms.sqlite3` on macOS, or the XDG user-data directory on Linux. An existing legacy database under `backend/data/` is reused, not moved; if both locations contain a database the launcher asks you to select one with `--db` or `CMS_DB_PATH`. The manual startup below still uses its original default. The launcher generates a new token every run unless you supply `CMS_ADMIN_TOKEN` yourself; it never writes a secret file.

Options: `python scripts/launch_local.py --install-only`, `--repair`, `--db PATH`, or `--port 8001`. For backups use the database path printed by the launcher. See [local installation guide](docs/INSTALL.md).

### Full-stack edition (manual Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
$env:CMS_ADMIN_TOKEN = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))")
.\.venv\Scripts\python.exe -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and select CMS workspace. Enter the generated secret in the login form (view it privately in your shell with `$env:CMS_ADMIN_TOKEN`). Never commit the secret or put it in URLs. /docs links to the local OpenAPI JSON reference without external scripts.

Uploaded images are limited to 5 MiB input, 16 megapixels, 1800px output edge, 2 MiB output, 40 images and 40 MiB total. Only published project covers, galleries and the current hero are publicly served; deletion of referenced images is blocked. Use the verified backup command below with the server stopped.

SQLite data is stored in backend/data/cms.sqlite3 by default; CMS_DB_PATH can override it. Initial fictional records are seeded once. A restart preserves the database but invalidates process-local sessions. Use one loopback-bound worker. Do not expose the server to the internet. No default password, no cloud service.

### Refresh self-hosted photography

With the existing Python environment and Pillow installed:

```sh
python scripts/prepare_photos.py prepared-photos
python scripts/build_pages.py offline-demo --photos prepared-photos
python -m http.server 8080 --bind 127.0.0.1 --directory offline-demo
```

Preparation needs internet access to the five existing licensed sources. It creates two bounded WebP sizes per scene and a checksum manifest; the resulting static package needs no photo CDN at runtime. The normal static build now packages the committed, checksum-verified WebP assets automatically. The optional flag supplies a replacement prepared directory for local review. The local FastAPI edition remains unchanged. The separate read-only **Prepare offline photography** workflow produces downloadable packages when the sources are reachable. The initial 10 derivatives were generated and verified (870,296 bytes); review refreshed assets before replacing the committed set.

## Export content and enquiries

Overview offers versioned content JSON (all saved properties, including drafts, and website settings). The package lists required uploaded-media IDs but does not contain image bytes, credentials, tracking settings or enquiries. Use SQLite snapshots for full local recovery. Leads offers UTF-8 CSV with UTC timestamps, historical property titles, campaign labels and fictional notes; formula-like cells are escaped. These are private downloads, not remote uploads. Unsaved editor fields are excluded; static content exports reflect the current applied browser state; enquiry exports may include session-only changes when storage fails. Local exports read the authenticated API and are not a multi-table transactional snapshot. The read-only import preview checks complete v1 packages (up to 2 MiB and 250 properties), identifies changed fields and missing media, and displays prospective replacement effects. The local edition validates again on the server, returns a review fingerprint, and allows explicit confirmed replacement of properties and website settings in one SQLite transaction. Stale reviews and missing images block replacement. The static edition uses one combined versioned localStorage document for properties and site settings, with Web Locks serialization and stale-state checks between cooperating tabs. It imports the legacy keys on first read and retains them unchanged; the first successful content write establishes the combined document. Safe content writes require a browser supporting Web Locks on HTTPS or localhost. Failed content writes do not apply session-only changes. Enquiries, media and tracking configuration are retained. Back up before replacing content.

## Back up the local edition

Stop the local server, activate the existing Python environment, and run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.backup_db backend/data/cms.sqlite3 cms-backup.sqlite3
```

Use a new destination filename in an existing private directory outside the repository when possible. The command uses SQLite's backup API, verifies database integrity, validates stored content and checks image references. It refuses to overwrite any file and removes a failed snapshot. For a restore rehearsal, point `CMS_DB_PATH` at a separate copy of the verified snapshot before starting the server. To restore the live database, stop the server and preserve the current database separately before replacing it; never restore over a running database. Sessions and admin secrets are not included in snapshots. No automatic restore or encrypted backup is provided.

## Release packages

Successful main-branch CI (including packaged Windows and Ubuntu operational rehearsals) publishes a **cms-release-packages** artifact containing separate local and static ZIPs and SHA256SUMS.txt. The local archive includes launchers, runtime code, locked dependency versions, backup tooling and the static build sources; the static archive contains only the public demo and credits. Both have a per-file integrity manifest. Extract into a new directory; no database, secrets, virtual environment, Git history or test caches are included. Runtime dependency constraints match the observed Windows/Ubuntu Python 3.12 install; Python and packages still need to be installed, and wheel hashes are not pinned. See [installation guide](docs/INSTALL.md). To build from a clean checkout:

```sh
python scripts/build_release.py release-dist --revision <full-commit-sha>
```

The supplied revision labels provenance; use the actual checked-out commit. ZIP contents, ordering, timestamps and text line endings are normalized. Archives are deterministic for identical allowlisted inputs and revision.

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

The Chromium audit checks three viewport widths, one visible main and H1, native control labels, action names, duplicate IDs, image alt attributes, horizontal overflow, and external requests. It records local resource sizes and descriptive timing metrics in `audit-results/browser-audit.json`; GitHub Actions uploads the report. Package budgets are 256 KiB for the frontend shell, 96 KiB CSS, 96 KiB JavaScript and 1,500 KiB for self-hosted photography. This is not a Lighthouse score or full accessibility compliance audit. External requests are blocked during tests, and no timing threshold is asserted.

## Frontend stylesheet maintenance

Edit the ordered files under [styles/](styles/README.md), then run `python scripts/build_styles.py` and commit the regenerated `styles.css`. CI and static packaging reject a stale bundle. Both editions still load one stylesheet; no CSS runtime loader or build dependency was introduced.

## Deployment

The existing public Pages demo uses the configured branch deployment. A separate manual workflow packages only allowlisted frontend assets and 10 verified WebP files after regression checks; its publish job requires configuring Pages Source to GitHub Actions first. This repository configuration was not changed by the portfolio release. The local FastAPI service is not deployed to Pages. Never publish a database, credentials or private media.

## Scope and limitations

- No multi-tenant service, real customer intake, live tags, ad conversions, payment processing or external landing-page proxy.
- Local single-admin, one worker; browser property and site writes use conditional tokens; tracking and enquiry edits remain last-write-wins. No rate limiter or role-based permissions.
- Backups are plaintext SQLite snapshots, not encrypted or automatically restored.
- Chromium automated checks are targeted regressions, not full WCAG or Lighthouse certification; Windows and cross-browser manual validation remain outstanding.
- Online photography is illustrative and licensed; [image credits and license](docs/IMAGE_CREDITS.md). Live image delivery and real-device visual review remain outstanding.

[Release evidence and gates](docs/RELEASE.md) · [Technical case study](docs/CASE_STUDY.md) · [Original development notes](docs/CMS-05F.md)

### Local editing concurrency

The authenticated browser reads `/api/admin/editor-state` for one consistent project/site snapshot and resource-specific quoted edit tokens. Updates/deletes of existing projects and website settings send `If-Match`; the server checks it inside the write transaction. Stale writes return 412 and retain unsaved form inputs, requiring a reload before further mutations. Cookie clients must provide a token (428 if absent); existing authenticated bearer clients may omit it for compatibility, or opt into conditional writes. Tokens describe content, not monotonic revisions; identical-state ABA is not detected. New property creation, tracking and enquiry edits are outside this guard.

### Local content history

Schema 7 includes bounded property and website revision snapshots, written atomically with successful create, edit, delete and import changes. Overview → Content history lists 50 entries per page and displays before/after values. Retention: newest 20 per resource, 500 total. No-op changes do not create revisions. Backups verify and include history; historical image references may point to removed images. Existing databases migrate without fabricated history. Static demo has no revision log. Local recovery supports restoring one non-empty historical before/after snapshot after a server preview and confirmation. Missing media and conflicting slugs block recovery; stale reviews are rejected. Restored deleted properties retain their ID and are appended to the property list. Publication status is restored exactly; recovery is itself recorded as a revision.
