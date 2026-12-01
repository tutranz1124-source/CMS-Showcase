"""Prepare bounded WebP derivatives of the existing licensed website imagery.

Only known Pexels URLs are fetched. No API key, runtime network dependency or
automatic repository write. Output is a fresh directory of website assets.
"""
import argparse
from io import BytesIO
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit

from PIL import Image, ImageOps

SOURCES = {
    "hero": "https://images.pexels.com/photos/20702842/pexels-photo-20702842/free-photo-of-photo-of-the-exterior-of-a-modern-house-with-a-swimming-pool.jpeg?auto=compress&dpr=1&h=750&w=1260",
    "canopy": "https://images.pexels.com/photos/8667699/pexels-photo-8667699.jpeg?auto=compress&dpr=1&h=750&w=1260",
    "meridian": "https://images.pexels.com/photos/7009248/pexels-photo-7009248.jpeg?auto=compress&w=1000",
    "studio": "https://images.pexels.com/photos/28405903/pexels-photo-28405903.jpeg?auto=compress&w=1000",
    "interior": "https://images.pexels.com/photos/26796815/pexels-photo-26796815/free-photo-of-interior-of-a-modern-living-room.jpeg?auto=compress&dpr=1&h=750&w=1260",
}
WIDTHS = (640, 1280)
MAX_DOWNLOAD = 8 * 1024 * 1024
MAX_PIXELS = 20_000_000
MAX_IMAGE = 300 * 1024
MAX_TOTAL = 1500 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected photo redirect")


def download(url):
    if url not in SOURCES.values() or urlsplit(url).netloc != "images.pexels.com":
        raise ValueError("Unknown photo source")
    request = Request(url, headers={"User-Agent": "FORM-FIELD-CMS-Portfolio/1.0", "Accept": "image/jpeg,image/webp,image/png"})
    with build_opener(NoRedirect()).open(request, timeout=20) as response:
        raw = response.read(MAX_DOWNLOAD + 1)
    if not raw or len(raw) > MAX_DOWNLOAD:
        raise ValueError("Invalid photo size")
    return raw


def derivatives(raw):
    if len(raw) > MAX_DOWNLOAD:
        raise ValueError("Photo input too large")
    with Image.open(BytesIO(raw), formats=["JPEG","PNG","WEBP"]) as image:
        if image.width * image.height > MAX_PIXELS or getattr(image,"n_frames",1) != 1:
            raise ValueError("Invalid photo dimensions or frames")
        image.load()
        image = ImageOps.exif_transpose(image).convert("RGB")
        for width in WIDTHS:
            resized = image.copy()
            resized.thumbnail((width, width), Image.Resampling.LANCZOS)
            for quality in (82, 76, 70, 64):
                output = BytesIO()
                resized.save(output, format="WEBP", quality=quality, method=6)
                data = output.getvalue()
                if len(data) <= MAX_IMAGE:
                    break
            else:
                raise ValueError("Photo derivative exceeds size budget")
            yield width, data, resized.size


def prepare(destination, fetch=download):
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    manifest = {}
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "photos"
        stage.mkdir()
        for key, url in SOURCES.items():
            for width, data, size in derivatives(fetch(url)):
                name = f"{key}-{width}.webp"
                (stage / name).write_bytes(data)
                manifest[name] = {"source": url, "width": size[0], "height": size[1],
                                  "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        if sum(item["bytes"] for item in manifest.values()) > MAX_TOTAL:
            raise ValueError("Combined image budget exceeded")
        (stage / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n", encoding="utf-8")
        destination.mkdir(exist_ok=False)
        try:
            for path in stage.iterdir():
                shutil.copyfile(path, destination / path.name)
        except BaseException:
            shutil.rmtree(destination)
            raise
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    manifest = prepare(args.destination)
    print(f"Prepared {len(manifest)} derivatives, {sum(v['bytes'] for v in manifest.values())} bytes.")
