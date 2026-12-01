"""Package the browser-only demo; never publish the repository root."""
from pathlib import Path
import shutil
import argparse
import hashlib
import json

if __package__:
    from .build_styles import check as check_styles
else:
    from build_styles import check as check_styles

ROOT = Path(__file__).resolve().parents[1]
PHOTO_SOURCES = {
    "hero": "https://images.pexels.com/photos/20702842/pexels-photo-20702842/free-photo-of-photo-of-the-exterior-of-a-modern-house-with-a-swimming-pool.jpeg?auto=compress&dpr=1&h=750&w=1260",
    "canopy": "https://images.pexels.com/photos/8667699/pexels-photo-8667699.jpeg?auto=compress&dpr=1&h=750&w=1260",
    "meridian": "https://images.pexels.com/photos/7009248/pexels-photo-7009248.jpeg?auto=compress&w=1000",
    "studio": "https://images.pexels.com/photos/28405903/pexels-photo-28405903.jpeg?auto=compress&w=1000",
    "interior": "https://images.pexels.com/photos/26796815/pexels-photo-26796815/free-photo-of-interior-of-a-modern-living-room.jpeg?auto=compress&dpr=1&h=750&w=1260",
}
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
    "motion-view.js",
    "business-view.js",
    "content-preview.js",
    "media-view.js",
    "editor-state.js",
    "portability-model.js",
    "portability-view.js",
    "browser-content-store.js",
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
        for width in widths:
            name = f"{key}-{width}.webp"
            if manifest[name]["source"] != PHOTO_SOURCES[key]:
                raise ValueError("Photo source mismatch")
            if f'--stock-{key}:url("./photos/{name}")' not in css:
                raise ValueError("Missing responsive photo declaration")
    if "images.pexels.com" in css:
        raise ValueError("Remote photography reference remains")
    return css, assets


def build(destination: Path, photo_directory: Path | None = None):
    prepared = offline_photo_css(photo_directory or ROOT / "photos", check_styles().decode("utf-8"))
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
