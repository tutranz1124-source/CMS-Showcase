"""Restore one historical snapshot after an explicit, current-state review."""
import hmac
import sqlite3
from typing import Literal

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field

from .content_models import SiteSettings
from .content_routes import read_settings, write_settings
from .db import FIELDS, connection, project_record, project_values
from .edit_guard import edit_token
from .media import is_upload
from .models import Project
from .revisions import record_revision, validate_revision

Side = Literal["before", "after"]


class RestoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    side: Side
    review: str = Field(pattern=r'^"[0-9a-f]{64}"$', min_length=66, max_length=66)
    confirmation: Literal["restore-snapshot"]


def plan(db, revision_id, side):
    row = db.execute("SELECT * FROM content_revisions WHERE id=?", (revision_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Revision is no longer available")
    try:
        revision = validate_revision(row)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        raise HTTPException(422, "Historical snapshot is invalid") from None
    kind, key = revision["kind"], revision["resourceId"]
    target = revision[side]
    if target is None:
        raise HTTPException(422, "Choose a non-empty historical snapshot")
    if kind == "project":
        target = Project.model_validate(target).model_dump()
        if not target["slug"]:
            raise HTTPException(422, "Historical property slug is invalid")
        record = db.execute("SELECT * FROM projects WHERE id=?", (key,)).fetchone()
        current = project_record(record) if record else None
        references = [target["coverImage"], *target["gallery"]]
        slug_conflict = bool(db.execute("SELECT 1 FROM projects WHERE slug=? AND id<>?", (target["slug"], key)).fetchone())
    else:
        target = SiteSettings.model_validate(target).model_dump()
        current = read_settings(db, "site", SiteSettings).model_dump()
        references = [target["heroImage"]]
        slug_conflict = False
    available = {row[0] for row in db.execute("SELECT id FROM media")}
    missing = sorted({key for key in references if is_upload(key)} - available)
    fields = sorted(key for key in target if (current or {}).get(key) != target[key])
    review = edit_token(f"restore:{revision_id}:{side}", {"kind":kind,"resourceId":key,"current":current,"target":target})
    return {"kind":kind,"resourceId":key,"current":current,"target":target,
            "changedFields":fields,"missingMedia":missing,"slugConflict":slug_conflict,
            "recreate":current is None,"review":review,"unchanged":current == target}


def recovery_router(path, admin):
    router = APIRouter(prefix="/api/admin/revisions", dependencies=admin)

    @router.get("/{revision_id}/restore-preview")
    def preview(side: Side, revision_id: int = Path(gt=0, le=9223372036854775807)):
        with connection(path) as db:
            db.execute("BEGIN")
            return plan(db, revision_id, side)

    @router.put("/{revision_id}/restore")
    def restore(payload: RestoreRequest, revision_id: int = Path(gt=0, le=9223372036854775807)):
        try:
            with connection(path, write=True) as db:
                result = plan(db, revision_id, payload.side)
                if not hmac.compare_digest(result["review"], payload.review):
                    raise HTTPException(409, "Content changed since recovery preview. Review again.")
                if result["missingMedia"] or result["slugConflict"]:
                    raise HTTPException(409, "Historical media or slug conflict blocks recovery")
                if result["unchanged"]:
                    raise HTTPException(409, "Content already matches this snapshot")
                kind, key, target = result["kind"], result["resourceId"], result["target"]
                if kind == "site":
                    write_settings(db, "site", SiteSettings.model_validate(target))
                elif result["recreate"]:
                    columns = "id, " + ", ".join(FIELDS)
                    placeholders = ",".join("?" for _ in range(len(FIELDS)+1))
                    db.execute(f"INSERT INTO projects ({columns}) VALUES ({placeholders})", (key, *project_values(target)))
                else:
                    db.execute("UPDATE projects SET " + ", ".join(k + " = ?" for k in FIELDS) + " WHERE id=?", (*project_values(target), key))
                record_revision(db, kind, key, "restore", result["current"], target)
                return {"restored":key,"kind":kind,"recreated":result["recreate"]}
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Recovery rejected; no changes saved") from None

    return router
