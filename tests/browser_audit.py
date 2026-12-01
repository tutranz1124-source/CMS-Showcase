"""Repeatable, bounded Chromium audit. External photography is intentionally blocked.

Run from the repository root: python tests/browser_audit.py
This is a targeted regression audit, not Lighthouse or WCAG certification.
"""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
from browser_smoke import ROOT, start_server

REPORT = {"scope": "Chromium; external requests blocked; synthetic records only", "pages": [], "budgets": {}}
OUTPUT = ROOT / "audit-results" / "browser-audit.json"
PACKAGE_LIMIT = 256 * 1024  # HTML/CSS/JS/SVG shell
PHOTO_LIMIT = 1500 * 1024
CSS_LIMIT = 96 * 1024
SCRIPT_LIMIT = 96 * 1024

# These checks cover native controls and navigation, not the entire accessibility tree.
PAGE_CHECK = """() => {
  const visible = el => el.getClientRects().length > 0 &&
    !el.closest('[hidden]') && getComputedStyle(el).visibility !== 'hidden';
  const main = [...document.querySelectorAll('main')].filter(visible);
  const controls = [...document.querySelectorAll('input:not([type=hidden]), select, textarea')].filter(visible);
  const names = el => Boolean(el.getAttribute('aria-label')?.trim() ||
    (el.getAttribute('aria-labelledby') || '').split(/\s+/).filter(Boolean).some(id => document.getElementById(id)?.textContent.trim()) ||
    [...(el.labels || [])].some(label => label.textContent.trim()));
  const links = [...document.querySelectorAll('a[href],button')].filter(visible);
  const ids = [...document.querySelectorAll('[id]')].map(el => el.id);
  const resources = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).origin === location.origin);
  const navigation = performance.getEntriesByType('navigation')[0];
  const metrics = {
    mainCount:main.length,
    headingCount:main.flatMap(el => [...el.querySelectorAll('h1')].filter(visible)).length,
    unnamedControls:controls.filter(el => !names(el)).map(el => el.name || el.id || el.tagName),
    unnamedActions:links.filter(el => !names(el) && !el.textContent.trim()).map(el => el.id || el.tagName),
    missingAlt:[...document.querySelectorAll('img')].filter(el => visible(el) && !el.hasAttribute('alt')).length,
    duplicateIds:ids.filter((id,index) => ids.indexOf(id)!==index),
    horizontalOverflow:Math.max(0,document.documentElement.scrollWidth-innerWidth),
    viewport:innerWidth,
    localResourceEntries:resources.length,
    localDecodedBytes:resources.reduce((sum,entry)=>sum+entry.decodedBodySize,0),
    documentDecodedBytes:navigation?.decodedBodySize || 0,
    domContentLoadedMs:Math.round(navigation?.domContentLoadedEventEnd || 0),
    domNodes:document.querySelectorAll('*').length
  };
  return metrics;
}"""


