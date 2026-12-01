"""Package the browser-only demo; never publish the repository root."""
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = (
    "index.html",
    "landing-demo.html",
    "styles.css",
    "marketing-model.js",
    "project-model.js",
    "site-model.js",
    "lead-model.js",
    "api-client.js",
    "app.js",
    "architecture-canopy.svg",
    "architecture-meridian.svg",
    "architecture-studio.svg",
)


def build(destination: Path):
    # Require a fresh destination, so stale/private files cannot leak into the artifact.
    destination.mkdir(parents=True, exist_ok=False)
    for name in ASSETS:
        shutil.copyfile(ROOT / name, destination / name)
    (destination / ".nojekyll").touch()
    if '<meta name="cms-mode" content="demo">' not in (destination / "index.html").read_text(encoding="utf-8"):
        raise RuntimeError("Static demo mode marker missing")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/build_pages.py NEW_OUTPUT_DIRECTORY")
    build(Path(sys.argv[1]))
