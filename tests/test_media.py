import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from fastapi.testclient import TestClient
from PIL import Image
from backend.main import create_app


class MediaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/"cms.sqlite3"
        self.token = "x"*40
        self.client = self.enterContext(TestClient(create_app(self.path,self.token), base_url="http://localhost"))
        self.auth = {"Authorization": "Bearer "+self.token}
        self.headers = {**self.auth, "Content-Type": "application/octet-stream"}
        out = BytesIO()
        Image.new("RGB",(2000,1000),"#b7a88a").save(out,format="PNG")
        self.image = out.getvalue()

    def upload(self):
        r = self.client.post("/api/admin/media?name=Sample",content=self.image,headers=self.headers)
        self.assertEqual(r.status_code,201,r.text)
        return r.json()["id"]

    def test_upload_validation_and_visibility(self):
        self.assertEqual(self.client.post("/api/admin/media",content=self.image).status_code,401)
        self.assertEqual(self.client.post("/api/admin/media",content=self.image,headers={**self.headers,"Origin":"https://other.example"}).status_code,403)
        for invalid in [b"", b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"not an image"]:
            self.assertEqual(self.client.post("/api/admin/media",content=invalid,headers=self.headers).status_code,422)
        self.assertEqual(self.client.post("/api/admin/media",content=b"x"*(5*1024*1024+1),headers=self.headers).status_code,413)
        key = self.upload()
        self.assertEqual(self.client.get("/api/media/"+key).status_code,404)
        self.assertEqual(self.client.get("/api/admin/media/"+key).status_code,401)
        r = self.client.get("/api/admin/media/"+key,headers=self.auth)
        self.assertEqual(r.headers["content-type"],"image/jpeg")
        self.assertEqual(r.headers["x-content-type-options"],"nosniff")
        with Image.open(BytesIO(r.content)) as image:
            self.assertEqual(image.size,(1800,900))
            self.assertFalse(image.getexif())
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,204)

    def test_assignment_publication_and_deletion(self):
        key = self.upload()
        project = self.client.get("/api/projects/the-canopy").json()
        project.pop("id")
        project.update(coverImage=key,status="draft")
        self.assertEqual(self.client.put("/api/admin/projects/p1",json=project,headers=self.auth).status_code,200)
        self.assertEqual(self.client.get("/api/media/"+key).status_code,404)
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,409)
        project["status"]="published"
        self.assertEqual(self.client.put("/api/admin/projects/p1",json=project,headers=self.auth).status_code,200)
        self.assertEqual(self.client.get("/api/media/"+key).status_code,200)
        self.assertIn('src="/api/media/'+key+'"',self.client.get("/projects/the-canopy").text)
        settings=self.client.get("/api/settings").json()
        settings["heroImage"]=key
        self.assertEqual(self.client.put("/api/admin/settings",json=settings,headers=self.auth).status_code,200)
        project["coverImage"]="auto"
        self.assertEqual(self.client.put("/api/admin/projects/p1",json=project,headers=self.auth).status_code,200)
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,409)
        settings["heroImage"]="hero"
        self.assertEqual(self.client.put("/api/admin/settings",json=settings,headers=self.auth).status_code,200)
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,204)
        self.assertEqual(self.client.put("/api/admin/settings",json={**settings,"heroImage":key},headers=self.auth).status_code,422)
        self.assertEqual(self.client.put("/api/admin/projects/p1",json={**project,"coverImage":key},headers=self.auth).status_code,422)

    def test_restart_and_quota(self):
        key=self.upload()
        with TestClient(create_app(self.path,self.token),base_url="http://localhost") as other:
            self.assertEqual(other.get("/api/admin/media/"+key,headers=self.auth).status_code,200)
        from unittest.mock import patch
        with patch("backend.media.MAX_COUNT",1):
            self.assertEqual(self.client.post("/api/admin/media",content=self.image,headers=self.headers).status_code,409)

    def test_gallery_reference_lifecycle(self):
        key=self.upload()
        project=self.client.get("/api/projects/the-canopy").json()
        project.pop("id")
        project.update(gallery=[key,"interior"],status="draft",propertyType="Residential",developmentStage="Concept",extendedDescription="A fictional design.",highlights=["Garden setting"])
        self.assertEqual(self.client.put("/api/admin/projects/p1",json=project,headers=self.auth).status_code,200)
        self.assertEqual(self.client.get("/api/media/"+key).status_code,404)
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,409)
        project["status"]="published"
        self.assertEqual(self.client.put("/api/admin/projects/p1",json=project,headers=self.auth).status_code,200)
        self.assertEqual(self.client.get("/api/media/"+key).status_code,200)
        page=self.client.get("/projects/the-canopy").text
        self.assertIn("Garden setting",page)
        self.assertIn("Residential",page)
        self.assertIn('src="/api/media/'+key+'"',page)
        with TestClient(create_app(self.path,self.token),base_url="http://localhost") as other:
            self.assertEqual(other.get("/api/projects/the-canopy").json()["gallery"],[key,"interior"])
        for invalid in [{"gallery":[key,key]},{"gallery":["upload-"+"0"*32]},{"highlights":["x"*101]},{"propertyType":"Unknown"}]:
            self.assertEqual(self.client.put("/api/admin/projects/p1",json={**project,**invalid},headers=self.auth).status_code,422)
        project["gallery"]=[]
        self.assertEqual(self.client.put("/api/admin/projects/p1",json=project,headers=self.auth).status_code,200)
        self.assertEqual(self.client.delete("/api/admin/media/"+key,headers=self.auth).status_code,204)
