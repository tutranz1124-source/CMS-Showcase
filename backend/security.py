"""Browser security boundary for the loopback CMS, not an internet-facing WAF."""
from fastapi import Request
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
