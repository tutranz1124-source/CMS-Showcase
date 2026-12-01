"""Exercise the packaged local CMS in an isolated directory with disposable data."""
import argparse
from contextlib import contextmanager
import hashlib
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import build_opener, HTTPCookieProcessor, ProxyHandler, Request
from zipfile import ZipFile

from build_release import build_release, verify_archive, MANIFEST


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def available_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def client():
    return build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))


def request(opener, base, path, method="GET", payload=None, headers=None, expected=200):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request_headers = {"Accept": "application/json", **(headers or {})}
    if data is not None:
        request_headers["Content-Type"] = "application/json"
    req = Request(base + path, data=data, method=method, headers=request_headers)
    try:
        with opener.open(req, timeout=5) as response:
            status, body = response.status, response.read()
    except HTTPError as error:
        with error:
            status, body = error.code, error.read()
    require(status == expected, f"{method} {path}: expected HTTP {expected}, got {status}")
    if not body:
        return None
    return json.loads(body) if path.startswith("/api/") else body


def launch_command(root, *args):
    return [sys.executable, str(root/"scripts/launch_local.py"), *map(str, args)]


def stop_process(process):
    if process.poll() is not None:
        return
    if os.name == "nt":
        # Hosted Windows runners may not have an interactive console.
        # Kill the disposable process tree; test durable committed data after restart.
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, check=False)
    else:
        os.killpg(process.pid, signal.SIGINT)
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20, check=False)
        else:
            os.killpg(process.pid, signal.SIGKILL)
        process.kill()
        process.wait(timeout=10)


@contextmanager
def running(root, db, token, env, log):
    port = available_port()
    base = f"http://127.0.0.1:{port}"
    options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(launch_command(root, "--db", db, "--port", port),
                                   cwd=root, env={**env, "CMS_ADMIN_TOKEN": token},
                                   stdout=output, stderr=subprocess.STDOUT, **options)
        try:
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                require(process.poll() is None, "Packaged launcher exited during startup")
                try:
                    health = request(client(), base, "/api/health")
                    require(health == {"status": "ok", "mode": "local-api"}, "Unexpected health response")
                    break
                except (URLError, TimeoutError, ConnectionError):
                    time.sleep(.2)
            else:
                raise RuntimeError("Packaged server did not start")
            yield base
        finally:
            stop_process(process)
    require(token not in log.read_text(encoding="utf-8", errors="replace"), "Configured token leaked to launcher logs")


