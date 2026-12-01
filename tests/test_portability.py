import copy
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.main import create_app
from backend.security import MAX_IMPORT_BODY


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(self.temp) / "cms.sqlite3"
        self.token = "x"*40
        self.client = self.enterContext(TestClient(create_app(self.path,self.token),base_url="http://localhost"))
        self.auth = {"Authorization":"Bearer "+self.token}
        self.preview_url = "/api/admin/content-import/preview"
        self.apply_url = "/api/admin/content-import/apply"

    def package(self):
        return {"format":"form-field.content","version":1,
                "projects":self.client.get("/api/admin/projects",headers=self.auth).json(),
                "site":self.client.get("/api/settings").json(),"requiredMedia":[]}

    def preview(self,pkg):
        response=self.client.post(self.preview_url,json=pkg,headers=self.auth)
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def apply(self,pkg,review,confirmation="replace-content"):
        return self.client.put(self.apply_url,json={"package":pkg,"review":review,"confirmation":confirmation},headers=self.auth)

    def test_atomic_replacement_and_preserved_history(self):
        self.assertEqual(self.client.post("/api/leads",json={"topic":"Book a viewing","projectId":"p1"}).status_code,201)
        self.client.put("/api/admin/tracking",json={"ga4":"G-ABCDE"},headers=self.auth)
        leads=self.client.get("/api/admin/leads",headers=self.auth).json()
        tracking=self.client.get("/api/admin/tracking",headers=self.auth).json()
        before=self.package()
        candidate=copy.deepcopy(before)
        candidate["projects"]=candidate["projects"][1:]
        candidate["projects"][0]["slug"]="the-canopy"
        candidate["site"]["brand"]="Imported brand"
        review=self.preview(candidate)
        self.assertEqual(review["counts"]["removed"],1)
        self.assertEqual(self.package(),before)
        self.assertEqual(self.apply(candidate,review["review"],"wrong").status_code,422)
        self.assertEqual(self.apply(candidate,review["review"]).status_code,200)
        self.assertEqual(self.package(),candidate)
        self.assertEqual(self.client.get("/api/admin/leads",headers=self.auth).json(),leads)
        self.assertEqual(self.client.get("/api/admin/tracking",headers=self.auth).json(),tracking)

    def test_stale_and_changed_candidate_rejected(self):
        candidate=self.package()
        candidate["site"]["brand"]="Imported"
        review=self.preview(candidate)["review"]
        changed=copy.deepcopy(candidate)
        changed["site"]["brand"]="Different"
        self.assertEqual(self.apply(changed,review).status_code,409)
        self.client.put("/api/admin/settings",json={"brand":"Concurrent edit"},headers=self.auth)
        self.assertEqual(self.apply(candidate,review).status_code,409)
        self.assertEqual(self.client.get("/api/settings").json()["brand"],"Concurrent edit")

    def test_media_missing_and_rollback(self):
        candidate=self.package()
        key="upload-"+"a"*32
        candidate["site"]["heroImage"]=key
        candidate["requiredMedia"]=[key]
        review=self.preview(candidate)
        self.assertEqual(review["missingMedia"],[key])
        self.assertEqual(self.apply(candidate,review["review"]).status_code,409)
        before=self.package()
        candidate=copy.deepcopy(before)
        candidate["projects"][0]["title"]="Reject me"
        review=self.preview(candidate)["review"]
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TRIGGER reject_import BEFORE INSERT ON projects
                WHEN NEW.title='Reject me' BEGIN SELECT RAISE(ABORT,'test'); END""")
        self.assertEqual(self.apply(candidate,review).status_code,409)
        self.assertEqual(self.package(),before)

    def test_auth_bounds_and_validation(self):
        pkg=self.package()
        self.assertEqual(self.client.post(self.preview_url,json=pkg).status_code,401)
        self.assertEqual(self.client.put(self.apply_url,json={}).status_code,401)
        self.assertEqual(self.client.post(self.preview_url,json=pkg,headers={**self.auth,"Origin":"https://example.com"}).status_code,403)
        for mutate in (
            lambda p:p.update(version=True),
            lambda p:p["projects"][0].pop("gallery"),
            lambda p:p["projects"].append(p["projects"][0]),
            lambda p:p["projects"][0].update(id="../bad"),
            lambda p:p["site"].update(brand="\ud800"),
            lambda p:p.update(requiredMedia=["upload-"+"a"*32]),
        ):
            bad=copy.deepcopy(pkg)
            mutate(bad)
            response=self.client.post(self.preview_url,content=json.dumps(bad),headers={**self.auth,"Content-Type":"application/json"})
            self.assertEqual(response.status_code,422,response.text)
        headers={**self.auth,"Content-Type":"application/json"}
        self.assertEqual(self.client.post(self.preview_url,content=b'{"version":1,"version":2}',headers=headers).status_code,400)
        self.assertEqual(self.client.post(self.preview_url,content=b"x"*(MAX_IMPORT_BODY+1),headers=headers).status_code,413)
        self.assertEqual(self.package(),pkg)
