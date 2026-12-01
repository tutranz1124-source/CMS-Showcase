import sqlite3
import tempfile
import unittest
from pathlib import Path
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from backend.main import create_app
from scripts.backup_db import backup


class BackupTests(unittest.TestCase):
    def test_snapshot_restores_content_and_media(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.sqlite3"
            dest = Path(temp) / "backup.sqlite3"
            token = "x" * 40
            auth = {"Authorization": "Bearer " + token}
            with TestClient(create_app(source, token), base_url="http://localhost") as client:
                out = BytesIO()
                Image.new("RGB", (64, 48), "olive").save(out, format="PNG")
                upload = client.post("/api/admin/media?name=Sample", content=out.getvalue(),
                                     headers={**auth, "Content-Type": "application/octet-stream"})
                self.assertEqual(upload.status_code, 201)
                key = upload.json()["id"]
                project = client.get("/api/projects/the-canopy").json()
                project.pop("id")
                project.update(gallery=[key], highlights=["Fictional garden"])
                self.assertEqual(client.put("/api/admin/projects/p1", json=project, headers=auth).status_code, 200)
                self.assertEqual(client.put("/api/admin/settings", json={"brand":"Backup example","heroImage":key}, headers=auth).status_code, 200)
                self.assertEqual(client.post("/api/leads", json={"topic":"Book a viewing","projectId":"p1"}).status_code, 201)
                media = client.get("/api/media/"+key).content
            counts = backup(source, dest)
            self.assertEqual(counts, {"projects":3,"cms_settings":1,"leads":1,"media":1,"content_revisions":2})
            with self.assertRaises(FileExistsError):
                backup(source, dest)
            with self.assertRaises(FileExistsError):
                backup(source, source)
            with TestClient(create_app(dest, token), base_url="http://localhost") as restored:
                self.assertEqual(restored.get("/api/settings").json()["brand"], "Backup example")
                self.assertEqual(restored.get("/api/projects/the-canopy").json()["gallery"], [key])
                self.assertEqual(restored.get("/api/media/"+key).content, media)
                self.assertEqual(len(restored.get("/api/admin/leads",headers=auth).json()), 1)
                self.assertEqual(len(restored.get("/api/admin/revisions",headers=auth).json()["items"]), 2)

    def test_invalid_snapshot_removed_without_source_mutation(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.sqlite3"
            dest = Path(temp) / "backup.sqlite3"
            with TestClient(create_app(source, "x"*40), base_url="http://localhost"):
                pass
            with sqlite3.connect(source) as db:
                db.execute("UPDATE projects SET gallery=? WHERE id='p1'", ('["upload-'+'0'*32+'"]',))
            original = source.read_bytes()
            with self.assertRaises(ValueError):
                backup(source,dest)
            self.assertFalse(dest.exists())
            self.assertEqual(source.read_bytes(), original)

    def test_missing_source_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "missing.sqlite3"
            dest = Path(temp) / "backup.sqlite3"
            with self.assertRaises(FileNotFoundError):
                backup(source,dest)
            self.assertFalse(source.exists())
            self.assertFalse(dest.exists())
