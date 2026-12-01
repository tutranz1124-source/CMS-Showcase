import json
"""End-to-end smoke tests for both editions using isolated temporary storage.

Run after installing backend/requirements-dev.txt and playwright, then
python -m playwright install chromium
python tests/browser_smoke.py
"""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def start_server(test, module, args, env=None):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    command = [sys.executable, "-m", module, *[str(a).replace("{port}", str(port)) for a in args]]
    proc = subprocess.Popen(command, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)

    def stop():
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

    test.addCleanup(stop)
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        if proc.poll() is not None:
            raise RuntimeError(f"{module} exited with {proc.returncode}")
        try:
            with urlopen(url, timeout=1):
                return url
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"{module} did not start")


class BrowserSmoke(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.browser = self.pw.chromium.launch()
        self.addCleanup(self.browser.close)
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 900})
        self.addCleanup(self.context.close)
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))

    def admin(self, url):
        self.page.goto(url + "/#admin")
        expect(self.page.locator("#rows")).to_be_visible()

    def create_property(self, title):
        page = self.page
        page.locator("#add").click()
        page.locator('#editor [name="title"]').fill(title)
        page.locator('#editor [name="location"]').fill("Fictional district")
        page.locator('#editor [name="description"]').fill("Sample property for regression tests.")
        page.locator('#editor [name="status"]').select_option("published")
        page.locator('#editor [name="coverImage"]').select_option("interior")
        page.locator('#editor [name="coverAlt"]').fill("Sample interior")
        page.locator(".property-content-fields summary").click()
        page.locator('#editor [name="propertyType"]').select_option("Residential")
        page.locator('#editor [name="developmentStage"]').select_option("Concept")
        page.locator('#editor [name="extendedDescription"]').fill("A fictional design study.")
        page.locator('#editor [name="highlights"]').fill("Garden setting\nNatural materials")
        page.locator('#editor [name="gallery1"]').select_option("hero")
        expect(page.locator("#cover-preview")).to_have_class("media-preview art-interior")
        page.locator('#editor button[type="submit"]').click()
        expect(page.locator("#rows").get_by_text(title, exact=True)).to_be_visible()

    def assert_mobile(self):
        self.page.set_viewport_size({"width": 375, "height": 812})
        self.page.wait_for_function("document.documentElement.scrollWidth <= innerWidth")

    def assert_workspace_responsive(self):
        # Exercise all five views at a narrow phone, tablet and desktop width.
        page = self.page
        original = page.viewport_size
        for width in (320, 768, 1024, 1440):
            page.set_viewport_size({"width": width, "height": 900})
            for name in ("overview", "projects", "campaigns", "settings", "leads"):
                page.locator("#"+name+"-tab").click()
                expect(page.locator("#"+name+"-admin")).to_be_visible()
                expect(page.locator("#"+name+"-tab")).to_have_attribute("aria-current","page")
                self.assertEqual(page.locator("main:visible").count(),1)
                page.wait_for_function("document.documentElement.scrollWidth <= innerWidth")
        page.set_viewport_size(original)

    def test_static_edition(self):
        # Test the exact allowlisted package at a GitHub project-site subpath.
        webroot = Path(self.temp.name) / "webroot"
        packaged = webroot / "CMS-Showcase"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_pages.py"), str(packaged)], check=True, cwd=ROOT)
        url = start_server(self, "http.server", ["{port}", "--bind", "127.0.0.1", "--directory", str(webroot)]) + "/CMS-Showcase"
        # Block third-party photos; the packaged site must use its own assets.
        self.context.route("https://images.pexels.com/**", lambda route: route.abort())
        self.page.goto(url + "/#project/the-canopy")
        expect(self.page.locator(".detail-highlights")).to_contain_text("Landscape-led residential concept")
        expect(self.page.locator(".detail-gallery figure")).to_have_count(2)
        self.admin(url)
        self.page.locator(".demo-guide-link").click()
        self.page.locator("#demo-guide summary").click()
        expect(self.page.locator(".demo-guide-steps li")).to_have_count(5)
        expect(self.page.locator(".demo-guide-steps")).to_be_visible()
        self.page.locator(".demo-guide-steps a").first.click()
        expect(self.page.locator("#projects-admin")).to_be_visible()
        self.create_property("Browser Smoke Property")
        self.page.reload()
        expect(self.page.locator("#rows").get_by_text("Browser Smoke Property", exact=True)).to_be_visible()
        self.page.locator("#project-search").fill("Browser Smoke Property")
        expect(self.page.locator("#rows .record:visible")).to_have_count(1)
        self.page.locator("#project-filter").select_option("draft")
        expect(self.page.locator("#project-no-results")).to_be_visible()
        self.page.locator("#project-filter").select_option("all")
        self.page.locator("#rows .record:visible button").click()
        expect(self.page.locator("#rows .record-selected")).to_have_count(1)
        self.page.locator("#project-search").fill("")
        self.page.locator('.topbar nav a[href="#public"]').click()
        expect(self.page.locator(".site-footer")).to_be_visible()
        expect(self.page.locator("#cards").get_by_role("heading", name="Browser Smoke Property")).to_be_visible()
        expect(self.page.locator("#cards .art-interior[aria-label=\"Sample interior\"]")).to_have_count(1)
        background = self.page.locator(".hero-image").evaluate("(el) => getComputedStyle(el).backgroundImage")
        self.assertNotIn("images.pexels.com", background)
        self.assertIn("/photos/hero-1280.webp", background)
        self.assertIn("architecture-canopy.svg", background)
        self.assertTrue(self.page.evaluate("""async () => { const url = new URL("./photos/hero-1280.webp", location.href); const image = new Image(); image.src = url.href; await image.decode(); return image.naturalWidth > 0; }"""))
        hero_curve = self.page.locator(".hero-image").evaluate("(el) => parseFloat(getComputedStyle(el).borderTopRightRadius)")
        self.assertGreater(hero_curve, 20)
        card_curve = self.page.locator("#cards .property-art").first.evaluate("(el) => parseFloat(getComputedStyle(el).borderTopRightRadius)")
        self.assertGreater(card_curve, 20)
        card_background = self.page.locator("#cards .property-art").first.evaluate("(el) => getComputedStyle(el).backgroundImage")
        self.assertIn("/photos/canopy-1280.webp", card_background)
        self.assertNotEqual(background, card_background)
        self.assertEqual(self.page.locator("#public .cinematic-hero").count(), 1)
        expect(self.page.locator("#hero-projects a")).to_have_count(3)
        self.assertEqual(self.page.locator("#hero-projects a").first.get_attribute("href"), self.page.locator("#cards .property-copy a").first.get_attribute("href"))
        expect(self.page.locator("#hero-projects a").get_by_text("Browser Smoke Property", exact=True)).to_be_visible()
        expect(self.page.locator("#hero-projects a").get_by_text("Studio Quarter", exact=True)).to_have_count(0)
        self.assertEqual(self.page.locator("#cards .project-index").count(), self.page.locator("#cards .property").count())
        expect(self.page.locator(".habitat-intro .habitat-image")).to_be_visible()
        intro_background = self.page.locator(".habitat-image").evaluate("(el) => getComputedStyle(el).backgroundImage")
        self.assertIn("/photos/interior-1280.webp", intro_background)
        self.page.set_viewport_size({"width":375,"height":812})
        self.assertIn("/photos/hero-640.webp", self.page.locator(".hero-image").evaluate("(el) => getComputedStyle(el).backgroundImage"))
        self.assertTrue(self.page.evaluate("""async () => { const image = new Image(); image.src = new URL("./photos/hero-640.webp", location.href).href; await image.decode(); return image.naturalWidth > 0; }"""))
        self.page.set_viewport_size({"width":1280,"height":900})
        self.assertIn("architecture-meridian.svg", intro_background)
        layout = self.page.locator("#cards .property").first.evaluate("(el) => getComputedStyle(el).gridTemplateColumns")
        self.assertEqual(len(layout.split()), 2)
        self.assert_mobile()
        self.page.set_viewport_size({"width": 1280, "height": 900})
        self.page.locator('.topbar nav a[href="#projects"]').click()
        expect(self.page.locator("#projects")).to_be_focused()
        expect(self.page.locator('.topbar nav a[href="#projects"]')).to_have_attribute("aria-current", "page")
        self.page.wait_for_function("Math.abs(document.querySelector('#projects').getBoundingClientRect().top - 24) < 8")
        expect(self.page.locator(".habitat-intro")).to_have_class("collection-header habitat-intro motion-revealed")
        self.page.go_back()
        expect(self.page.locator('.topbar nav a[href="#public"]')).to_have_attribute("aria-current", "page")
        self.page.locator('.topbar nav a[href="#projects"]').click()
        self.page.locator("#cards .property-copy a").first.click()
        expect(self.page.locator("#project-detail")).to_be_focused()
        expect(self.page.locator("#detail-content .detail-description")).to_be_visible()
        self.page.locator("#skip-content").focus()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#project-detail")).to_be_focused()
        self.assert_mobile()
        self.page.set_viewport_size({"width": 1280, "height": 900})
        self.page.locator('.topbar nav a[href="#public"]').click()
        self.page.emulate_media(reduced_motion="reduce")
        self.assertEqual(self.page.locator(".hero-image").evaluate("(el) => getComputedStyle(el).animationName"), "none")
        self.assertEqual(self.page.locator(".hero-bottom").evaluate("(el) => getComputedStyle(el).animationName"), "none")
        self.assertEqual(self.page.locator(".habitat-copy").evaluate("(el) => getComputedStyle(el).opacity"), "1")
        self.page.locator('.topbar a[href="#consultation"]').click()
        form_curve = self.page.locator(".consultation-panel").evaluate("(el) => parseFloat(getComputedStyle(el).borderTopLeftRadius)")
        self.assertGreaterEqual(form_curve, 20)
        self.assert_mobile()
        self.page.locator('#lead-form button[type="submit"]').click()
        expect(self.page.locator("#lead-feedback")).to_contain_text("Sample enquiry saved")
        self.page.locator(".lead-workspace-link").click()
        expect(self.page.locator("#leads-admin")).to_be_visible()
        expect(self.page.locator("#lead-rows .lead-entry")).to_have_count(1)
        self.assert_mobile()
        self.page.locator("#overview-tab").click()
        expect(self.page.locator("#overview-stats .business-stat")).to_have_count(4)
        with self.page.expect_download() as info:
            self.page.locator("#export-content").click()
        data = json.loads(Path(info.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(data["version"],1)
        self.assertEqual(len(data["projects"]),4)
        self.assertEqual(data["requiredMedia"],[])
        self.assertNotIn("leads",data)
        self.assertTrue(any(p["status"]=="draft" for p in data["projects"]))
        self.page.locator("#import-tools summary").click()
        before = self.page.evaluate("JSON.stringify(localStorage)")
        data["projects"][0]["title"] = "Preview-only title"
        data["site"]["brand"] = "Preview-only brand"
        self.page.locator("#import-file").set_input_files({"name":"content.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
        self.page.locator("#preview-import").click()
        expect(self.page.locator("#import-preview")).to_contain_text("1 changed")
        expect(self.page.locator("#import-preview")).to_contain_text("Website fields changed: brand")
        self.assertEqual(self.page.evaluate("JSON.stringify(localStorage)"),before)
        self.page.once("dialog",lambda dialog:dialog.dismiss())
        self.page.locator("#apply-import").click()
        self.assertEqual(self.page.evaluate("JSON.stringify(localStorage)"),before)
        self.page.locator("#clear-import-preview").click()
        expect(self.page.locator("#import-preview")).to_be_hidden()
        expect(self.page.locator("#overview-recent")).to_contain_text("Property information")
        self.page.locator("#campaigns-tab").click()
        expect(self.page.locator("#campaign-rows .campaign-entry")).to_have_count(4)
        self.page.locator('#campaign-builder [name="projectId"]').select_option("p1")
        self.page.locator('#campaign-builder [name="utm_campaign"]').fill("smoke-campaign")
        self.page.locator('#campaign-builder button[type="submit"]').click()
        expect(self.page.locator("#campaign-result")).to_be_visible()
        self.assertIn("utm_campaign=smoke-campaign", self.page.locator("#campaign-url").input_value())
        self.page.locator("#campaign-test").click()
        expect(self.page.locator('#lead-form [name="projectId"]')).to_have_value("p1")
        self.page.locator('#lead-form button[type="submit"]').click()
        expect(self.page.locator("#lead-feedback")).to_contain_text("Sample enquiry saved")
        self.page.locator(".lead-workspace-link").click()
        expect(self.page.locator("#lead-rows .lead-entry")).to_have_count(2)
        with self.page.expect_download() as info:
            self.page.locator("#export-leads").click()
        report = Path(info.value.path()).read_text(encoding="utf-8-sig")
        self.assertIn("projectTitleAtSubmission",report)
        self.assertIn("smoke-campaign",report)
        self.page.locator("#campaigns-tab").click()
        expect(self.page.locator('#campaign-rows [data-project-id="p1"]')).to_contain_text("1 tagged enquiries")
        self.assert_mobile()
        self.page.locator("#settings-tab").click()
        title = self.page.locator('#site-editor [name="heroTitle"]')
        original_title = title.input_value()
        title.fill("A preview only")
        expect(self.page.locator("#site-dirty")).to_have_text("Unsaved changes")
        expect(self.page.locator("#site-preview-content .preview-copy h3")).to_have_text("A preview only")
        self.page.locator("#site-preview-content .preview-photo").evaluate("(el) => el.dataset.identity = \"preserved\"")
        title.fill("A preview only again")
        expect(self.page.locator("#site-preview-content .preview-photo")).to_have_attribute("data-identity","preserved")
        self.assertEqual(self.page.locator("#hero-title").text_content(), original_title)
        self.page.locator("#site-discard").click()
        expect(title).to_have_value(original_title)
        expect(self.page.locator("#site-dirty")).to_have_text("No unsaved changes")
        title.fill("A saved headline")
        self.page.locator('#site-editor [name="sectionOrder"]').select_option("consultation-first")
        self.page.locator('#site-editor [name="heroPreviews"]').select_option("hide")
        self.page.locator('#site-editor [name="collectionArtwork"]').select_option("hide")
        self.page.locator('#site-editor button[type="submit"]').click()
        expect(self.page.locator("#site-dirty")).to_have_text("No unsaved changes")
        self.page.reload()
        expect(title).to_have_value("A saved headline")
        self.page.locator('.topbar nav a[href="#public"]').click()
        expect(self.page.locator("#hero-title")).to_have_text("A saved headline")
        expect(self.page.locator("#hero-projects")).to_be_hidden()
        expect(self.page.locator("#collection-artwork")).to_be_hidden()
        self.assertTrue(self.page.evaluate("document.querySelector('#consultation').nextElementSibling.id === 'projects'"))
        expect(self.page.locator("#lead-form")).to_be_visible()
        self.assert_mobile()
        self.page.locator('.topbar nav a[href="#admin"]').click()
        self.assert_workspace_responsive()
        self.page.goto(url + "/landing-demo.html")
        self.page.get_by_role("link", name="Skip to content").focus()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#main-content")).to_be_focused()
        self.assert_mobile()
        self.assertEqual(self.errors, [])
        for private_path in ["/backend/main.py", "/README.md", "/tests/browser_smoke.py", "/.github/workflows/verify.yml"]:
            self.assertEqual(self.context.request.get(url + private_path).status, 404)

    def test_static_content_replacement(self):
        webroot = Path(self.temp.name) / "site"
        subprocess.run([sys.executable,str(ROOT/"scripts/build_pages.py"),str(webroot)],check=True,cwd=ROOT)
        url = start_server(self,"http.server",["{port}","--bind","127.0.0.1","--directory",str(webroot)])
        page = self.page
        page.goto(url+"/#admin/overview")
        page.evaluate("""() => {
            localStorage.setItem("form-field.cms.v1", JSON.stringify([{id:"p1",title:"Legacy property",location:"Fictional",description:"Example",status:"published"}]));
            localStorage.setItem("form-field.cms.site.v1", JSON.stringify({brand:"Legacy brand"}));
        }""")
        page.reload()
        expect(page.locator("#admin-brand")).to_have_text("Legacy brand")
        with page.expect_download() as info:
            page.locator("#export-content").click()
        data=json.loads(Path(info.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(data["projects"][0]["title"],"Legacy property")
        data["projects"][0]["title"]="Imported property"
        data["site"]["brand"]="Imported brand"
        page.locator("#import-tools summary").click()
        page.locator("#import-file").set_input_files({"name":"valid.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
        page.locator("#preview-import").click()
        expect(page.locator("#apply-import")).to_be_visible()
        page.once("dialog",lambda dialog:dialog.accept())
        page.locator("#apply-import").click()
        expect(page.locator("#import-feedback")).to_contain_text("Content replaced successfully")
        page.reload()
        expect(page.locator("#admin-brand")).to_have_text("Imported brand")
        page.locator("#projects-tab").click()
        expect(page.locator("#rows")).to_contain_text("Imported property")
        self.assertEqual(page.evaluate('JSON.parse(localStorage.getItem("form-field.cms.v1"))[0].title'),"Legacy property")
        self.assertEqual(self.errors,[])

    def test_full_stack_edition(self):
        token = secrets.token_urlsafe(32)
        env = {**os.environ, "CMS_ADMIN_TOKEN": token, "CMS_DB_PATH": str(Path(self.temp.name) / "cms.sqlite3")}
        url = start_server(self, "uvicorn", ["backend.main:create_app", "--factory", "--host", "127.0.0.1", "--port", "{port}"], env)
        page = self.page
        page.goto(url + "/#admin")
        expect(page.locator("#login-panel")).to_be_visible()
        expect(page.locator("#admin-content")).to_be_hidden()
        page.locator('#login-form [name="token"]').fill(token)
        page.locator('#login-form button[type="submit"]').click()
        expect(page.locator("#rows")).to_be_visible()
        self.create_property("Local Smoke Property")
        page.locator("#settings-tab").click()
        expect(page.locator("#media-file")).to_be_visible()
        from io import BytesIO
        from PIL import Image
        buffer = BytesIO()
        Image.new("RGB", (64, 64), "olive").save(buffer, format="PNG")
        page.locator("#media-file").set_input_files({"name":"smoke.png","mimeType":"image/png","buffer":buffer.getvalue()})
        page.locator("#media-upload button").click()
        expect(page.locator("#media-feedback")).to_contain_text("Image uploaded")
        expect(page.locator("#uploaded-media .media-tile")).to_have_count(1)
        # Simulate a second authorized client deleting an image selected in an
        # unsaved editor, then refreshing the catalog through another upload.
        old_key = page.locator('#site-editor [name="heroImage"] option').filter(has_text="smoke.png").get_attribute("value")
        page.locator('#site-editor [name="heroImage"]').select_option(old_key)
        expect(page.locator("#site-preview-content .preview-photo img")).to_have_attribute("src", "/api/admin/media/"+old_key)
        self.assertEqual(page.request.delete(url+"/api/admin/media/"+old_key, headers={"Authorization":"Bearer "+token}).status,204)
        page.locator("#media-file").set_input_files({"name":"replacement.png","mimeType":"image/png","buffer":buffer.getvalue()})
        page.locator("#media-upload button").click()
        expect(page.locator("#uploaded-media")).to_contain_text("replacement.png")
        expect(page.locator('#site-editor [name="heroImage"]')).to_have_attribute("aria-invalid","true")
        expect(page.locator('#site-editor [name="heroImage"]')).to_have_value(old_key)
        page.locator('#site-editor button[type="submit"]').click()
        expect(page.locator("#site-feedback")).to_contain_text("unavailable")
        self.assertEqual(page.request.get(url+"/api/settings").json()["heroImage"],"hero")
        page.locator("#site-discard").click()
        expect(page.locator('#site-editor [name="heroImage"]')).to_have_value("hero")
        page.locator('#site-editor [name="consultationTitle"]').fill("Local preview title")
        expect(page.locator("#site-dirty")).to_have_text("Unsaved changes")
        expect(page.locator("#site-preview-content")).to_contain_text("Local preview title")
        page.locator('#site-editor button[type="submit"]').click()
        expect(page.locator("#site-dirty")).to_have_text("No unsaved changes")
        page.locator("#projects-tab").click()
        page.get_by_role("button", name="Edit Local Smoke Property", exact=True).click()
        key = page.locator('#editor [name="coverImage"] option').filter(has_text="replacement.png").get_attribute("value")
        self.assertTrue(key.startswith("upload-"))
        page.locator('#editor [name="coverImage"]').select_option(key)
        expect(page.locator("#cover-preview img")).to_have_attribute("src", "/api/admin/media/"+key)
        page.locator('#editor button[type="submit"]').click()
        expect(page.locator("#feedback")).to_contain_text("Property saved")
        page.reload()
        expect(page.locator("#rows").get_by_text("Local Smoke Property", exact=True)).to_be_visible()
        response = page.goto(url + "/projects/local-smoke-property")
        self.assertEqual(response.status, 200)
        expect(page.get_by_role("heading", name="Local Smoke Property")).to_be_visible()
        page.get_by_role("link", name="Skip to content").focus()
        page.keyboard.press("Enter")
        expect(page.locator("#main-content")).to_be_focused()
        expect(page.locator('.detail-art[aria-label="Sample interior"] img')).to_have_attribute("src", "/api/media/"+key)
        page.wait_for_function("document.querySelector('.detail-art img').naturalWidth > 0")
        expect(page.locator(".detail-highlights")).to_contain_text("Garden setting")
        expect(page.locator(".detail-gallery figure")).to_have_count(1)
        page.get_by_role("link", name="Request sample consultation").click()
        expect(page.locator('#lead-form [name="projectId"]')).not_to_have_value("")
        page.locator('#lead-form button[type="submit"]').click()
        expect(page.locator("#lead-feedback")).to_contain_text("Sample enquiry saved")
        page.locator(".lead-workspace-link").click()
        expect(page.locator("#leads-admin")).to_be_visible()
        expect(page.locator("#lead-rows .lead-entry")).to_have_count(1)
        page.locator("#lead-rows select").select_option("contacted")
        page.locator("#lead-rows textarea").fill("Synthetic note")
        page.locator("#lead-rows button").click()
        expect(page.locator("#lead-admin-feedback")).to_contain_text("Lead updated")
        page.locator("#overview-tab").click()
        expect(page.locator("#overview-recent")).to_contain_text("contacted")
        with page.expect_download() as info:
            page.locator("#export-content").click()
        data = json.loads(Path(info.value.path()).read_text(encoding="utf-8"))
        self.assertEqual(len(data["projects"]),4)
        self.assertIn(key,data["requiredMedia"])
        original = json.loads(json.dumps(data))
        page.locator("#import-tools summary").click()
        data["site"]["brand"] = "Preview-only local brand"
        missing = "upload-" + "0"*32
        data["site"]["heroImage"] = missing
        data["requiredMedia"] = sorted(set(data["requiredMedia"]+[missing]))
        page.locator("#import-file").set_input_files({"name":"content.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
        page.locator("#preview-import").click()
        expect(page.locator("#import-preview")).to_contain_text("Blocked: 1 uploaded image reference")
        expect(page.locator("#import-preview")).to_contain_text(missing)
        expect(page.locator("#apply-import")).to_have_count(0)
        page.locator("#clear-import-preview").click()
        expect(page.locator("#import-preview")).to_be_hidden()
        original["site"]["brand"] = "Imported local brand"
        page.locator("#import-file").set_input_files({"name":"valid.json","mimeType":"application/json","buffer":json.dumps(original).encode()})
        page.locator("#preview-import").click()
        expect(page.locator("#apply-import")).to_be_visible()
        page.once("dialog",lambda dialog:dialog.accept())
        page.locator("#apply-import").click()
        expect(page.locator("#import-feedback")).to_contain_text("Content replaced successfully")
        expect(page.locator("#admin-brand")).to_have_text("Imported local brand")
        page.locator("#revision-load").click()
        expect(page.locator("#revision-list")).to_contain_text("Website settings")
        page.locator("#revision-list button").first.click()
        expect(page.locator("#revision-detail")).to_contain_text("Imported local brand")
        page.get_by_role("button",name="Review restore before",exact=True).click()
        expect(page.locator("#revision-detail")).to_contain_text("Recovery preview")
        page.once("dialog",lambda dialog:dialog.accept())
        page.locator("#restore-revision").click()
        expect(page.locator("#revision-feedback")).to_contain_text("Historical content restored")
        expect(page.locator("#admin-brand")).not_to_have_text("Imported local brand")
        page.locator("#revision-load").click()
        expect(page.locator("#revision-list .revision-entry").first).to_contain_text("restore")
        page.locator("#leads-tab").click()
        with page.expect_download() as info:
            page.locator("#export-leads").click()
        self.assertIn("Synthetic note",Path(info.value.path()).read_text(encoding="utf-8-sig"))
        page.locator("#campaigns-tab").click()
        expect(page.locator("#campaign-rows .campaign-entry")).to_have_count(4)
        self.assert_mobile()
        self.assert_workspace_responsive()
        page.locator("#logout").click()
        expect(page.locator("#login-panel")).to_be_visible()
        expect(page.locator("#admin-content")).to_be_hidden()
        expect(page.locator("#revision-list")).to_be_empty()
        expect(page.locator("#revision-detail")).to_be_hidden()
        self.assertEqual(page.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('form-field.cms.'))"), [])
        self.assertEqual(self.errors, [])

    def test_local_stale_editor(self):
        token=secrets.token_urlsafe(32)
        env={**os.environ,"CMS_ADMIN_TOKEN":token,"CMS_DB_PATH":str(Path(self.temp.name)/"stale.sqlite3")}
        url=start_server(self,"uvicorn",["backend.main:create_app","--factory","--host","127.0.0.1","--port","{port}"],env)
        page=self.page
        page.goto(url+"/#admin")
        page.locator('#login-form [name="token"]').fill(token)
        page.locator('#login-form button[type="submit"]').click()
        expect(page.locator("#rows")).to_be_visible()
        page.get_by_role("button",name="Edit The Canopy",exact=True).click()
        title=page.locator('#editor [name="title"]')
        title.fill("Unsaved browser edit")
        auth={"Authorization":"Bearer "+token}
        record=page.request.get(url+"/api/admin/projects",headers=auth).json()[0]
        record.pop("id")
        record["title"]="Concurrent saved edit"
        self.assertEqual(page.request.put(url+"/api/admin/projects/p1",headers=auth,data=record).status,200)
        page.locator('#editor button[type="submit"]').click()
        expect(page.locator("#feedback")).to_contain_text("Saved content changed")
        expect(title).to_have_value("Unsaved browser edit")
        expect(page.locator("#project-dirty")).to_have_text("Unsaved changes")
        self.assertEqual(page.request.get(url+"/api/projects/the-canopy").json()["title"],"Concurrent saved edit")
        self.assertEqual(self.errors,[])


if __name__ == "__main__":
    unittest.main(verbosity=2)
