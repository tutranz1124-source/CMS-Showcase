# CMS Showcase

An independent, portfolio-safe real estate content management application inspired by common business website workflows. All data and branding are fictional. No client code, credentials, media or production records are included.

## Project goals

- Public real estate website with project listings, articles and consultation workflow.
- Admin workspace for content editing, draft/publish states, media and landing page management, and lead processing.
- A GitHub Pages interactive demo with isolated browser-local data.
- A separately runnable local full-stack edition with a real REST API, SQLite, server-side validation and authentication.

GitHub Pages is a static host. Demo editing is not a secure administration service and must never accept real customer data. Full-stack functionality must be demonstrated separately; no claims of production readiness or completed functionality are implied by the roadmap.

## Implementation roadmap

1. CMS-01 — repository foundation, public/demo admin navigation, synthetic data and responsive design.
2. CMS-02 — project and article CRUD, draft/publish and preview, safe rendering, persistence.
3. CMS-03 — media library, landing-page registry, consultation intake and lead workflow.
4. CMS-04 — local REST API, SQLite migrations, authentication and authorization, validation.
5. CMS-05 — integration tests, deployment checks, accessibility and portfolio case study.

## Constraints

No Vercel, paid cloud service, client credentials or live client integrations. Keep the solution small and demonstrable. Prefer relative URLs for GitHub project Pages. Public demo must clearly disclose simulated workflows and offer a reset. Maintain honest feature status and documented verification.

## Status

CMS-01 foundation and CMS-02A project publishing implemented: create/edit/delete, unique project slugs, draft/published status, project detail pages, browser-local persistence and reset. Legacy demo records without slugs are normalized in memory and persisted on the next edit. Public links use hash routing for static hosting; locally edited projects are visible only in the same browser. No actual external landing-page proxy, shared backend, or Pages deployment is verified.

The core product is a compact business website CMS inspired by real estate publishing workflows: project management, website settings, external landing-page registration, and basic marketing/lead operations. Avoid generic enterprise CMS features without a clear demonstration need.

CMS-02B adds a fixed-layout Website Settings editor for the site name, hero text, CTA label, project section and footer. Settings and projects use independent localStorage keys and reset controls; no HTML injection, arbitrary scripts or layout builder. Changes apply immediately to the same browser. The settings model accepts missing fields with defaults and validates known values. Browser runtime and deployment are still unverified.

CMS-03A adds an optional landing-page URL to each existing project, keeping one publishing workflow and one slug. A bundled fictional standalone campaign is included and linked from the default Canopy project. Existing saved records without a landing URL remain unchanged until edited. The public detail page shows the campaign CTA only for a published project; deleting/unpublishing the project removes its public entry point, not the independent campaign page. External HTTPS links open directly in a new tab with noopener/noreferrer. No external fetching, iframe, reverse proxy, domain masking, provider API or automatic external publishing is implemented. The same-origin sample page is public and intentionally independent of project publication. Browser runtime is not verified.

CMS-03B adds a synthetic consultation workflow: public website, project details and the bundled campaign can create browser-local leads. The form uses a fixed fictional visitor identity, predefined enquiry topics, optional published-project selection and controlled source labels (not real marketing analytics). No personal contact fields, network requests or email delivery. Leads retain a stable project ID and original title; removed projects remain identifiable. The CMS can edit status (new/contacted/closed) and demo notes, or clear all demo leads independently. Limit: 500 leads. Model checks executed in the code-generation environment; browser runtime and deployment remain unverified. External campaigns do not send lead data back automatically.

CMS-03C adds optional project SEO title/description (runtime document metadata with fallback), a separate browser-local tracking configuration editor for GA4, Google Ads and Meta Pixel identifiers, and bounded campaign attribution on synthetic leads. Tracking is configuration preview only: no tags, conversion events, cookies for tracking, external requests or account verification. Identifier checks validate a conservative syntax, not provider account validity. The demo accepts three short URL query labels (utm_source, utm_medium, utm_campaign), ignores other fields, and snapshots them on enquiry creation. Use fictional campaign labels only; do not put personal data in URLs. The bundled campaign uses a fixed synthetic attribution example, not a real ad click. Hash routes and runtime meta tags are not independently indexable SEO pages. Browser runtime and deployment remain unverified.


## CMS-04A — local project API

This independent backend is not yet connected to the browser demo. It serves project CRUD, draft/public visibility, server-generated unique slugs, SQLite persistence, and authenticated admin endpoints. It does not serve static files, execute tracking, fetch landing pages, or store leads/settings yet.

Python 3.11+; from the repository root on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
$env:CMS_ADMIN_TOKEN = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))")
.\.venv\Scripts\python.exe -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs for the local API reference and OpenAPI JSON. Use a local HTTP client with the token held in the shell environment; do not commit or expose it. The CDN-backed interactive Swagger UI was removed in CMS-05B. Use a new random token for local development. No default credential, no CORS, no public deployment. Optional CMS_DB_PATH changes the SQLite location. The database is seeded once and is excluded from version control.

Run the prepared integration tests with `python -m pip install -r backend/requirements-dev.txt` and `python -m unittest discover -s tests -v` in the environment. Tests use temporary databases. Tests have been authored but not executed against the committed backend yet. Next: settings/leads storage and server-side session authentication, then frontend integration. No claim of production readiness.


## CMS-04B — settings and synthetic leads API

