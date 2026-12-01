"""Serve only the shared UI's explicitly allowed files."""
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from .public_pages import project_page, campaign_page

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FILES = frozenset({
    "styles.css", "marketing-model.js", "project-model.js", "site-model.js",
    "lead-model.js", "api-client.js", "app.js", "landing-demo.html",
    "motion-view.js", "business-view.js", "content-preview.js", "media-view.js", "editor-state.js", "portability-model.js", "portability-view.js", "browser-content-store.js",
    "architecture-canopy.svg", "architecture-meridian.svg", "architecture-studio.svg",
})


def web_router(path):
    router = APIRouter(include_in_schema=False)

    def local_html(filename):
        html = (ROOT / filename).read_text(encoding="utf-8")
        marker = '<meta name="cms-mode" content="demo">'
        if html.count(marker) != 1:
            raise RuntimeError("Missing frontend mode marker")
        return HTMLResponse(html.replace(marker, '<meta name="cms-mode" content="local">'), headers={"Cache-Control":"no-store"})

    @router.get("/")
    @router.get("/index.html")
    def index():
        return local_html("index.html")

    @router.get("/projects/{slug}")
    def project(slug: str, request: Request):
        return project_page(path, slug, request)

    @router.get("/campaigns/{slug}")
    def campaign(slug: str, request: Request):
        return campaign_page(path, slug, request)

    @router.get("/docs")
    def docs():
        # No third-party scripts run with access to local admin credentials.
        return HTMLResponse("""<!doctype html><html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Local API reference — CMS Showcase</title><link rel="stylesheet" href="/styles.css">
</head><body><main class="section"><h1>Local API reference</h1>
<p>Use the CMS interface or a local HTTP client. The OpenAPI schema describes every API operation.</p>
<p><a class="button" href="/openapi.json">Open API schema (JSON)</a></p>
<p>Admin requests require the configured bearer token or a valid session and CSRF protection.</p>
<p>Do not paste credentials into URLs or third-party tools.</p><a href="/">Back to website</a>
</main></body></html>""")

    @router.get("/{filename}")
    def asset(filename: str):
        if filename not in PUBLIC_FILES:
            raise HTTPException(404, "Not found")
        if filename == "landing-demo.html":
            return local_html(filename)
        return FileResponse(ROOT / filename, headers={"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"})

    return router
