"""Prepare and launch the local CMS without modifying existing content."""
import argparse
import hashlib
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = ROOT / "backend" / "requirements.txt"
LOCK = ROOT / "backend" / "requirements-lock.txt"
LEGACY_DB = ROOT / "backend" / "data" / "cms.sqlite3"


def default_data_dir(env=None, platform=None, home=None):
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    home = Path.home() if home is None else Path(home)
    if platform == "win32":
        return Path(env.get("LOCALAPPDATA") or home / "AppData" / "Local") / "FormFieldCMS"
    if platform == "darwin":
        return home / "Library" / "Application Support" / "FormFieldCMS"
    xdg = Path(env.get("XDG_DATA_HOME") or home / ".local" / "share")
    return (xdg if xdg.is_absolute() else home / ".local" / "share") / "form-field-cms"


def choose_database(explicit=None, env=None, legacy=LEGACY_DB):
    env = os.environ if env is None else env
    selected = explicit or env.get("CMS_DB_PATH")
    if selected:
        return Path(selected).expanduser().resolve()
    target = default_data_dir(env) / "cms.sqlite3"
    if legacy.exists() and target.exists() and legacy.resolve() != target.resolve():
        raise ValueError("Both legacy and user-data databases exist. Choose one using --db or CMS_DB_PATH.")
    # Do not silently create a fresh database for an existing installation.
    return (legacy if legacy.exists() else target).resolve()


def environment_python(directory):
    return directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(command, **kwargs):
    return subprocess.run([str(part) for part in command], cwd=ROOT, check=True, **kwargs)


def prepare_environment(directory, reinstall=False):
    python = environment_python(directory)
    if not python.is_file():
        run([sys.executable, "-m", "venv", directory])
    marker = directory / ".cms-requirements.sha256"
    digest = hashlib.sha256(REQUIREMENTS.read_bytes() + b"\n" + LOCK.read_bytes()).hexdigest()
    previous = marker.read_text(encoding="ascii").strip() if marker.is_file() else ""
    if reinstall or previous != digest:
        run([python, "-m", "pip", "install", "-r", REQUIREMENTS, "-c", LOCK])
        run([python, "-m", "pip", "check"])
        run([python, "-c", "import fastapi, pydantic, uvicorn, PIL; from backend.main import create_app"])
        marker.write_text(digest + "\n", encoding="ascii")
    else:
        run([python, "-c", "import fastapi, pydantic, uvicorn, PIL; from backend.main import create_app"])
    return python


def check_port(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        # Best-effort check; Uvicorn remains the authoritative bind operation.
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind(("127.0.0.1", port))


def server_environment(db, env=None):
    result = dict(os.environ if env is None else env)
    token = result.get("CMS_ADMIN_TOKEN") or secrets.token_urlsafe(32)
    if not 32 <= len(token) <= 512 or any(not 33 <= ord(c) <= 126 for c in token):
        raise ValueError("CMS_ADMIN_TOKEN must be a printable ASCII secret of 32–512 characters.")
    result.update(CMS_DB_PATH=str(db), CMS_ADMIN_TOKEN=token)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Explicit database path; otherwise preserve legacy data or use user-data directory")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--install-only", action="store_true", help="Prepare dependencies without starting the server")
    parser.add_argument("--repair", action="store_true", help="Rerun dependency installation")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.exit(1, "Python 3.11 or newer is required.\n")
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")
    try:
        if not args.install_only:
            db = choose_database(args.db)
            if db.exists() and not db.is_file():
                raise ValueError("The selected database path is not a file.")
            env = server_environment(db)
            check_port(args.port)
        python = prepare_environment(ROOT / ".venv", args.repair)
        if args.install_only:
            print("Local CMS dependencies are ready.", flush=True)
            return 0
        db.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        print("\nFORM & FIELD — local CMS", flush=True)
        print(f"Database: {db}", flush=True)
        print(f"Open: http://127.0.0.1:{args.port}/#admin", flush=True)
        if os.environ.get("CMS_ADMIN_TOKEN"):
            print("Using your existing CMS_ADMIN_TOKEN. Keep it private.", flush=True)
        else:
            print("Admin token (this run only; keep private): " + env["CMS_ADMIN_TOKEN"], flush=True)
        print("Stop with Ctrl+C. Do not expose this service to the network.\n", flush=True)
        run([python, "-m", "uvicorn", "backend.main:create_app", "--factory",
             "--host", "127.0.0.1", "--port", str(args.port), "--workers", "1"], env=env)
        return 0
    except KeyboardInterrupt:
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        # Never include environment variables or credentials in diagnostic output.
        print("Launcher failed (" + type(error).__name__ + ").", file=sys.stderr)
        if isinstance(error, ValueError):
            print(str(error), file=sys.stderr)
        print("Check Python, dependencies, database path and port. Use --repair for dependency problems.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
