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


    def test_server_pages_and_publication(self):
        with tempfile.TemporaryDirectory() as temp:
            with TestClient(create_app(Path(temp)/"cms.sqlite3", "x"*40), base_url="http://localhost") as client:
                auth = {"Authorization":"Bearer "+"x"*40}
                r = client.get("/projects/the-canopy?utm_source=demo")
                self.assertEqual(r.status_code, 200)
                self.assertIn("<title>The Canopy — FORM &amp; FIELD</title>", r.text)
                self.assertIn('/campaigns/the-canopy?utm_source=demo', r.text)
                self.assertIn('/?utm_source=demo#consultation/the-canopy', r.text)
                self.assertIn("no-store", r.headers["cache-control"])
                for path in ["/projects/studio-quarter", "/projects/missing", "/campaigns/studio-quarter", "/campaigns/meridian-house"]:
                    self.assertEqual(client.get(path).status_code, 404)
                r = client.get("/campaigns/the-canopy")
                self.assertEqual(r.status_code, 200)
                self.assertIn("#consultation/the-canopy?source=sample-campaign", r.text)
                self.assertIn("utm_source=sample", r.text)
                data = client.get("/api/projects/the-canopy").json()
                project_id = data.pop("id")
                data["status"] = "draft"
                self.assertEqual(client.put("/api/admin/projects/"+project_id, json=data, headers=auth).status_code, 200)
                self.assertEqual(client.get("/projects/the-canopy").status_code, 404)
                self.assertEqual(client.get("/campaigns/the-canopy").status_code, 404)

    def test_escaped_metadata_and_external_campaign(self):
        with tempfile.TemporaryDirectory() as temp:
            with TestClient(create_app(Path(temp)/"cms.sqlite3", "x"*40), base_url="http://localhost") as client:
                auth = {"Authorization":"Bearer "+"x"*40}
                payload = {"title":"<script>alert(1)</script>", "location":"Fictional", "description":"<img src=x onerror=alert(1)>", "slug":"escaped", "status":"published", "seoTitle":"Test <title>", "seoDescription":'Quote " content', "landingUrl":"https://example.com/campaign?a=1&b=2"}
                self.assertEqual(client.post("/api/admin/projects", json=payload, headers=auth).status_code, 201)
                r = client.get("/projects/escaped?utm_source=bad%40example.com&gclid=private")
                self.assertEqual(r.status_code, 200)
                self.assertIn("<title>Test &lt;title&gt;</title>", r.text)
                self.assertIn("Quote &quot; content", r.text)
                self.assertNotIn("<script>alert", r.text)
                self.assertNotIn("<img src=x", r.text)
                self.assertNotIn("gclid", r.text)
                self.assertNotIn("bad@example.com", r.text)
                r = client.get("/campaigns/escaped", follow_redirects=False)
                self.assertEqual(r.status_code, 200)
                self.assertIn('href="https://example.com/campaign?a=1&amp;b=2"', r.text)
                self.assertIn('rel="noopener noreferrer"', r.text)
                self.assertNotIn("location", r.headers)
