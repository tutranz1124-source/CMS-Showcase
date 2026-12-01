import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.auth import COOKIE, SESSION_TTL, SessionStore
from backend.main import create_app


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "cms.sqlite3"
        self.token = "test-only-" + "x" * 32
        self.client = TestClient(create_app(self.path, self.token), base_url="http://localhost")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.origin = {"Origin": "http://localhost"}

    def login(self):
        r = self.client.post("/api/auth/login", json={"token": self.token}, headers=self.origin)
        self.assertEqual(r.status_code, 200, r.text)
        return r

    def test_login_cookie_and_private_reads(self):
        r = self.login()
        cookie = r.headers["set-cookie"].lower()
        for flag in ["httponly", "samesite=strict", "path=/api", "max-age=28800"]:
            self.assertIn(flag, cookie)
        self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertNotIn(self.token, r.text)
        self.assertEqual(self.client.get("/api/admin/projects").status_code, 200)
        self.assertEqual(self.client.get("/api/admin/leads").status_code, 200)
        self.assertEqual(self.client.get("/api/auth/session").json()["csrfToken"], r.json()["csrfToken"])

    def test_csrf_and_origin_required_for_mutation(self):
        csrf = self.login().json()["csrfToken"]
        path = "/api/admin/settings"
        for headers in [{}, self.origin, {"X-CSRF-Token": csrf}, {"Origin": "http://evil.example", "X-CSRF-Token": csrf}, {**self.origin, "X-CSRF-Token": "bad"}]:
            self.assertEqual(self.client.put(path, json={"brand": "Changed"}, headers=headers).status_code, 403)
        headers={**self.origin, "X-CSRF-Token":csrf}
        self.assertEqual(self.client.put(path, json={"brand":"Changed"}, headers=headers).status_code, 428)
        token=self.client.get("/api/admin/editor-state").json()["siteToken"]
        self.assertEqual(self.client.put(path, json={"brand":"Changed"}, headers={**headers,"If-Match":token}).status_code, 200)
        self.assertEqual(self.client.get("/api/settings").json()["brand"], "Changed")

    def test_login_origin_and_invalid_input(self):
        for headers in [{}, {"Origin": "http://evil.example"}]:
            self.assertEqual(self.client.post("/api/auth/login", json={"token":self.token}, headers=headers).status_code, 403)
        r = self.client.post("/api/auth/login", json={"token": "wrong"}, headers=self.origin)
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("wrong", r.text)
        self.assertEqual(self.client.post("/api/auth/login", json={"token": 123}, headers=self.origin).status_code, 400)
        self.assertEqual(self.client.get("/api/admin/projects").status_code, 401)

    def test_logout_revokes_session(self):
        csrf = self.login().json()["csrfToken"]
        raw = self.client.cookies.get(COOKIE)
        self.assertEqual(self.client.post("/api/auth/logout", headers=self.origin).status_code, 403)
        self.assertEqual(self.client.post("/api/auth/logout", headers={**self.origin, "X-CSRF-Token":csrf}).status_code, 204)
        self.assertEqual(self.client.get("/api/auth/session").status_code, 401)
        self.client.cookies.set(COOKIE, raw, path="/api")
        self.assertEqual(self.client.get("/api/admin/projects").status_code, 401)

    def test_rotation_and_restart_invalidation(self):
        self.login()
        previous = self.client.cookies.get(COOKIE)
        self.login()
        current = self.client.cookies.get(COOKIE)
        self.assertNotEqual(previous, current)
        self.client.cookies.clear()
        self.client.cookies.set(COOKIE, previous, path="/api")
        self.assertEqual(self.client.get("/api/auth/session").status_code, 401)
        with TestClient(create_app(self.path, self.token), base_url="http://localhost") as other:
            other.cookies.set(COOKIE, current, path="/api")
            self.assertEqual(other.get("/api/auth/session").status_code, 401)

    def test_bearer_compatibility_and_no_fallback(self):
        self.login()
        self.assertEqual(self.client.get("/api/admin/projects", headers={"Authorization":"Bearer wrong"}).status_code, 401)
        self.assertEqual(self.client.put("/api/admin/settings", json={"brand":"API client"}, headers={"Authorization":"Bearer "+self.token}).status_code, 200)
        self.assertEqual(self.client.get("/api/admin/projects", headers={"Authorization":"Basic invalid"}).status_code, 401)

    def test_expiration(self):
        store = SessionStore()
        with patch("backend.auth.monotonic", return_value=100):
            raw, _ = store.create()
            self.assertIsNotNone(store.get(raw))
        with patch("backend.auth.monotonic", return_value=100 + SESSION_TTL):
            self.assertIsNone(store.get(raw))


if __name__ == "__main__":
    unittest.main()
