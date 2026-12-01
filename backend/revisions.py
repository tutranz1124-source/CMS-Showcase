"""Bounded content history recorded within the caller's write transaction."""
import json
from time import time_ns

from fastapi import APIRouter, HTTPException, Query

from .content_models import SiteSettings
from .db import connection
from .models import Project

REVISION_LIMIT = 500
RESOURCE_LIMIT = 20
PAGE_LIMIT = 50


def encode_snapshot(value):
    return None if value is None else json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def record_revision(db, kind, resource_id, operation, before, after):
    if before == after:
        return
    db.execute(
        """INSERT INTO content_revisions(createdAt,kind,resourceId,operation,beforeJson,afterJson)
           VALUES (?,?,?,?,?,?)""",
        (time_ns() // 1_000_000, kind, resource_id, operation, encode_snapshot(before), encode_snapshot(after)),
    )
    db.execute(
        """DELETE FROM content_revisions WHERE kind=? AND resourceId=? AND id NOT IN
           (SELECT id FROM content_revisions WHERE kind=? AND resourceId=? ORDER BY id DESC LIMIT ?)""",
        (kind, resource_id, kind, resource_id, RESOURCE_LIMIT),
    )
    db.execute(
        """DELETE FROM content_revisions WHERE id NOT IN
           (SELECT id FROM content_revisions ORDER BY id DESC LIMIT ?)""",
        (REVISION_LIMIT,),
    )


def decode_revision(row):
    result = {key: row[key] for key in ("id", "createdAt", "kind", "resourceId", "operation")}
    for source, target in (("beforeJson", "before"), ("afterJson", "after")):
        result[target] = json.loads(row[source]) if row[source] is not None else None
    return result


def validate_revision(row):
    revision = decode_revision(row)
    kind, resource_id = revision["kind"], revision["resourceId"]
    if kind not in ("project", "site") or not resource_id or (kind == "site" and resource_id != "site"):
        raise ValueError("Invalid historical resource")
    if revision["operation"] not in ("create", "update", "delete", "import", "restore"):
        raise ValueError("Invalid historical operation")
    before, after = revision["before"], revision["after"]
    if before == after or (kind == "site" and (before is None or after is None)):
        raise ValueError("Invalid historical snapshots")
    if revision["operation"] == "create" and (before is not None or after is None):
        raise ValueError("Invalid historical creation")
    if revision["operation"] == "delete" and (before is None or after is not None):
        raise ValueError("Invalid historical deletion")
    if revision["operation"] == "update" and (before is None or after is None):
        raise ValueError("Invalid historical update")
    if revision["operation"] == "restore" and after is None:
        raise ValueError("Invalid historical restoration")
    model = Project if kind == "project" else SiteSettings
    for value in (before, after):
        if value is None:
            continue
        if not isinstance(value, dict) or set(value) != set(model.model_fields):
            raise ValueError("Incomplete historical snapshot")
        parsed = model.model_validate(value)
        if kind == "project" and parsed.id != resource_id:
            raise ValueError("Historical identity mismatch")
    return revision


def revision_router(path, admin):
    router = APIRouter(prefix="/api/admin/revisions", dependencies=admin)

    @router.get("")
    def list_revisions(before: int | None = Query(default=None, gt=0, le=9223372036854775807)):
        with connection(path) as db:
            rows = db.execute(
                """SELECT * FROM content_revisions
                   WHERE (? IS NULL OR id < ?) ORDER BY id DESC LIMIT ?""",
                (before, before, PAGE_LIMIT + 1),
            ).fetchall()
            items = []
            for row in rows[:PAGE_LIMIT]:
                revision = decode_revision(row)
                previous, current = revision.pop("before"), revision.pop("after")
                resource = current if current is not None else previous
                revision["label"] = resource["title"] if revision["kind"] == "project" else "Website settings"
                revision["changedFields"] = sorted(
                    key for key in set(previous or {}) | set(current or {})
                    if (previous or {}).get(key) != (current or {}).get(key)
                )
                items.append(revision)
            return {"items": items, "nextBefore": items[-1]["id"] if len(rows) > PAGE_LIMIT else None}

    @router.get("/{revision_id}")
    def get_revision(revision_id: int):
        if not 0 < revision_id <= 9223372036854775807:
            raise HTTPException(404, "Revision not available")
        with connection(path) as db:
            row = db.execute("SELECT * FROM content_revisions WHERE id=?", (revision_id,)).fetchone()
            if row is None:
                raise HTTPException(404, "Revision not available")
            return decode_revision(row)

    return router
