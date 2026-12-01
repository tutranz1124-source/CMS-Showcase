"""Local-only CMS API. No frontend or live tracking is served yet."""
from contextlib import asynccontextmanager
import hmac
import os
from pathlib import Path
import sqlite3
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .content_routes import content_router
from .db import FIELDS, available_slug, connection, initialize
from .models import Project, ProjectInput

DEFAULT_DB = Path(__file__).resolve().parent / "data" / "cms.sqlite3"


def create_app(db_path: Path | None = None, admin_token: str | None = None) -> FastAPI:
    path = Path(db_path or os.environ.get("CMS_DB_PATH", DEFAULT_DB))
    token = admin_token if admin_token is not None else os.environ.get("CMS_ADMIN_TOKEN", "")
    if len(token) < 32 or not token.isascii() or any(c.isspace() for c in token):
        raise RuntimeError("Set CMS_ADMIN_TOKEN to a randomly generated ASCII token (at least 32 characters).")

    @asynccontextmanager
    async def lifespan(_app):
        initialize(path)
        yield

    app = FastAPI(title="CMS Showcase API", version="0.4.1", lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"])
    bearer = HTTPBearer(auto_error=False)

    def require_admin(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if credentials is None or not hmac.compare_digest(credentials.credentials.encode("utf-8"), token.encode("ascii")):
            raise HTTPException(401, "Admin authentication required", headers={"WWW-Authenticate": "Bearer"})

    admin = [Depends(require_admin)]

    @app.get("/api/health")
    def health():
        with connection(path) as db:
            db.execute("SELECT 1 FROM projects LIMIT 1").fetchone()
        return {"status": "ok", "mode": "local-api"}

    @app.get("/api/projects", response_model=list[Project])
    def public_projects():
        with connection(path) as db:
            return [dict(row) for row in db.execute("SELECT * FROM projects WHERE status = 'published' ORDER BY rowid")]

    @app.get("/api/projects/{slug}", response_model=Project)
    def public_project(slug: str):
        with connection(path) as db:
            row = db.execute("SELECT * FROM projects WHERE slug = ? AND status = 'published'", (slug,)).fetchone()
            if row is None:
                raise HTTPException(404, "Project not found")
            return dict(row)

    @app.get("/api/admin/projects", response_model=list[Project], dependencies=admin)
    def admin_projects():
        with connection(path) as db:
            return [dict(row) for row in db.execute("SELECT * FROM projects ORDER BY rowid")]

    @app.post("/api/admin/projects", response_model=Project, status_code=201, dependencies=admin)
    def create_project(project: ProjectInput):
        try:
            with connection(path, write=True) as db:
                record = project.model_dump()
                record["slug"] = record["slug"] or available_slug(db, project.title)
                record["id"] = str(uuid4())
                db.execute("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?)", (record["id"], *(record[k] for k in FIELDS)))
                return record
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Project slug already exists") from None

    @app.put("/api/admin/projects/{project_id}", response_model=Project, dependencies=admin)
    def update_project(project_id: str, project: ProjectInput):
        try:
            with connection(path, write=True) as db:
                previous = db.execute("SELECT slug FROM projects WHERE id = ?", (project_id,)).fetchone()
                if previous is None:
                    raise HTTPException(404, "Project not found")
                record = project.model_dump()
                record["slug"] = record["slug"] or previous["slug"]
                record["id"] = project_id
                db.execute("UPDATE projects SET " + ", ".join(k + " = ?" for k in FIELDS) + " WHERE id = ?", (*(record[k] for k in FIELDS), project_id))
                return record
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Project slug already exists") from None

    @app.delete("/api/admin/projects/{project_id}", status_code=204, dependencies=admin)
    def delete_project(project_id: str):
        with connection(path, write=True) as db:
            result = db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
            if result.rowcount != 1:
                raise HTTPException(404, "Project not found")
        return Response(status_code=204)

    app.include_router(content_router(path, admin))
    return app
