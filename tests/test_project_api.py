import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app


class ProjectApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "cms.sqlite3"
        self.token = "test-only-token-" + "x" * 32
        self.auth = {"Authorization": "Bearer " + self.token}
        self.app = create_app(self.path, self.token)
        self.client = TestClient(self.app, base_url="http://localhost")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.payload = {"title": "Đồng Hoa", "location": "Fictional", "description": "Sample"}

    def test_auth_required(self):
        for method, path in [("GET", "/api/admin/projects"), ("POST", "/api/admin/projects"), ("PUT", "/api/admin/projects/p1"), ("DELETE", "/api/admin/projects/p1")]:
            self.assertEqual(self.client.request(method, path, json=self.payload).status_code, 401)
        self.assertEqual(self.client.get("/api/admin/projects", headers={"Authorization":"Bearer wrong"}).status_code, 401)

    def test_publish_edit_delete(self):
        r = self.client.post("/api/admin/projects", json=self.payload, headers=self.auth)
        self.assertEqual(r.status_code, 201, r.text)
        item = r.json()
        self.assertEqual(item["slug"], "dong-hoa")
        self.assertEqual(self.client.get("/api/projects/dong-hoa").status_code, 404)
        r = self.client.put("/api/admin/projects/" + item["id"], json={**self.payload, "title":"Renamed", "status":"published"}, headers=self.auth)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["slug"], "dong-hoa")
        self.assertEqual(self.client.get("/api/projects/dong-hoa").status_code, 200)
        self.assertEqual(self.client.delete("/api/admin/projects/" + item["id"], headers=self.auth).status_code, 204)
        self.assertEqual(self.client.get("/api/projects/dong-hoa").status_code, 404)

    def test_slug_collision(self):
        explicit = {**self.payload, "slug":"the-canopy"}
        self.assertEqual(self.client.post("/api/admin/projects", json=explicit, headers=self.auth).status_code, 409)
        first = self.client.post("/api/admin/projects", json=self.payload, headers=self.auth)
        second = self.client.post("/api/admin/projects", json=self.payload, headers=self.auth)
        self.assertEqual(first.json()["slug"], "dong-hoa")
        self.assertEqual(second.json()["slug"], "dong-hoa-2")

    def test_validation(self):
        for invalid in [{"slug":"../admin"}, {"landingUrl":"javascript:alert(1)"}, {"landingUrl":"https://user:pass@example.com"}, {"seoTitle":"a"*71}, {"title":"  "}, {"status":"unknown"}, {"unexpected":"field"}]:
            with self.subTest(invalid=invalid):
                r = self.client.post("/api/admin/projects", json={**self.payload, **invalid}, headers=self.auth)
                self.assertEqual(r.status_code, 422, r.text)

    def test_enriched_seed_only_on_new_database(self):
        first = self.client.get("/api/projects/the-canopy").json()
        self.assertEqual(first["propertyType"], "Residential")
        self.assertEqual(first["gallery"], ["hero", "interior"])
        self.assertTrue(first["highlights"])
        first.pop("id")
        first.update(extendedDescription="Saved user content", gallery=[], highlights=[])
        self.assertEqual(self.client.put("/api/admin/projects/p1", json=first, headers=self.auth).status_code, 200)
        with TestClient(create_app(self.path, self.token), base_url="http://localhost") as other:
            saved = other.get("/api/projects/the-canopy").json()
            self.assertEqual(saved["extendedDescription"], "Saved user content")
            self.assertEqual(saved["gallery"], [])
            self.assertEqual(saved["highlights"], [])

    def test_seed_and_restart(self):
        self.assertEqual(len(self.client.get("/api/projects").json()), 2)
        self.assertEqual(len(self.client.get("/api/admin/projects", headers=self.auth).json()), 3)
        self.assertEqual(self.client.delete("/api/admin/projects/p1", headers=self.auth).status_code, 204)
        with TestClient(create_app(self.path, self.token), base_url="http://localhost") as other:
            self.assertEqual(other.get("/api/projects/the-canopy").status_code, 404)
            self.assertEqual(len(other.get("/api/admin/projects", headers=self.auth).json()), 2)

    def test_reject_untrusted_host_and_missing_token(self):
        self.assertEqual(self.client.get("/api/health", headers={"Host":"evil.example"}).status_code, 400)
        with self.assertRaises(RuntimeError):
            create_app(self.path, "")


if __name__ == "__main__":
    unittest.main()