class BrowserAudit(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.browser = self.pw.chromium.launch()
        self.addCleanup(self.browser.close)

    def audit_context(self, url, mode):
        context = self.browser.new_context(viewport={"width":1280,"height":900},
                                           reduced_motion="reduce")
        self.addCleanup(context.close)
        external = []
        origin = urlsplit(url).netloc
        def intercept(route):
            target = urlsplit(route.request.url)
            if target.scheme in ("http","https") and target.netloc != origin:
                external.append(target.netloc)
                route.abort()
            else:
                route.continue_()
        context.route("**/*", intercept)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        return page, external, errors

    def check_page(self, page, name, mode):
        for width in (320, 768, 1440):
            page.set_viewport_size({"width":width,"height":900})
            page.wait_for_function("document.querySelectorAll('main:not([hidden])').length === 1")
            result = page.evaluate(PAGE_CHECK)
            REPORT["pages"].append({"edition":mode,"view":name,**result})
            # Selected real browser captures, never the login form or private records.
            # Keep a small reproducible set, not 54 full-page images.
            selected = {
                "static": {"home", "property", "overview", "projects", "campaigns", "settings"},
                "local": {"home", "/projects/the-canopy", "overview", "settings"},
            }
            if width in (320, 1440) and name in selected.get(mode, set()):
                filename = name.strip("/").replace("/", "-")
                folder = OUTPUT.parent / "screenshots"
                folder.mkdir(parents=True, exist_ok=True)
                page.evaluate("window.scrollTo(0, 0)")
                page.screenshot(path=str(folder / f"{mode}-{filename}-{width}.png"),
                                animations="disabled", full_page=False)
            with self.subTest(edition=mode,view=name,width=width):
                self.assertEqual(result["mainCount"],1)
                self.assertEqual(result["headingCount"],1)
                for key in ("unnamedControls","unnamedActions","duplicateIds"):
                    self.assertEqual(result[key],[],key)
                self.assertEqual(result["missingAlt"],0)
                self.assertEqual(result["horizontalOverflow"],0)

    def workspace(self, page, mode):
        for view in ("overview","projects","campaigns","settings","leads"):
            page.locator("#"+view+"-tab").click()
            expect(page.locator("#"+view+"-admin")).to_be_visible()
            self.check_page(page,view,mode)

    def test_static(self):
        package = Path(self.temp)/"CMS-Showcase"
        subprocess.run([sys.executable,str(ROOT/"scripts/build_pages.py"),str(package)],check=True,cwd=ROOT)
        files = [p for p in package.iterdir() if p.is_file()]
        sizes = {"packageBytes":sum(p.stat().st_size for p in files),
                 "cssBytes":sum(p.stat().st_size for p in files if p.suffix==".css"),
                 "scriptBytes":sum(p.stat().st_size for p in files if p.suffix==".js")}
        photo_bytes = sum(p.stat().st_size for p in (package/"photos").glob("*.webp"))
        REPORT["budgets"] = {**sizes,"photoBytes":photo_bytes,"totalWithPhotos":sizes["packageBytes"]+photo_bytes,"packageLimit":PACKAGE_LIMIT,"photoLimit":PHOTO_LIMIT,"cssLimit":CSS_LIMIT,"scriptLimit":SCRIPT_LIMIT}
        self.assertEqual(len(list((package/"photos").glob("*.webp"))),10)
        self.assertLessEqual(photo_bytes,PHOTO_LIMIT)
        self.assertLessEqual(sizes["packageBytes"],PACKAGE_LIMIT)
        self.assertLessEqual(sizes["cssBytes"],CSS_LIMIT)
        self.assertLessEqual(sizes["scriptBytes"],SCRIPT_LIMIT)
        url = start_server(self,"http.server",["{port}","--bind","127.0.0.1","--directory",self.temp])+"/CMS-Showcase/"
        page, external, errors = self.audit_context(url,"static")
        page.goto(url)
        expect(page.locator("#cards .property")).to_have_count(2)
        self.check_page(page,"home","static")
        page.locator("#cards .property-copy a").first.click()
        expect(page.locator("#detail-content h1")).to_be_visible()
        self.check_page(page,"property","static")
        page.locator('.topbar nav a[href="#admin"]').click()
        expect(page.locator("#rows")).to_be_visible()
        self.workspace(page,"static")
        page.goto(url+"landing-demo.html")
        self.check_page(page,"landing","static")
        REPORT["staticBlockedHosts"]=sorted(set(external))
        self.assertEqual(external,[])
        self.assertEqual(errors,[])

    def test_local(self):
        token = secrets.token_urlsafe(32)
        env = {**os.environ,"CMS_ADMIN_TOKEN":token,"CMS_DB_PATH":str(Path(self.temp)/"audit.sqlite3")}
        url = start_server(self,"uvicorn",["backend.main:create_app","--factory","--host","127.0.0.1","--port","{port}"],env)
        page, external, errors = self.audit_context(url,"local")
        page.goto(url+"/#admin")
        expect(page.locator("#login-panel")).to_be_visible()
        self.check_page(page,"login","local")
        page.locator('#login-form [name="token"]').fill(token)
        page.locator('#login-form button[type="submit"]').click()
        expect(page.locator("#rows")).to_be_visible()
        self.workspace(page,"local")
        page.locator('.topbar nav a[href="#public"]').click()
        expect(page.locator("#cards .property")).to_have_count(2)
        self.check_page(page,"home","local")
        for route in ("/projects/the-canopy","/campaigns/the-canopy","/landing-demo.html"):
            response=page.goto(url+route)
            self.assertEqual(response.status,200)
            self.check_page(page,route,"local")
        REPORT["localExternalHosts"]=sorted(set(external))
        self.assertEqual(external,[])
        self.assertEqual(errors,[])


if __name__ == "__main__":
    result = unittest.main(verbosity=2,exit=False).result
    REPORT["passed"]=result.wasSuccessful()
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    OUTPUT.write_text(json.dumps(REPORT,indent=2),encoding="utf-8")
    print("Audit report:",OUTPUT)
    sys.exit(0 if result.wasSuccessful() else 1)
