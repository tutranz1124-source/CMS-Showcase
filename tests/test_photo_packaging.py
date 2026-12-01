import json
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from scripts.prepare_photos import prepare, SOURCES
from scripts.build_pages import build, ROOT


class PhotoPackagingTests(unittest.TestCase):
    def test_offline_package_and_checksum_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = BytesIO()
            Image.new("RGB", (1400,800), "olive").save(out, format="JPEG")
            calls = []
            def fetch(url):
                calls.append(url)
                return out.getvalue()
            photos = root / "photos"
            manifest = prepare(photos, fetch=fetch)
            self.assertEqual(calls, list(SOURCES.values()))
            self.assertEqual(len(manifest), 10)
            for name, item in manifest.items():
                with Image.open(photos/name) as img:
                    self.assertEqual(img.format, "WEBP")
                    self.assertLessEqual(max(img.size), int(name.split("-")[-1].split(".")[0]))
                    self.assertEqual(img.size, (item["width"],item["height"]))
            package = root/"site"
            build(package, photos)
            css = (package/"styles.css").read_text(encoding="utf-8")
            self.assertNotIn("images.pexels.com", css)
            self.assertIn("./photos/hero-640.webp",css)
            self.assertIn("./photos/hero-1280.webp",css)
            self.assertEqual(len(list((package/"photos").glob("*.webp"))),10)
            self.assertFalse((package/"photos"/"manifest.json").exists())
            (photos/"hero-640.webp").write_bytes(b"invalid")
            rejected = root/"rejected"
            with self.assertRaises(ValueError):
                build(rejected,photos)
            self.assertFalse(rejected.exists())

    def test_committed_photo_assets_are_complete(self):
        with tempfile.TemporaryDirectory() as temp:
            package = Path(temp)/"site"
            build(package)
            manifest = json.loads((ROOT/"photos/manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest),10)
            for name, item in manifest.items():
                with Image.open(package/"photos"/name) as img:
                    img.load()
                    self.assertEqual(img.format,"WEBP")
                    self.assertEqual(img.size,(item["width"],item["height"]))
            self.assertNotIn("images.pexels.com",(package/"styles.css").read_text(encoding="utf-8"))

    def test_fetch_failure_leaves_no_output(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/"photos"
            with self.assertRaises(Exception):
                prepare(dest, fetch=lambda url: b"not a photo")
            self.assertFalse(dest.exists())
