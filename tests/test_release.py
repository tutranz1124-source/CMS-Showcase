import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

from scripts.build_release import build_release, verify_archive, MANIFEST


class ReleaseTests(unittest.TestCase):
    def test_reproducible_archives_and_allowlists(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            revision = "a"*40
            first = build_release(root/"first", revision)
            second = build_release(root/"second", revision)
            for path in first.iterdir():
                self.assertEqual(path.read_bytes(), (second/path.name).read_bytes())
            for path in first.glob("*.zip"):
                with ZipFile(path) as archive:
                    manifest = json.loads(archive.read(MANIFEST))
                    names = set(archive.namelist())
                    self.assertEqual(manifest["sourceRevision"],revision)
                    self.assertFalse(any(n.startswith((".git","tests/",".venv/","backend/data/")) or n.endswith(".sqlite3") for n in names))
                    self.assertIn("index.html",names)
                    self.assertIn("photos/hero-1280.webp",names)
                    if manifest["edition"] == "local":
                        self.assertIn("Start CMS.cmd",names)
                        self.assertIn("backend/requirements-lock.txt",names)
                        self.assertIn("backend/recovery.py",names)
                    else:
                        self.assertIn("IMAGE_CREDITS.md",names)
                        self.assertFalse(any(n.startswith("backend/") for n in names))
                verify_archive(path,set(manifest["files"]))
                self.assertIn(hashlib.sha256(path.read_bytes()).hexdigest(),(first/"SHA256SUMS.txt").read_text())
            with self.assertRaises(FileExistsError):
                build_release(first,revision)
            with self.assertRaises(ValueError):
                build_release(root/"bad","not-a-sha")
