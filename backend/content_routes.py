"""Settings and lead routes share the existing database and admin guard."""
import json
from time import time_ns
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request, Response

from .content_models import Lead, LeadInput, LeadUpdate, SiteSettings, TrackingSettings
from .db import connection
from .edit_guard import require_current
from .revisions import record_revision
from .media import ensure_media_exists

LEAD_LIMIT = 500


def read_settings(db, key, model):
    row = db.execute("SELECT value FROM cms_settings WHERE key = ?", (key,)).fetchone()
    return model.model_validate_json(row["value"]) if row else model()


def write_settings(db, key, model):
    db.execute(
        "INSERT INTO cms_settings(key,value) VALUES (?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, model.model_dump_json()),
    )


def lead_record(row):
    record = dict(row)
    record["attribution"] = json.loads(record["attribution"])
    return record


def content_router(path, admin):
    router = APIRouter()

    @router.get("/api/settings", response_model=SiteSettings)
    def public_settings():
        with connection(path) as db:
            return read_settings(db, "site", SiteSettings)

    @router.put("/api/admin/settings", response_model=SiteSettings, dependencies=admin)
    def update_settings(settings: SiteSettings, request: Request):
        with connection(path, write=True) as db:
            previous = read_settings(db, "site", SiteSettings).model_dump()
            require_current(request, "site", previous)
            ensure_media_exists(db, settings.heroImage)
            write_settings(db, "site", settings)
            record_revision(db, "site", "site", "update", previous, settings.model_dump())
        return settings

    @router.get("/api/admin/tracking", response_model=TrackingSettings, dependencies=admin)
    def get_tracking():
        with connection(path) as db:
            return read_settings(db, "tracking", TrackingSettings)

    @router.put("/api/admin/tracking", response_model=TrackingSettings, dependencies=admin)
    def update_tracking(settings: TrackingSettings):
        with connection(path, write=True) as db:
            write_settings(db, "tracking", settings)
        return settings

    @router.post("/api/leads", status_code=201)
    def create_lead(payload: LeadInput):
        # Public intake accepts only synthetic enquiry fields, never contact data.
        with connection(path, write=True) as db:
            project_title = ""
            if payload.projectId:
                project = db.execute(
                    "SELECT title FROM projects WHERE id = ? AND status = 'published'",
                    (payload.projectId,),
                ).fetchone()
                if project is None:
                    raise HTTPException(404, "Project not available")
                project_title = project["title"]
            if db.execute("SELECT COUNT(*) FROM leads").fetchone()[0] >= LEAD_LIMIT:
                raise HTTPException(409, "Demo lead limit reached")
            lead_id = str(uuid4())
            db.execute(
                """INSERT INTO leads
                (id,createdAt,projectId,projectTitle,topic,source,status,note,attribution)
                VALUES (?,?,?,?,?,?,?,?,?)""",
                (lead_id, time_ns() // 1_000_000, payload.projectId, project_title,
                 payload.topic, payload.source, "new", "",
                 payload.attribution.model_dump_json(exclude_defaults=True)),
            )
        return {"id": lead_id, "status": "new"}

    @router.get("/api/admin/leads", response_model=list[Lead], dependencies=admin)
    def list_leads():
        with connection(path) as db:
            return [lead_record(row) for row in db.execute("SELECT * FROM leads ORDER BY createdAt DESC, rowid DESC")]

    @router.put("/api/admin/leads/{lead_id}", response_model=Lead, dependencies=admin)
    def update_lead(lead_id: str, payload: LeadUpdate):
        with connection(path, write=True) as db:
            result = db.execute("UPDATE leads SET status = ?, note = ? WHERE id = ?", (payload.status, payload.note, lead_id))
            if result.rowcount != 1:
                raise HTTPException(404, "Lead not found")
            return lead_record(db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone())

    @router.delete("/api/admin/leads", status_code=204, dependencies=admin)
    def clear_leads():
        with connection(path, write=True) as db:
            db.execute("DELETE FROM leads")
        return Response(status_code=204)

    return router
