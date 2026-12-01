"""Serve only the shared UI's explicitly allowed files."""
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

ROOT = Path(__file__).resolve().parent.parent
PUBLIC_FILES = frozenset({
    "styles.css", "marketing-model.js", "project-model.js", "site-model.js",
    "lead-model.js", "api-client.js", "app.js", "landing-demo.html",
})


def web_router():
    router = APIRouter(include_in_schema=False)

    @router.get("/")
    @router.get("/index.html")
    def index():
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        marker = '<meta name="cms-mode" content="demo">'
        if html.count(marker) != 1:
            raise RuntimeError("Missing frontend mode marker")
        return HTMLResponse(html.replace(marker, '<meta name="cms-mode" content="local">'), headers={"Cache-Control":"no-store"})

    @router.get("/{filename}")
    def asset(filename: str):
        if filename not in PUBLIC_FILES:
            raise HTTPException(404, "Not found")
        return FileResponse(ROOT / filename, headers={"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"})

    return router
