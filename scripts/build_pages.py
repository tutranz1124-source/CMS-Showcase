"""Package the browser-only demo; never publish the repository root."""
from pathlib import Path
import shutil
import argparse
import hashlib
import json
import re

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


def offline_photo_css(photo_directory: Path, css: str):
    # Pure packaging validation: no download and no Pillow dependency for normal builds.
    keys = ("hero", "canopy", "meridian", "studio", "interior")
    widths = (640, 1280)
    manifest = json.loads((photo_directory / "manifest.json").read_text(encoding="utf-8"))
    expected = {f"{key}-{width}.webp" for key in keys for width in widths}
    if set(manifest) != expected:
        raise ValueError("Incomplete or unexpected photo manifest")
    assets = {}
    for name in sorted(expected):
        item = manifest[name]
        path = photo_directory / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 300 * 1024:
            raise ValueError("Invalid photo asset")
        data = path.read_bytes()
        if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
            raise ValueError("Invalid WebP signature")
        if len(data) != item["bytes"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
            raise ValueError("Photo checksum mismatch")
        assets[name] = data
    if sum(map(len, assets.values())) > 1500 * 1024:
        raise ValueError("Photo budget exceeded")
    for key in keys:
        pattern = r'(--stock-' + key + r':)url\("([^"]+)"\)'
        match = re.search(pattern, css)
        if not match or any(manifest[f"{key}-{width}.webp"]["source"] != match.group(2) for width in widths):
            raise ValueError("Photo source mismatch")
        css, count = re.subn(pattern, lambda m: m.group(1) + f'url("./photos/{key}-1280.webp")', css)
        if count != 1:
            raise ValueError("Unexpected photo declaration count")
    css += '\n@media(max-width:680px){html:has(meta[name="cms-mode"][content="demo"]){' + "".join(
        f'--stock-{key}:url("./photos/{key}-640.webp");' for key in keys) + '}}\n'
    if "images.pexels.com" in css:
        raise ValueError("Remote photography reference remains")
    return css, assets


def build(destination: Path, photo_directory: Path | None = None):
    prepared = None
    if photo_directory is not None:
        prepared = offline_photo_css(photo_directory, (ROOT / "styles.css").read_text(encoding="utf-8"))
    # Require a fresh destination, so stale/private files cannot leak into the artifact.
    destination.mkdir(parents=True, exist_ok=False)
    for name in ASSETS:
        shutil.copyfile(ROOT / name, destination / name)
    if prepared:
        css, assets = prepared
        (destination / "styles.css").write_text(css, encoding="utf-8")
        folder = destination / "photos"
        folder.mkdir()
        for name, data in assets.items():
            (folder / name).write_bytes(data)
    (destination / ".nojekyll").touch()
    if '<meta name="cms-mode" content="demo">' not in (destination / "index.html").read_text(encoding="utf-8"):
        raise RuntimeError("Static demo mode marker missing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--photos", type=Path, help="Verified prepared WebP directory")
    args = parser.parse_args()
    build(args.destination, args.photos)
