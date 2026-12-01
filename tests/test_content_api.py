import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.db import SEED


class ContentApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "cms.sqlite3"
        self.token = "test-only-" + "x" * 32
        self.auth = {"Authorization": "Bearer " + self.token}
        self.client = TestClient(create_app(self.path, self.token), base_url="http://localhost")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.payload = {"projectId": "p1", "topic": "Book a viewing", "source": "project", "attribution": {"utm_source": "demo"}}

    def test_settings_and_tracking_isolation(self):
        self.assertEqual(self.client.get("/api/settings").json()["brand"], "FORM & FIELD")
        r = self.client.put("/api/admin/settings", json={"brand": "Example Homes"}, headers=self.auth)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.client.put("/api/admin/tracking", json={"ga4": "G-DEMO1234"}, headers=self.auth).status_code, 200)
        self.assertNotIn("ga4", self.client.get("/api/settings").json())
        with TestClient(create_app(self.path, self.token), base_url="http://localhost") as other:
            self.assertEqual(other.get("/api/settings").json()["brand"], "Example Homes")
            self.assertEqual(other.get("/api/admin/tracking", headers=self.auth).json()["ga4"], "G-DEMO1234")
        self.assertEqual(len(self.client.get("/api/projects").json()), 2)

    def test_content_composition(self):
        settings = self.client.get("/api/settings").json()
        self.assertEqual(settings["sectionOrder"], "collection-first")
        self.assertEqual(settings["heroPreviews"], "show")
        settings.update(sectionOrder="consultation-first", heroPreviews="hide", collectionArtwork="hide", consultationTitle="Visit us")
        self.assertEqual(self.client.put("/api/admin/settings", json=settings, headers=self.auth).status_code, 200)
        for invalid in [{"sectionOrder": "unknown"}, {"heroPreviews": False}, {"consultationTitle": " "}]:
            self.assertEqual(self.client.put("/api/admin/settings", json={**settings, **invalid}, headers=self.auth).status_code, 422)
        with TestClient(create_app(self.path, self.token), base_url="http://localhost") as other:
            self.assertEqual(other.get("/api/settings").json(), settings)

    def test_private_endpoints(self):
        for method, path in [("PUT", "/api/admin/settings"), ("GET", "/api/admin/tracking"), ("PUT", "/api/admin/tracking"), ("GET", "/api/admin/leads"), ("PUT", "/api/admin/leads/missing"), ("DELETE", "/api/admin/leads")]:
            self.assertEqual(self.client.request(method, path, json={}).status_code, 401)

    def test_lead_lifecycle_and_snapshot(self):
        r = self.client.post("/api/leads", json=self.payload)
        self.assertEqual(r.status_code, 201, r.text)
        lead_id = r.json()["id"]
        self.assertEqual(set(r.json()), {"id", "status"})
        self.assertEqual(self.client.delete("/api/admin/projects/p1", headers=self.auth).status_code, 204)
        r = self.client.put("/api/admin/leads/" + lead_id, json={"status":"contacted","note":"Demo only"}, headers=self.auth)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()["projectTitle"], "The Canopy")
        self.assertEqual(r.json()["attribution"]["utm_source"], "demo")
        with TestClient(create_app(self.path, self.token), base_url="http://localhost") as other:
            self.assertEqual(other.get("/api/admin/leads", headers=self.auth).json()[0]["status"], "contacted")
        self.assertEqual(self.client.delete("/api/admin/leads", headers=self.auth).status_code, 204)
        self.assertEqual(self.client.get("/api/admin/leads", headers=self.auth).json(), [])
        self.assertEqual(len(self.client.get("/api/projects").json()), 1)

    def test_validation_and_no_private_contact_fields(self):
        for override in [{"email":"test@example.com"}, {"status":"closed"}, {"projectTitle":"forged"}, {"attribution":{"utm_source":"bad@example.com"}}, {"topic":"unknown"}]:
            r = self.client.post("/api/leads", json={**self.payload, **override})
            self.assertEqual(r.status_code, 422, r.text)
        for project in ["p3", "missing"]:
            self.assertEqual(self.client.post("/api/leads", json={**self.payload,"projectId":project}).status_code, 404)
        self.assertEqual(self.client.put("/api/admin/settings", json={"brand":" "}, headers=self.auth).status_code, 422)
        self.assertEqual(self.client.put("/api/admin/tracking", json={"ga4":"<script>"}, headers=self.auth).status_code, 422)

    def test_lead_limit(self):
        with sqlite3.connect(self.path) as db:
            db.executemany("INSERT INTO leads VALUES (?,?,?,?,?,?,?,?,?)", [(str(i), i, "", "", "Book a viewing", "website", "new", "", "{}") for i in range(500)])
        self.assertEqual(self.client.post("/api/leads", json=self.payload).status_code, 409)

    def test_v1_migration_preserves_data(self):
        path = Path(self.temp.name) / "legacy.sqlite3"
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE projects(id TEXT PRIMARY KEY,title TEXT NOT NULL,location TEXT NOT NULL,description TEXT NOT NULL,status TEXT NOT NULL,slug TEXT NOT NULL UNIQUE,landingUrl TEXT NOT NULL,seoTitle TEXT NOT NULL,seoDescription TEXT NOT NULL)")
            db.execute("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?)", SEED[1])
            db.execute("PRAGMA user_version=1")
        for _ in range(2):
            with TestClient(create_app(path, self.token), base_url="http://localhost") as other:
                self.assertEqual([p["id"] for p in other.get("/api/projects").json()], ["p2"])
                self.assertEqual(other.get("/api/settings").status_code, 200)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 7)
            self.assertEqual(db.execute("SELECT coverImage, coverAlt FROM projects WHERE id = ?", ("p2",)).fetchone(), ("auto", ""))


if __name__ == "__main__":
    unittest.main()
