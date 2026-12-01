"""Authoritative local content replacement; no media or enquiry mutation."""
import hashlib
import hmac
import json
import re
import sqlite3

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from .content_models import SiteSettings
from .content_routes import read_settings, write_settings
from .db import FIELDS, connection, project_record, project_values
from .media import is_upload
from .models import Project
from .revisions import record_revision

MAX_PROJECTS = 250
FORMAT = "form-field.content"
CONFIRMATION = "replace-content"


def invalid():
    return HTTPException(422, "Invalid or unsupported content package")


def exact(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise invalid()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


async def read_json(request):
    # BoundedJsonWrites enforces the route-specific byte cap before this parser.
    try:
        return json.loads((await request.body()).decode("utf-8"), object_pairs_hook=unique_object)
    except (ValueError, UnicodeError, RecursionError):
        raise HTTPException(400, "Invalid JSON request") from None


def package(projects, site):
    refs = {key for key in [site["heroImage"], *(
        key for p in projects for key in (p["coverImage"], *p["gallery"])
    )] if is_upload(key)}
    return {"format": FORMAT, "version": 1, "projects": projects, "site": site,
            "requiredMedia": sorted(refs)}


def validate(value):
    exact(value, ("format", "version", "projects", "site", "requiredMedia"))
    if value["format"] != FORMAT or type(value["version"]) is not int or value["version"] != 1:
        raise invalid()
    if not isinstance(value["projects"], list) or len(value["projects"]) > MAX_PROJECTS:
        raise invalid()
    try:
        # Enforce full fields before Pydantic can substitute defaults.
        exact(value["site"], SiteSettings.model_fields)
        site = SiteSettings.model_validate(value["site"]).model_dump()
        projects = []
        ids, slugs = set(), set()
        for raw in value["projects"]:
            exact(raw, Project.model_fields)
            if not isinstance(raw["id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", raw["id"]):
                raise invalid()
            if not isinstance(raw["slug"], str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", raw["slug"]):
                raise invalid()
            item = Project.model_validate(raw).model_dump()
            if item["id"] in ids or item["slug"] in slugs:
                raise invalid()
            ids.add(item["id"])
            slugs.add(item["slug"])
            projects.append(item)
        result = package(projects, site)
        refs = value["requiredMedia"]
        if not isinstance(refs, list) or any(not isinstance(key, str) for key in refs) or sorted(refs) != result["requiredMedia"]:
            raise invalid()
        canonical(result)  # reject non-encodable Unicode
        return result
    except (ValidationError, UnicodeError, ValueError, RecursionError):
        raise invalid() from None


def snapshot(db):
    projects = [project_record(row) for row in db.execute("SELECT * FROM projects ORDER BY rowid")]
    if len(projects) > MAX_PROJECTS:
        raise HTTPException(409, "Current inventory exceeds the import review limit")
    site = read_settings(db, "site", SiteSettings).model_dump()
    return package(projects, site)


def comparison(db, candidate, current):
    previous = {p["id"]: p for p in current["projects"]}
    incoming = {p["id"]: p for p in candidate["projects"]}
    counts = dict(added=0, changed=0, removed=0, unchanged=0)
    changes = []
    for item in candidate["projects"]:
        before = previous.get(item["id"])
        fields = [key for key in FIELDS if before[key] != item[key]] if before else []
        kind = "added" if before is None else "changed" if fields else "unchanged"
        counts[kind] += 1
        if kind != "unchanged":
            changes.append(dict(kind=kind, id=item["id"], title=item["title"], fields=fields))
    for item in current["projects"]:
        if item["id"] not in incoming:
            counts["removed"] += 1
            changes.append(dict(kind="removed", id=item["id"], title=item["title"], fields=[]))
    media = {row[0] for row in db.execute("SELECT id FROM media")}
    missing = sorted(set(candidate["requiredMedia"]) - media)
    return {
        "counts": counts, "changes": changes,
        "siteFields": [key for key in candidate["site"] if candidate["site"][key] != current["site"][key]],
        "missingMedia": missing,
        "orderChanged": list(previous) != list(incoming),
        "published": sum(p["status"] == "published" for p in candidate["projects"]),
        "review": hashlib.sha256(canonical({"current": current, "candidate": candidate})).hexdigest(),
    }


def preview(path, candidate):
    with connection(path) as db:
        db.execute("BEGIN")
        return comparison(db, candidate, snapshot(db))


def apply(path, candidate, review):
    try:
        with connection(path, write=True) as db:
            current = snapshot(db)
            result = comparison(db, candidate, current)
            if not hmac.compare_digest(result["review"], review):
                raise HTTPException(409, "Content changed since preview. Review again.")
            if result["missingMedia"]:
                raise HTTPException(409, "Required uploaded images are missing. Review again.")
            # Replace the ordered property set atomically. Slug swaps are safe,
            # and existing enquiries retain their stored historical associations.
            db.execute("DELETE FROM projects")
            columns = "id, " + ", ".join(FIELDS)
            placeholders = ",".join("?" for _ in range(len(FIELDS) + 1))
            db.executemany(f"INSERT INTO projects ({columns}) VALUES ({placeholders})",
                           [(p["id"], *project_values(p)) for p in candidate["projects"]])
            write_settings(db, "site", SiteSettings.model_validate(candidate["site"]))
            previous = {p["id"]: p for p in current["projects"]}
            incoming = {p["id"]: p for p in candidate["projects"]}
            for key in dict.fromkeys([*previous, *incoming]):
                record_revision(db, "project", key, "import", previous.get(key), incoming.get(key))
            record_revision(db, "site", "site", "import", current["site"], candidate["site"])
            return {"projects": len(candidate["projects"]), "published": result["published"]}
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Content replacement rejected; no changes saved") from None


def portability_router(path, admin):
    router = APIRouter(prefix="/api/admin/content-import", dependencies=admin)

    @router.post("/preview")
    async def preview_route(request: Request):
        candidate = validate(await read_json(request))
        return await run_in_threadpool(preview, path, candidate)

    @router.put("/apply")
    async def apply_route(request: Request):
        raw = await read_json(request)
        exact(raw, ("package", "review", "confirmation"))
        if raw["confirmation"] != CONFIRMATION or not isinstance(raw["review"], str) or not re.fullmatch(r"[0-9a-f]{64}", raw["review"]):
            raise invalid()
        candidate = validate(raw["package"])
        return await run_in_threadpool(apply, path, candidate, raw["review"])

    return router
