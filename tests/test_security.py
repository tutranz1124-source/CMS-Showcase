import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app


class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.token = "test-only-" + "x" * 32
        self.client = TestClient(create_app(Path(self.temp.name) / "cms.sqlite3", self.token), base_url="http://localhost")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)
        self.payload = {"topic": "Book a viewing"}
        self.auth = {"Authorization": "Bearer " + self.token}

    def test_public_intake_rejects_cross_origin_and_non_json(self):
        for headers in [{"Origin":"https://other.example"}, {"Origin":"null"}, {"Origin":"http://localhost:9999"}, {"Sec-Fetch-Site":"cross-site"}, {"Sec-Fetch-Site":"same-site"}]:
            self.assertEqual(self.client.post("/api/leads", json=self.payload, headers=headers).status_code, 403)
        for headers in [{}, {"Content-Type":"text/plain"}, {"Content-Type":"application/x-www-form-urlencoded"}]:
            self.assertEqual(self.client.post("/api/leads", content='{"topic":"Book a viewing"}', headers=headers).status_code, 415)
        self.assertEqual(self.client.get("/api/admin/leads", headers=self.auth).json(), [])
        self.assertEqual(self.client.post("/api/leads", json=self.payload, headers={"Origin":"http://localhost","Sec-Fetch-Site":"same-origin"}).status_code, 201)
        self.assertEqual(self.client.post("/api/leads", json=self.payload).status_code, 201)

    def test_explicit_cross_origin_write_even_with_bearer(self):
        r = self.client.put("/api/admin/settings", json={"brand":"Changed"}, headers={**self.auth,"Origin":"http://other.example"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.client.get("/api/settings").json()["brand"], "FORM & FIELD")
        self.assertEqual(self.client.put("/api/admin/settings", json={"brand":"Changed"}, headers=self.auth).status_code, 200)

    def test_html_policy_and_no_external_docs(self):
        for path in ["/", "/index.html", "/landing-demo.html", "/docs"]:
            r = self.client.get(path)
            self.assertEqual(r.status_code, 200)
            self.assertIn("script-src 'self'", r.headers["content-security-policy"])
            self.assertIn("frame-ancestors 'none'", r.headers["content-security-policy"])
            self.assertNotIn("'unsafe-inline'", r.headers["content-security-policy"])
            self.assertEqual(r.headers["x-frame-options"], "DENY")
            self.assertEqual(r.headers["referrer-policy"], "no-referrer")
            self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertNotIn("style=", self.client.get("/").text)
        self.assertNotIn("<script", self.client.get("/docs").text)
        self.assertEqual(self.client.get("/redoc").status_code, 404)
        self.assertEqual(self.client.get("/openapi.json").status_code, 200)
        self.assertIn("default-src 'none'", self.client.get("/projects/the-canopy").headers["content-security-policy"])
        self.assertNotIn("script-src", self.client.get("/projects/the-canopy").headers["content-security-policy"])

    def test_api_errors_have_security_headers(self):
        for path in ["/api/admin/projects", "/api/projects/missing"]:
            r = self.client.get(path)
            self.assertIn(r.status_code, [401,404])
            self.assertEqual(r.headers["cache-control"], "no-store")
            self.assertEqual(r.headers["x-content-type-options"], "nosniff")
            self.assertEqual(r.headers["cross-origin-resource-policy"], "same-origin")


    def test_json_write_body_limits_and_streaming(self):
        from backend.security import MAX_JSON_BODY
        for path, method in [("/api/leads","POST"),("/api/admin/projects","POST"),
                             ("/api/admin/settings","PUT"),("/api/admin/tracking","PUT")]:
            headers = {**self.auth,"Content-Type":"application/json"}
            response = self.client.request(method,path,content=b"x"*(MAX_JSON_BODY+1),headers=headers)
            self.assertEqual(response.status_code,413)
            self.assertEqual(response.headers["cache-control"],"no-store")
            self.assertEqual(response.headers["x-content-type-options"],"nosniff")
            def chunks():
                yield b"x" * MAX_JSON_BODY
                yield b"x"
            self.assertEqual(self.client.request(method,path,content=chunks(),headers=headers).status_code,413)
            self.assertEqual(self.client.request(method,path,content=b"{}",headers={**self.auth,"Content-Type":"text/plain"}).status_code,415)
        self.assertEqual(self.client.get("/api/settings").json()["brand"],"FORM & FIELD")
        self.assertEqual(self.client.get("/api/admin/leads",headers=self.auth).json(),[])
        self.assertEqual(self.client.put("/api/admin/settings",json={"brand":"Valid"},headers=self.auth).status_code,200)

    def test_malformed_login_is_not_echoed(self):
        for value in [chr(0xD800), "x"*513]:
            # ASCII JSON escapes exercise a lone surrogate without encoding it in the client.
            import json
            response = self.client.post("/api/auth/login",content=json.dumps({"token":value}),
                headers={"Origin":"http://localhost","Content-Type":"application/json"})
            self.assertEqual(response.status_code,401)
            self.assertEqual(response.json()["detail"],"Admin authentication required")
