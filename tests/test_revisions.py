import sqlite3
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from backend.main import create_app
from backend.db import connection
from backend.revisions import record_revision, REVISION_LIMIT, RESOURCE_LIMIT


class RevisionTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(temp) / "cms.sqlite3"
        self.client = self.enterContext(TestClient(create_app(self.path, "x"*40), base_url="http://localhost"))
        self.auth = {"Authorization": "Bearer " + "x"*40}
        self.url = "/api/admin/revisions"

    def items(self):
        response = self.client.get(self.url, headers=self.auth)
        self.assertEqual(response.status_code, 200)
        return response.json()["items"]

    def test_history_private_and_atomic(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.items(), [])
        path = "/api/admin/projects/p1"
        before = self.client.get("/api/projects/the-canopy").json()
        payload = {k:v for k,v in before.items() if k != "id"}
        self.assertEqual(self.client.put(path, json=payload, headers=self.auth).status_code, 200)
        self.assertEqual(self.items(), [])
        self.assertEqual(self.client.put(path, json={**payload,"title":"New title"}, headers=self.auth).status_code, 200)
        item = self.items()[0]
        detail = self.client.get(self.url+"/"+str(item["id"]), headers=self.auth).json()
        self.assertEqual(detail["before"], before)
        self.assertEqual(detail["after"]["title"], "New title")
        self.assertEqual(item["changedFields"], ["title"])
        self.assertEqual(self.client.get(self.url+"/"+str(item["id"])).status_code, 401)
        self.assertEqual(self.client.put(path,json={**payload,"slug":"meridian-house"},headers=self.auth).status_code,409)
        self.assertEqual(len(self.items()),1)
        self.assertEqual(self.client.delete(path,headers=self.auth).status_code,204)
        self.assertEqual(self.items()[0]["operation"],"delete")
        self.assertEqual(self.client.get(self.url+"/999999",headers=self.auth).status_code,404)

    def test_import_history_and_noop(self):
        snapshot=self.client.get("/api/admin/editor-state",headers=self.auth).json()
        pkg={"format":"form-field.content","version":1,"projects":snapshot["projects"],"site":snapshot["site"],"requiredMedia":[]}
        pkg["projects"][0]["title"]="Imported"
        pkg["site"]["brand"]="Imported brand"
        for _ in range(2):
            preview=self.client.post("/api/admin/content-import/preview",json=pkg,headers=self.auth).json()
            response=self.client.put("/api/admin/content-import/apply",json={"package":pkg,"review":preview["review"],"confirmation":"replace-content"},headers=self.auth)
            self.assertEqual(response.status_code,200,response.text)
        self.assertEqual([(x["kind"],x["operation"]) for x in self.items()],[("site","import"),("project","import")])

    def test_retention_pagination_and_rollback(self):
        with connection(self.path,write=True) as db:
            for i in range(RESOURCE_LIMIT+5):
                record_revision(db,"project","p1","update",{"title":str(i)},{"title":str(i+1)})
            self.assertEqual(db.execute("SELECT COUNT(*) FROM content_revisions").fetchone()[0],RESOURCE_LIMIT)
            for i in range(REVISION_LIMIT+5):
                record_revision(db,"project","test-"+str(i),"create",None,{"title":str(i)})
            self.assertEqual(db.execute("SELECT COUNT(*) FROM content_revisions").fetchone()[0],REVISION_LIMIT)
        first=self.client.get(self.url,headers=self.auth).json()
        second=self.client.get(self.url,params={"before":first["nextBefore"]},headers=self.auth).json()
        self.assertEqual(len(first["items"]),50)
        self.assertLess(second["items"][0]["id"],first["items"][-1]["id"])
        with self.assertRaises(RuntimeError):
            with connection(self.path,write=True) as db:
                record_revision(db,"project","rollback","create",None,{"title":"Rollback"})
                raise RuntimeError("fail")
        self.assertEqual(self.items(),first["items"])

    def test_v5_migration_keeps_existing_records(self):
        before=self.client.get("/api/projects").json()
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TABLE content_revisions")
            db.execute("PRAGMA user_version=5")
        with TestClient(create_app(self.path,"x"*40),base_url="http://localhost") as migrated:
            self.assertEqual(migrated.get("/api/projects").json(),before)
            self.assertEqual(migrated.get(self.url,headers=self.auth).json()["items"],[])
