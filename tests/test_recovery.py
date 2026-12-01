import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from backend.main import create_app
from scripts.backup_db import backup


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp=self.enterContext(tempfile.TemporaryDirectory())
        self.path=Path(temp)/"cms.sqlite3"
        self.token="x"*40
        self.client=self.enterContext(TestClient(create_app(self.path,self.token),base_url="http://localhost"))
        self.auth={"Authorization":"Bearer "+self.token}

    def history(self):
        return self.client.get("/api/admin/revisions",headers=self.auth).json()["items"]

    def preview(self, revision, side="before"):
        response=self.client.get(f"/api/admin/revisions/{revision}/restore-preview",params={"side":side},headers=self.auth)
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def restore(self,revision,plan,side="before",confirmation="restore-snapshot"):
        return self.client.put(f"/api/admin/revisions/{revision}/restore",headers=self.auth,
                               json={"side":side,"review":plan["review"],"confirmation":confirmation})

    def test_project_restore_and_recreate(self):
        original=self.client.get("/api/projects/the-canopy").json()
        payload={k:v for k,v in original.items() if k!="id"}
        self.client.put("/api/admin/projects/p1",json={**payload,"title":"Edited"},headers=self.auth)
        rev=self.history()[0]["id"]
        plan=self.preview(rev)
        self.assertEqual(plan["changedFields"],["title"])
        self.assertEqual(self.restore(rev,plan,confirmation="wrong").status_code,422)
        self.assertEqual(self.restore(rev,plan).status_code,200)
        self.assertEqual(self.client.get("/api/projects/the-canopy").json(),original)
        self.assertEqual(self.history()[0]["operation"],"restore")
        self.assertEqual(self.restore(rev,plan).status_code,409)
        self.assertEqual(self.client.delete("/api/admin/projects/p1",headers=self.auth).status_code,204)
        rev=self.history()[0]["id"]
        self.assertTrue(self.preview(rev)["recreate"])
        self.assertEqual(self.client.get(f"/api/admin/revisions/{rev}/restore-preview",params={"side":"after"},headers=self.auth).status_code,422)
        self.assertEqual(self.restore(rev,self.preview(rev)).status_code,200)
        self.assertEqual(self.client.get("/api/projects/the-canopy").json(),original)
        records=self.client.get("/api/admin/projects",headers=self.auth)
        self.assertEqual(records.status_code,200,records.text)
        self.assertEqual(records.json()[-1],original)
        self.assertEqual(backup(self.path,self.path.with_name("backup.sqlite3"))["content_revisions"],4)

    def test_site_stale_and_rollback(self):
        original=self.client.get("/api/settings").json()
        self.client.put("/api/admin/settings",json={"brand":"Edit A"},headers=self.auth)
        rev=self.history()[0]["id"]
        plan=self.preview(rev)
        self.client.put("/api/admin/settings",json={"brand":"Edit B"},headers=self.auth)
        self.assertEqual(self.restore(rev,plan).status_code,409)
        plan=self.preview(rev)
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TRIGGER reject_restore BEFORE INSERT ON content_revisions
                WHEN NEW.operation='restore' BEGIN SELECT RAISE(ABORT,'test'); END""")
        self.assertEqual(self.restore(rev,plan).status_code,409)
        self.assertEqual(self.client.get("/api/settings").json()["brand"],"Edit B")
        self.assertEqual(len(self.history()),2)
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TRIGGER reject_restore")
        self.assertEqual(self.restore(rev,plan).status_code,200)
        self.assertEqual(self.client.get("/api/settings").json(),original)

    def test_media_slug_auth_and_pruning(self):
        # A historical media ID may legitimately be absent from active storage.
        key="upload-"+"a"*32
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO media VALUES (?,?,?,?,?)",(key,"test",1,1,b"test"))
        self.client.put("/api/admin/settings",json={"heroImage":key},headers=self.auth)
        self.client.put("/api/admin/settings",json={},headers=self.auth)
        rev=self.history()[0]["id"]
        plan=self.preview(rev)
        self.assertEqual(plan["missingMedia"],[])
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,204)
        self.assertEqual(self.preview(rev)["missingMedia"],[key])
        self.assertEqual(self.restore(rev,plan).status_code,409)
        self.assertEqual(self.client.delete("/api/admin/projects/p1",headers=self.auth).status_code,204)
        rev=self.history()[0]["id"]
        plan=self.preview(rev)
        self.assertEqual(self.client.post("/api/admin/projects",json={"title":"Other","location":"Fictional","description":"Example","slug":"the-canopy"},headers=self.auth).status_code,201)
        self.assertTrue(self.preview(rev)["slugConflict"])
        self.assertEqual(self.restore(rev,plan).status_code,409)
        self.assertEqual(self.client.get(f"/api/admin/revisions/{rev}/restore-preview?side=before").status_code,401)
        self.assertEqual(self.client.put(f"/api/admin/revisions/{rev}/restore",json={}).status_code,401)
        with sqlite3.connect(self.path) as db:
            db.execute("DELETE FROM content_revisions WHERE id=?",(rev,))
        self.assertEqual(self.restore(rev,plan).status_code,404)