The same SQLite database now migrates from schema 1 to 2 transactionally, preserving existing projects. New databases migrate through both versions. Website settings and tracking configuration are independent singleton records; no live tracking is activated. PUT replaces a settings document (omitted fields receive defaults). Tracking settings and lead administration require the existing bearer token.

| Method | Endpoint | Access |
| --- | --- | --- |
| GET | /api/settings | Public |
| PUT | /api/admin/settings | Admin |
| GET, PUT | /api/admin/tracking | Admin |
| POST | /api/leads | Public synthetic enquiry only |
| GET, DELETE | /api/admin/leads | Admin |
| PUT | /api/admin/leads/{id} | Admin |

Lead intake accepts only predefined topics, a published project ID (or general enquiry), source labels and bounded UTM labels. The server generates identity, time, status and the project-title snapshot. No email, name or phone fields. Admin updates are limited to status and fictional notes; historical leads survive deletion of a project. The 500-lead cap is enforced inside the write transaction. The public response contains only the generated ID and initial status. Clear leads is independent of project and settings data.

This remains a local development API, not an internet-facing intake service. No rate limiter or CAPTCHA is provided, and source/UTM values are unverified client-supplied labels. Frontend integration and session authentication are pending. Six additional integration test methods cover authorization, validation, persistence, migration and lead workflows; authored, not yet executed.


## CMS-04C — single-admin browser authentication

Use the existing randomly generated CMS_ADMIN_TOKEN as the single local admin login secret. No password database, default password, account registration or extra dependencies. The login response issues an opaque session cookie (HttpOnly, SameSite=Strict, /api path, Secure when served over HTTPS) and a separate CSRF token. The browser should retain the CSRF token in memory, recover it from GET /api/auth/session after reload, and send it as X-CSRF-Token on cookie-authenticated mutations. Login and cookie mutations require an exact same-origin Origin header. Login accepts JSON only; logout revokes the session and clears the cookie. API responses use Cache-Control: no-store.

| Method | Endpoint | Access |
| --- | --- | --- |
| POST | /api/auth/login | Same-origin JSON with token |
| GET | /api/auth/session | Valid session cookie |
| POST | /api/auth/logout | Valid session, origin and CSRF |

Existing Authorization: Bearer API clients remain supported; explicit invalid authorization never falls back to a session. Sessions are process-local, hashed by opaque token, expire after eight hours (absolute), limited to 64 active sessions, and invalidated on restart. Successful re-login rotates the current browser session. No schema migration is needed. Use a single worker bound to loopback; HTTP loopback intentionally does not set Secure. No internet-facing deployment, multi-worker session sharing or rate limiter is claimed. Do not use a human-chosen weak token. Frontend login and API integration remain pending. Seven new auth test methods are authored, not yet executed.

## CMS-04D — shared frontend integration

Start the same loopback server described above and open http://127.0.0.1:8000/ (not /docs) for the local full-stack edition. The server sets an explicit HTML mode marker and serves only an allowlist of UI assets. Static index.html still runs in demo mode using browser storage. Local mode does not read or write demo localStorage, does not fall back to it on API failure, and uses the same-origin REST API for all project, settings, tracking and lead writes. Sign in with CMS_ADMIN_TOKEN; session and CSRF handling follow CMS-04C. The destructive project demo reset is hidden in local mode; settings, tracking and lead resets use existing API endpoints. No automatic import from browser storage. Local state is a view of server data; reload to refresh changes from another tab. No live tracking, domain masking or independent SEO URLs yet. Browser and integration tests are still pending; one allowlist test method is provided.


## CMS-04E — public publishing and routing

The local edition now links published projects to /projects/{slug}, with server-rendered HTML title, description and visible content. /campaigns/{slug} is a project-scoped campaign entry point: the fictional sample is rendered locally; an external campaign displays an explicit outbound HTTPS link, not an iframe, proxy or automatic redirect. Both routes check publication state at request time and return HTTP 404 for unavailable projects (and absent campaigns). The standalone sample asset remains public independently. Public-page links preserve only the three allowed UTM labels and the sample campaign consultation link preselects its project. User-provided markup is escaped. Static GitHub Pages retains its original hash routes. The server-rendered pages are local-only; no search-engine ranking or deployment is claimed. No database migration or dependency added.

Feature scope is now frozen: proceed to stabilization, security review, browser/API tests and portfolio release. Two new web integration test methods are authored, not executed. Domain masking, automatic provider sync and live advertising integration are explicitly outside this compact showcase's current scope.

CMS-05A starts the feature-frozen stabilization phase. See [correctness review](docs/CMS-05A.md) for fixes and test limitations. Local server writes are never automatically retried after an ambiguous outcome. Reload to refresh server state when requested.

CMS-05B hardens local browser responses, blocks explicit cross-origin writes and requires JSON for public lead intake. See [security review](docs/CMS-05B.md). The static demo retains browser-local storage and is not a secure admin service.

CMS-05C performs targeted cleanup of Unicode model lengths, lead rendering and route refresh behavior; see [cleanup review](docs/CMS-05C.md). No feature expansion or architectural rewrite.

CMS-05D refines the shared website and admin UI without changing the API or data schema. See [presentation review](docs/CMS-05D.md). Visual and runtime verification remain pending.

CMS-05E adds a [verification workflow](.github/workflows/verify.yml) and [test scope](docs/CMS-05E.md). CI and browser results must be checked before release; adding tests is not evidence that they pass.
