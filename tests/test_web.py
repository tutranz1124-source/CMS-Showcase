import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.web import PUBLIC_FILES


class WebTests(unittest.TestCase):
    def test_shared_ui_and_allowlist(self):
        with tempfile.TemporaryDirectory() as temp:
            with TestClient(create_app(Path(temp)/"cms.sqlite3", "x"*40), base_url="http://localhost") as client:
                for path in ["/", "/index.html"]:
                    r = client.get(path)
                    self.assertEqual(r.status_code, 200)
                    self.assertIn('name="cms-mode" content="local"', r.text)
                    self.assertNotIn('name="cms-mode" content="demo"', r.text)
                for filename in PUBLIC_FILES:
                    self.assertEqual(client.get("/"+filename).status_code, 200)
                for path in ["/README.md", "/.gitignore", "/backend/main.py", "/backend/data/cms.sqlite3", "/.env"]:
                    self.assertEqual(client.get(path).status_code, 404)
                self.assertEqual(client.get("/api/admin/projects").status_code, 401)
                self.assertEqual(client.get("/api/projects").status_code, 200)
