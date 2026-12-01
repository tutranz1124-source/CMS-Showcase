"""Read-only deployed Pages audit. No credentials or shared content writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from playwright.sync_api import expect, sync_playwright
from browser_audit import PAGE_CHECK
from browser_smoke import ROOT

sys.path.insert(0, str(ROOT))
from scripts.build_pages import build

BASE = "https://tutranz1124-source.github.io/CMS-Showcase/"
OUTPUT = ROOT / "live-audit-results"
ENGINES = ("chromium", "firefox", "webkit")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def deployed_bytes(name, revision):
    # Cache-busting query for the byte comparison; normal UI loads below use
    # the actual versioned asset URLs in the deployed HTML.
    url = BASE + name + "?verify=" + revision
    opener = build_opener(NoRedirect())
    with opener.open(Request(url, headers={"Cache-Control":"no-cache", "User-Agent":"FORM-FIELD-release-audit/1"}), timeout=15) as response:
        require(response.status == 200 and response.geturl() == url, "Unexpected response: " + name)
        data = response.read(512 * 1024 + 1)
        require(len(data) <= 512 * 1024, "Unexpected asset size: " + name)
        return data


def check_deployment(revision):
    with tempfile.TemporaryDirectory() as temp:
        package = Path(temp) / "expected"
        build(package)
        assets = {path.relative_to(package).as_posix():path.read_bytes()
                  for path in package.rglob("*") if path.is_file() and path.name != ".nojekyll"}
        # Wait for branch-based Pages to catch up, without changing its config.
        deadline = time.monotonic() + 180
        sentinels = ("index.html", "app.js", "styles.css")
        while True:
            try:
                if all(deployed_bytes(name, revision) == assets[name] for name in sentinels):
                    break
            except (URLError, TimeoutError, OSError):
                pass
            if time.monotonic() >= deadline:
                raise RuntimeError("Live Pages did not match the checked-out application within the bounded check window")
            time.sleep(5)
        results = {}
        for name, expected in sorted(assets.items()):
            actual = deployed_bytes(name, revision)
            require(actual == expected, "Deployed asset differs: " + name)
            results[name] = {"bytes":len(actual),"sha256":hashlib.sha256(actual).hexdigest()}
        require(deployed_bytes("", revision) == assets["index.html"], "Root URL differs from the expected index")
        return results, assets


def browser_audit(engine, browser, assets, report):
    for width in (375, 1440):
        context = browser.new_context(viewport={"width":width,"height":900}, reduced_motion="reduce",
                                      service_workers="block")
        failures, external, errors = [], [], []
        origin = urlsplit(BASE).netloc
        prefix = urlsplit(BASE).path

        def intercept(route):
            req = route.request
            url = urlsplit(req.url)
            if url.scheme not in ("http","https"):
                route.continue_()
            elif (url.scheme != "https" or url.netloc != origin or
                  not url.path.startswith(prefix) or req.method not in ("GET","HEAD")):
                external.append(req.method + " " + url.netloc + url.path)
                route.abort()
            else:
                route.continue_()

        context.route("**/*", intercept)
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("requestfailed", lambda req: failures.append(req.method+" "+urlsplit(req.url).path))
        page.on("response", lambda response: failures.append(str(response.status)+" "+urlsplit(response.url).path)
                if response.status >= 400 else None)

        def check(view):
            result = page.evaluate(PAGE_CHECK)
            require(result["mainCount"] == 1 and result["headingCount"] == 1, engine+" "+view+": heading/main")
            for key in ("unnamedControls","unnamedActions","duplicateIds"):
                require(not result[key], engine+" "+view+": "+key)
            require(result["missingAlt"] == 0 and result["horizontalOverflow"] == 0,
                    engine+" "+view+": image label or overflow")
            report["views"].append({"engine":engine,"view":view,"viewport":width,**result})
            if engine == "chromium" and view in ("home","property","overview","projects","settings"):
                page.evaluate("window.scrollTo(0,0)")
                page.screenshot(path=str(OUTPUT/f"{view}-{width}.png"), animations="disabled")
        try:
            page.goto(BASE, wait_until="load", timeout=30000)
            expect(page.locator('meta[name="cms-mode"]')).to_have_attribute("content","demo")
            expect(page.locator("#cards .property")).to_have_count(2)
            expected_photo = "hero-640.webp" if width <= 680 else "hero-1280.webp"
            background = page.locator(".hero-image").evaluate("(el) => getComputedStyle(el).backgroundImage")
            require("/photos/"+expected_photo in background, "Responsive hero background not selected")
            decoded = page.evaluate("""async name => {
              const image = new Image();
              image.src = new URL('./photos/'+name, location.href).href;
              await image.decode();
              return image.naturalWidth > 0;
            }""", expected_photo)
            require(decoded, "Live hero image could not be decoded")
            check("home")
            page.locator("#cards .property-copy a").first.click()
            expect(page.locator("#detail-content h1")).to_be_visible()
            expect(page.locator(".detail-gallery figure")).to_have_count(2)
            check("property")
            page.locator('.topbar nav a[href="#admin"]').click()
            expect(page.locator("#rows")).to_be_visible()
            for view in ("overview","projects","campaigns","settings","leads"):
                page.locator("#"+view+"-tab").click()
                expect(page.locator("#"+view+"-admin")).to_be_visible()
                expect(page.locator("#"+view+"-tab")).to_have_attribute("aria-current","page")
                check(view)
            page.goto(BASE+"landing-demo.html", wait_until="load", timeout=30000)
            check("landing")
            require(not external, engine+": external or write requests: "+str(external))
            require(not failures, engine+": failed resources: "+str(failures))
            require(not errors, engine+": JavaScript errors: "+str(errors))
            print(f"PASS: {engine} {width}px, eight live views, responsive hero decoded", flush=True)
        finally:
            context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    require(re.fullmatch(r"[0-9a-f]{40}", args.revision), "Expected full source SHA")
    OUTPUT.mkdir(exist_ok=False)
    report = {"sourceRevision":args.revision,"url":BASE,"passed":False,"assets":{},"views":[],
              "scope":"Live asset parity and automated desktop/mobile browser checks; no manual visual certification."}
    try:
        report["assets"], assets = check_deployment(args.revision)
        print(f"PASS: {len(assets)} deployed assets match the allowlisted local package", flush=True)
        with sync_playwright() as playwright:
            for engine in ENGINES:
                browser = getattr(playwright, engine).launch()
                try:
                    browser_audit(engine, browser, assets, report)
                finally:
                    browser.close()
        report["passed"] = True
    finally:
        (OUTPUT/"live-report.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
