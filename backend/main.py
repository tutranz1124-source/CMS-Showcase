"""Local-only CMS API and shared frontend. No live tracking."""
from contextlib import asynccontextmanager
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .auth import build_auth
from .content_routes import content_router, read_settings
from .content_models import SiteSettings
from .edit_guard import edit_token, require_current
from .revisions import record_revision, revision_router
from .recovery import recovery_router
from .portability import portability_router
from .db import FIELDS, available_slug, connection, initialize, project_record, project_values
from .models import Project, ProjectInput
from .media import ensure_media_exists, media_router
from .web import web_router
from .security import BoundedJsonWrites, reject_browser_write, harden_response

DEFAULT_DB = Path(__file__).resolve().parent / "data" / "cms.sqlite3"


def create_app(db_path: Path | None = None, admin_token: str | None = None) -> FastAPI:
    path = Path(db_path or os.environ.get("CMS_DB_PATH", DEFAULT_DB))
    token = admin_token if admin_token is not None else os.environ.get("CMS_ADMIN_TOKEN", "")
    if not 32 <= len(token) <= 512 or any(not 33 <= ord(c) <= 126 for c in token):
        raise RuntimeError("Set CMS_ADMIN_TOKEN to a randomly generated ASCII token (at least 32 characters).")

    @asynccontextmanager
    async def lifespan(_app):
        initialize(path)
        yield

    app = FastAPI(title="CMS Showcase API", version="0.5.0", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(BoundedJsonWrites)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"])
    auth_router, require_admin = build_auth(token)
    app.include_router(auth_router)

    @app.middleware("http")
    async def browser_security(request: Request, call_next):
        rejection = reject_browser_write(request)
        response = rejection if rejection is not None else await call_next(request)
        return harden_response(request, response)

    admin = [Depends(require_admin)]

    @app.get("/api/health")
    def health():
        with connection(path) as db:
            db.execute("SELECT 1 FROM projects LIMIT 1").fetchone()
        return {"status": "ok", "mode": "local-api"}

    @app.get("/api/projects", response_model=list[Project])
    def public_projects():
        with connection(path) as db:
            return [project_record(row) for row in db.execute("SELECT * FROM projects WHERE status = 'published' ORDER BY rowid")]

    @app.get("/api/projects/{slug}", response_model=Project)
    def public_project(slug: str):
        with connection(path) as db:
            row = db.execute("SELECT * FROM projects WHERE slug = ? AND status = 'published'", (slug,)).fetchone()
            if row is None:
                raise HTTPException(404, "Project not found")
            return project_record(row)

    @app.get("/api/admin/projects", response_model=list[Project], dependencies=admin)
    def admin_projects():
        with connection(path) as db:
            return [project_record(row) for row in db.execute("SELECT * FROM projects ORDER BY rowid")]

    @app.get("/api/admin/editor-state", dependencies=admin)
    def editor_state():
        with connection(path) as db:
            db.execute("BEGIN")
            projects = [project_record(row) for row in db.execute("SELECT * FROM projects ORDER BY rowid")]
            site = read_settings(db, "site", SiteSettings).model_dump()
            return {"projects": projects, "site": site,
                    "projectTokens": {p["id"]: edit_token("project:" + p["id"], p) for p in projects},
                    "siteToken": edit_token("site", site)}

    @app.post("/api/admin/projects", response_model=Project, status_code=201, dependencies=admin)
    def create_project(project: ProjectInput):
        try:
            with connection(path, write=True) as db:
                ensure_media_exists(db, project.coverImage)
                for key in project.gallery:
                    ensure_media_exists(db, key)
                record = project.model_dump()
                record["slug"] = record["slug"] or available_slug(db, project.title)
                record["id"] = str(uuid4())
                db.execute("INSERT INTO projects (id, " + ", ".join(FIELDS) + ") VALUES (" + ",".join("?" for _ in range(len(FIELDS)+1)) + ")", (record["id"], *project_values(record)))
                record_revision(db, "project", record["id"], "create", None, record)
                return record
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Project slug already exists") from None

    @app.put("/api/admin/projects/{project_id}", response_model=Project, dependencies=admin)
    def update_project(project_id: str, project: ProjectInput, request: Request):
        try:
            with connection(path, write=True) as db:
                previous = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
                if previous is None:
                    raise HTTPException(404, "Project not found")
                require_current(request, "project:" + project_id, project_record(previous))
                ensure_media_exists(db, project.coverImage)
                for key in project.gallery:
                    ensure_media_exists(db, key)
                record = project.model_dump()
                record["slug"] = record["slug"] or previous["slug"]
                record["id"] = project_id
                db.execute("UPDATE projects SET " + ", ".join(k + " = ?" for k in FIELDS) + " WHERE id = ?", (*project_values(record), project_id))
                record_revision(db, "project", project_id, "update", project_record(previous), record)
                return record
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Project slug already exists") from None

    @app.delete("/api/admin/projects/{project_id}", status_code=204, dependencies=admin)
    def delete_project(project_id: str, request: Request):
        with connection(path, write=True) as db:
            previous = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            if previous is None:
                raise HTTPException(404, "Project not found")
            require_current(request, "project:" + project_id, project_record(previous))
            result = db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            if result.rowcount != 1:
                raise HTTPException(404, "Project not found")
            record_revision(db, "project", project_id, "delete", project_record(previous), None)
        return Response(status_code=204)

    app.include_router(media_router(path, admin))
    app.include_router(content_router(path, admin))
    app.include_router(portability_router(path, admin))
    app.include_router(revision_router(path, admin))
    app.include_router(recovery_router(path, admin))
    app.include_router(web_router(path))
    return app
