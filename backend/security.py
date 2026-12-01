"""Browser security boundary for the loopback CMS, not an internet-facing WAF."""
from fastapi import Request
from starlette.datastructures import Headers
from fastapi.responses import JSONResponse

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
UI_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "connect-src 'self'; img-src 'self' data:; base-uri 'none'; "
    "frame-ancestors 'none'; form-action 'self'; object-src 'none'"
)


def reject_browser_write(request: Request):
    if not request.url.path.startswith("/api/") or request.method in SAFE_METHODS:
        return None
    origin = request.headers.get("origin")
    expected = f"{request.url.scheme}://{request.url.netloc}"
    if ((origin is not None and origin != expected)
            or request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}):
        return JSONResponse({"detail": "Cross-origin writes are not allowed"}, status_code=403)
    # A cross-origin no-CORS request can have no Content-Type at all.
    # Reject non-JSON public intake before FastAPI attempts body parsing.
    if request.url.path == "/api/leads" and request.method == "POST":
        media = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if media != "application/json":
            return JSONResponse({"detail": "JSON required"}, status_code=415)
    return None


def harden_response(request: Request, response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if response.headers.get("content-type", "").startswith("text/html"):
        # Keep the more restrictive policy on script-free project/campaign pages.
        if "Content-Security-Policy" not in response.headers:
            response.headers["Content-Security-Policy"] = UI_CSP
        response.headers["Cache-Control"] = "no-store"
    return response


MAX_JSON_BODY = 64 * 1024
MAX_IMPORT_BODY = 2 * 1024 * 1024 + 4096
IMPORT_PATHS = frozenset({"/api/admin/content-import/preview", "/api/admin/content-import/apply"})


class BoundedJsonWrites:
    """Bound JSON bodies before framework parsing; streaming upload/login stay separate."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        path = scope.get("path", "")
        method = scope.get("method", "")
        bounded = (
            scope["type"] == "http"
            and method in {"POST", "PUT"}
            and (path == "/api/leads" or path.startswith("/api/admin/"))
            and path != "/api/admin/media"
        )
        if not bounded:
            await self.app(scope, receive, send)
            return

        limit = MAX_IMPORT_BODY if path in IMPORT_PATHS else MAX_JSON_BODY
        headers = Headers(scope=scope)
        content_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            await JSONResponse({"detail": "JSON required"}, status_code=415)(scope, receive, send)
            return
        # Content-Length is only an early rejection; actual bytes are counted too.
        declared = headers.get("content-length")
        if declared is not None:
            try:
                size = int(declared)
                if size < 0:
                    raise ValueError
            except ValueError:
                await JSONResponse({"detail": "Invalid content length"}, status_code=400)(scope, receive, send)
                return
            if size > limit:
                await JSONResponse({"detail": "JSON request too large"}, status_code=413)(scope, receive, send)
                return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > limit:
                await JSONResponse({"detail": "JSON request too large"}, status_code=413)(scope, receive, send)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break

        sent = False

        async def replay():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
