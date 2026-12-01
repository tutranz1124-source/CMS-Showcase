# Architecture and data model

The two editions deliberately share the frontend and separate persistence. The browser-only deployment does not call the local API, and local mode never falls back to browser-local demo data on API failure.

```mermaid
flowchart TD
    U[Visitor or administrator] --> UI[Shared HTML CSS JavaScript]
    UI --> M{Server-provided mode marker}
    M -->|Demo| LS[Browser content store and localStorage]
    M -->|Local| API[FastAPI loopback server]
    API --> AUTH[Admin session or bearer guard]
    API --> PUB[Published content and synthetic intake]
    AUTH --> V[Pydantic validation and reference checks]
    PUB --> V
    V --> DB[(SQLite schema v7)]
    AUTH --> IMG[Pillow bounded image pipeline]
    IMG --> DB
    DB --> SSR[Script-free public detail and campaign pages]
    DB --> BACK[Verified SQLite backup CLI]
    DB --> REV[Bounded revisions and reviewed recovery]
```

The mode marker selects a persistence adapter; it is not an authorization mechanism. The backend enforces its own admin guard. Site composition is fixed-layout with bounded settings, rather than arbitrary executable markup.

## Persisted data

```mermaid
erDiagram
    PROJECTS {
        string id PK
        string slug UK
        string title
        string location
        string description
        string status
        string landingUrl
        string coverImage
        string gallery "JSON array"
        string highlights "JSON array"
    }
    CMS_SETTINGS {
        string key PK
        string value "JSON document"
    }
    MEDIA {
        string id PK
        string name
        int width
        int height
        blob data
    }
    LEADS {
        string id PK
        int createdAt
        string projectId
        string projectTitle
        string topic
        string source
        string status
        string note
        string attribution "JSON document"
    }
    CONTENT_REVISIONS {
        int id PK
        int createdAt
        string kind
        string resourceId
        string operation
        string beforeJson
        string afterJson
    }
    PROJECTS |o..o{ CONTENT_REVISIONS : "historical property identity"
    CMS_SETTINGS |o..o{ CONTENT_REVISIONS : "historical site identity"
    PROJECTS }o..o{ MEDIA : "cover or gallery references"
    CMS_SETTINGS }o..o{ MEDIA : "hero reference"
    PROJECTS |o..o{ LEADS : "optional historical association"
```

This diagram shows logical associations, not database foreign-key constraints. Project and hero media keys may point to the built-in catalog instead of a media row. The local API validates uploaded references within write transactions and blocks deletion while references exist. Leads retain a project-title snapshot after project deletion, so the relationship is intentionally not an enforced foreign key. SEO text, cover alt description, project type, development stage and extended description are additional project columns; the diagram omits them for readability. Campaigns are links attached to project records, not a separate campaign table.

## API and implementation map

| Concern | Implementation |
| --- | --- |
| Mode and API client | api-client.js; server mode marker in backend/web.py |
| Application composition and models | app.js, project-model.js, site-model.js, lead-model.js, marketing-model.js |
| Presentation modules | motion-view.js (scroll/reveal), business-view.js (overview/campaigns), content-preview.js (unsaved preview), media-view.js (media selections and rendering), editor-state.js (dirty-state tracking) |
| Project CRUD, publication | backend/main.py; backend/models.py |
| Settings, tracking and leads | backend/content_routes.py; backend/content_models.py |
| Portable exports | portability-model.js (explicit JSON/CSV contract and read-only import comparison), portability-view.js (local downloads); browser-content-store.js (single-document static content persistence); app.js (authorized reads and confirmed replacement); backend/portability.py (local transactional import) |
| CSS source and generated bundle | styles/ ordered source sections; scripts/build_styles.py; root styles.css |
| Media validation and serving | backend/media.py |
| Transactions and migrations | backend/db.py |
| Session, CSRF and request bounds | backend/auth.py; backend/security.py |
| Script-free detail pages | backend/public_pages.py |
| Backup and packaging | scripts/backup_db.py; scripts/build_pages.py; scripts/build_release.py |
| Local startup and operational rehearsal | scripts/launch_local.py; scripts/verify_install.py |
| Conditional editing and recovery | backend/edit_guard.py; backend/revisions.py; backend/recovery.py |
| Regression and audit | tests/; .github/workflows/verify.yml |

## Transaction boundaries

Writes open a SQLite BEGIN IMMEDIATE transaction and commit or roll back atomically. Media assignment and deletion checks use the same write transaction as the modification. Selected public media and project/settings reads use a read snapshot where needed. Existing property and site writes also validate resource-specific content tokens inside the transaction. Bulk import and recovery check a reviewed state fingerprint. Content history is recorded in the same transaction as successful content changes.

Uploaded images are bounded, decoded and re-encoded as JPEG, then stored as SQLite BLOBs. Unused and draft-only images require admin access. Published references and the active hero are publicly served by controlled endpoints. The backup CLI uses SQLite's snapshot API, validates records and references, and refuses overwrite.

See [security review](CMS-06E3.md) for operational limits. This is a single-worker loopback application, not a multi-tenant deployment architecture.

Local editing uses resource-specific optimistic concurrency tokens (`backend/edit_guard.py`, `/api/admin/editor-state`). Existing project updates/deletes and site writes check the baseline inside `BEGIN IMMEDIATE`; browser cookie clients require the token, bearer compatibility is preserved. Content imports invalidate tokens for changed records without a schema migration.

Content revision history: `backend/revisions.py` and schema 7 `content_revisions` record before/after snapshots in the same write transaction as content mutations. Authenticated read endpoints paginate summaries and individual snapshots. Retention is 20 per resource / 500 global; no tracking or enquiry snapshots, no image byte duplication.

Revision recovery (`backend/recovery.py`, schema 7) previews one stored before/after snapshot, checks current content, media and slugs, and applies a confirmed restore in one write transaction with a new revision. It does not rewind unrelated resources or delete content.