def verify(revision):
    with tempfile.TemporaryDirectory(prefix="cms-operational-") as temp:
        work = Path(temp).resolve()
        release = build_release(work/"release", revision)
        archive_path = release/f"form-field-cms-local-{revision[:12]}.zip"
        checksum = hashlib.sha256(archive_path.read_bytes()).hexdigest()
        require(f"{checksum}  {archive_path.name}" in (release/"SHA256SUMS.txt").read_text(), "Archive checksum mismatch")
        root = work/"clean installation with spaces"
        with ZipFile(archive_path) as archive:
            manifest = json.loads(archive.read(MANIFEST))
            expected = set(manifest["files"])
            require(all(not name.startswith("/") and ".." not in Path(name).parts and "\\" not in name and ":" not in name for name in expected),
                    "Unsafe packaged path")
            verify_archive(archive_path, expected)
            require(manifest["sourceRevision"] == revision and manifest["edition"] == "local", "Wrong package provenance")
            archive.extractall(root)
        env = {key: value for key, value in os.environ.items()
               if not key.startswith(("CMS_", "UVICORN_")) and key not in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV")}
        # Install from the archive, not from the development checkout.
        subprocess.run(launch_command(root, "--install-only"), cwd=root, env=env, check=True, timeout=240)
        subprocess.run(launch_command(root, "--install-only"), cwd=root, env=env, check=True, timeout=60)
        require(not (root/"backend/data/cms.sqlite3").exists(), "Install-only created a database")
        print("PASS: clean extraction, dependency install and repeat preparation", flush=True)

        db = work/"user data"/"cms.sqlite3"
        token = secrets.token_urlsafe(32)
        browser = client()
        with running(root, db, token, env, work/"first.log") as base:
            request(browser, base, "/api/admin/projects", expected=401)
            html = request(browser, base, "/")
            require(b'name="cms-mode" content="local"' in html, "Wrong local frontend mode")
            origin = {"Origin": base}
            request(browser, base, "/api/auth/login", "POST", {"token":"invalid"}, origin, 401)
            session = request(browser, base, "/api/auth/login", "POST", {"token":token}, origin)
            snapshot = request(browser, base, "/api/admin/editor-state")
            csrf = {**origin, "X-CSRF-Token":session["csrfToken"]}
            project = request(browser, base, "/api/admin/projects", "POST",
                              {"title":"Operational sample","location":"Fictional","description":"Disposable test","status":"published"}, csrf, 201)
            settings = {**snapshot["site"],"brand":"Operational rehearsal"}
            request(browser, base, "/api/admin/settings", "PUT", settings, csrf, 428)
            request(browser, base, "/api/admin/settings", "PUT", settings, {**csrf,"If-Match":snapshot["siteToken"]})
            request(browser, base, "/api/leads", "POST", {"topic":"Book a viewing","projectId":project["id"]}, origin, 201)
            require(len(request(browser, base, "/api/admin/revisions")["items"]) == 2, "Expected two content revisions")
        require(db.is_file(), "Database was not persisted outside the archive")
        print("PASS: startup, authorization, conditional settings write, property and enquiry creation", flush=True)

        new_token = secrets.token_urlsafe(32)
        with running(root, db, new_token, env, work/"restart.log") as base:
            request(browser, base, "/api/auth/session", expected=401)
            request(client(), base, "/api/admin/projects", headers={"Authorization":"Bearer "+token}, expected=401)
            auth = {"Authorization":"Bearer "+new_token}
            persisted = request(client(), base, "/api/admin/editor-state", headers=auth)
            require(persisted["site"]["brand"] == "Operational rehearsal", "Settings lost after restart")
            require(any(p["id"] == project["id"] for p in persisted["projects"]), "Property lost after restart")
            require(len(request(client(), base, "/api/admin/leads", headers=auth)) == 1, "Enquiry lost after restart")
            require(len(request(client(), base, "/api/admin/revisions", headers=auth)["items"]) == 2, "History lost after restart")
        print("PASS: restart persistence and session/token invalidation", flush=True)

        backup = work/"verified backup.sqlite3"
        python = root/".venv"/("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run([str(python), "-m", "scripts.backup_db", str(db), str(backup)], cwd=root, env=env, check=True, timeout=30)
        restored = work/"restore rehearsal.sqlite3"
        restored.write_bytes(backup.read_bytes())
        with running(root, restored, new_token, env, work/"restored.log") as base:
            require(request(client(), base, "/api/settings")["brand"] == "Operational rehearsal", "Backup settings mismatch")
            require(request(client(), base, "/api/admin/editor-state", headers=auth) == persisted, "Backup content mismatch")
            require(len(request(client(), base, "/api/admin/leads", headers=auth)) == 1, "Backup enquiry mismatch")
            require(len(request(client(), base, "/api/admin/revisions", headers=auth)["items"]) == 2, "Backup history mismatch")
        print("PASS: verified backup and separate restore rehearsal", flush=True)

        blocked = work/"must-not-be-created.sqlite3"
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1",0))
            occupied.listen()
            result = subprocess.run(launch_command(root,"--db",blocked,"--port",occupied.getsockname()[1]),
                                    cwd=root,env={**env,"CMS_ADMIN_TOKEN":new_token},
                                    capture_output=True,timeout=30)
            require(result.returncode != 0 and not blocked.exists(), "Occupied port did not fail safely")
        print("PASS: occupied port fails before database creation", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    verify(parser.parse_args().revision)
