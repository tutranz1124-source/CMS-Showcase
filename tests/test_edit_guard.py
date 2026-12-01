import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from backend.main import create_app


class EditGuardTests(unittest.TestCase):
    def setUp(self):
        temp=self.enterContext(tempfile.TemporaryDirectory())
        self.token="x"*40
        self.client=self.enterContext(TestClient(create_app(Path(temp)/"cms.sqlite3",self.token),base_url="http://localhost"))
        self.auth={"Authorization":"Bearer "+self.token}
        self.origin={"Origin":"http://localhost"}
        self.snapshot_url="/api/admin/editor-state"

    def snapshot(self):
        return self.client.get(self.snapshot_url,headers=self.auth).json()

    def test_project_conflict_delete_and_independent_records(self):
        self.assertEqual(self.client.get(self.snapshot_url).status_code,401)
        first=self.snapshot()
        p1,p2=first["projects"][:2]
        a,b=first["projectTokens"][p1["id"]],first["projectTokens"][p2["id"]]
        path="/api/admin/projects/"+p1["id"]
        payload={k:v for k,v in p1.items() if k!="id"}
        self.assertEqual(self.client.put(path,json={**payload,"title":"First writer"},headers={**self.auth,"If-Match":a}).status_code,200)
        self.assertEqual(self.client.put(path,json={**payload,"title":"Stale writer"},headers={**self.auth,"If-Match":a}).status_code,412)
        self.assertEqual(self.client.delete(path,headers={**self.auth,"If-Match":a}).status_code,412)
        self.assertEqual(self.client.delete(path,headers={**self.auth,"If-Match":b}).status_code,412)
        self.assertEqual(self.client.delete(path,headers={**self.auth,"If-Match":"*"}).status_code,400)
        self.assertEqual(self.snapshot()["projects"][0]["title"],"First writer")
        self.assertEqual(self.client.delete("/api/admin/projects/"+p2["id"],headers={**self.auth,"If-Match":b}).status_code,204)
        self.assertEqual(self.client.delete(path,headers={**self.auth,"If-Match":self.snapshot()["projectTokens"][p1["id"]]}).status_code,204)

    def test_cookie_precondition_and_site_conflict(self):
        session=self.client.post("/api/auth/login",json={"token":self.token},headers=self.origin).json()
        headers={**self.origin,"X-CSRF-Token":session["csrfToken"]}
        before=self.client.get(self.snapshot_url).json()
        path="/api/admin/settings"
        self.assertEqual(self.client.put(path,json={"brand":"No token"},headers=headers).status_code,428)
        self.assertEqual(self.client.delete("/api/admin/projects/p1",headers=headers).status_code,428)
        self.assertEqual(self.client.put(path,json={"brand":"Other client"},headers=self.auth).status_code,200)
        self.assertEqual(self.client.put(path,json={"brand":"Stale"},headers={**headers,"If-Match":before["siteToken"]}).status_code,412)
        self.assertEqual(self.client.get("/api/settings").json()["brand"],"Other client")
        current=self.client.get(self.snapshot_url).json()
        self.assertEqual(self.client.put(path,json={"brand":"Reviewed"},headers={**headers,"If-Match":current["siteToken"]}).status_code,200)
        self.assertEqual(self.client.get("/api/settings").json()["brand"],"Reviewed")

    def test_bulk_import_invalidates_changed_resource_tokens(self):
        before=self.snapshot()
        package={"format":"form-field.content","version":1,"projects":before["projects"],"site":before["site"],"requiredMedia":[]}
        package["projects"][0]["title"]="Imported title"
        package["site"]["brand"]="Imported brand"
        preview=self.client.post("/api/admin/content-import/preview",json=package,headers=self.auth).json()
        response=self.client.put("/api/admin/content-import/apply",json={"package":package,"review":preview["review"],"confirmation":"replace-content"},headers=self.auth)
        self.assertEqual(response.status_code,200,response.text)
        after=self.snapshot()
        self.assertNotEqual(before["projectTokens"]["p1"],after["projectTokens"]["p1"])
        self.assertEqual(before["projectTokens"]["p2"],after["projectTokens"]["p2"])
        self.assertNotEqual(before["siteToken"],after["siteToken"])
