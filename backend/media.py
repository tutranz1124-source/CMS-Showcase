"""Authenticated, bounded image ingestion and reference-aware SQLite storage."""
from io import BytesIO
import re
from uuid import uuid4
import warnings

from fastapi import APIRouter, HTTPException, Query, Request, Response
from PIL import Image, ImageOps, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from .content_models import SiteSettings
from .db import connection

MAX_INPUT = 5 * 1024 * 1024
MAX_OUTPUT = 2 * 1024 * 1024
MAX_TOTAL = 40 * 1024 * 1024
MAX_COUNT = 40
MAX_PIXELS = 16_000_000
MAX_EDGE = 1800


def is_upload(key):
    return bool(re.fullmatch(r"upload-[0-9a-f]{32}", key))


def ensure_media_exists(db, key):
    if is_upload(key) and not db.execute("SELECT 1 FROM media WHERE id=?", (key,)).fetchone():
        raise HTTPException(422, "Selected image no longer exists")


def hero_key(db):
    row = db.execute("SELECT value FROM cms_settings WHERE key='site'").fetchone()
    return SiteSettings.model_validate_json(row["value"]).heroImage if row else "hero"


def usage(db, key):
    count = db.execute(
        "SELECT COUNT(*) FROM projects WHERE coverImage=? OR EXISTS "
        "(SELECT 1 FROM json_each(projects.gallery) WHERE value=?)", (key, key)
    ).fetchone()[0]
    return count + int(hero_key(db) == key)


def optimize(raw):
    # Decode only a small allowlist; never serve original bytes or metadata.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
                    raise ValueError("Dimensions or animation")
                image.load()
                oriented = ImageOps.exif_transpose(image)
                oriented.thumbnail((MAX_EDGE, MAX_EDGE), Image.Resampling.LANCZOS)
                rgba = oriented.convert("RGBA")
                clean = Image.new("RGB", rgba.size, "#f7f3eb")
                clean.paste(rgba, mask=rgba.getchannel("A"))
                out = BytesIO()
                clean.save(out, format="JPEG", quality=85, optimize=True)
                data = out.getvalue()
                if len(data) > MAX_OUTPUT:
                    raise ValueError("Optimized image too large")
                return data, clean.width, clean.height
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise HTTPException(422, "Use a valid, single-frame JPEG, PNG or WebP image within the size limits") from None


def media_router(path, admin):
    router = APIRouter()

    @router.get("/api/admin/media", dependencies=admin)
    def list_media():
        with connection(path) as db:
            # The inventory and reference counts must describe one read snapshot.
            db.execute("BEGIN")
            return [{**dict(row), "usage": usage(db, row["id"])} for row in
                    db.execute("SELECT id,name,width,height,length(data) AS bytes FROM media ORDER BY rowid")]

    @router.post("/api/admin/media", dependencies=admin, status_code=201)
    async def upload(request: Request, name: str = Query("Uploaded image", max_length=80)):
        if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/octet-stream":
            raise HTTPException(415, "Raw image bytes required")
        raw = bytearray()
        async for chunk in request.stream():
            if len(raw) + len(chunk) > MAX_INPUT:
                raise HTTPException(413, "Image exceeds 5 MiB")
            raw.extend(chunk)
        if not raw:
            raise HTTPException(422, "Empty image")
        data, width, height = await run_in_threadpool(optimize, bytes(raw))
        key = "upload-" + uuid4().hex
        label = "".join(c for c in name if c.isprintable()).strip() or "Uploaded image"
        with connection(path, write=True) as db:
            count, total = db.execute("SELECT COUNT(*), COALESCE(SUM(length(data)),0) FROM media").fetchone()
            if count >= MAX_COUNT or total + len(data) > MAX_TOTAL:
                raise HTTPException(409, "Media library storage limit reached")
            db.execute("INSERT INTO media VALUES (?,?,?,?,?)", (key, label, width, height, data))
        return {"id": key, "name": label, "width": width, "height": height, "bytes": len(data), "usage": 0}

    def image_response(db, key):
        row = db.execute("SELECT data FROM media WHERE id=?", (key,)).fetchone()
        if not row:
            raise HTTPException(404, "Image not found")
        return Response(row["data"], media_type="image/jpeg")

    @router.get("/api/admin/media/{key}", dependencies=admin)
    def private_image(key: str):
        with connection(path) as db:
            return image_response(db, key)

    @router.get("/api/media/{key}")
    def public_image(key: str):
        with connection(path) as db:
            # One read snapshot for visibility and bytes.
            db.execute("BEGIN")
            if hero_key(db) != key and not db.execute(
                "SELECT 1 FROM projects WHERE status='published' AND (coverImage=? OR EXISTS "
                "(SELECT 1 FROM json_each(projects.gallery) WHERE value=?))", (key, key)
            ).fetchone():
                raise HTTPException(404, "Image not found")
            return image_response(db, key)

    @router.delete("/api/admin/media/{key}", dependencies=admin, status_code=204)
    def delete_image(key: str):
        with connection(path, write=True) as db:
            if usage(db, key):
                raise HTTPException(409, "Image is in use by website content or a property")
            if db.execute("DELETE FROM media WHERE id=?", (key,)).rowcount != 1:
                raise HTTPException(404, "Image not found")
        return Response(status_code=204)

    return router
