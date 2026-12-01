# Local installation and operation

## Requirements
Python 3.11 or newer with venv and pip. Network access to the Python package index on first install or repair. No Node.js, Docker, API key, cloud service or administrator privileges needed for normal use. This is a loopback-only portfolio demonstration.

## Start
- Windows: double-click Start CMS.cmd (or run it from Command Prompt).
- macOS/Linux: run sh start-cms.sh from the extracted repository.
- Alternatively: python scripts/launch_local.py

Keep the launcher console open. Open the displayed URL, then use the displayed one-run admin token. An externally supplied CMS_ADMIN_TOKEN is supported and is not printed. Stop with Ctrl+C. A restart invalidates sessions, but preserves content.

## Data
The launcher prints its exact database path. Existing backend/data/cms.sqlite3 is reused if present. If legacy and new user-data databases both exist, choose explicitly using --db PATH. No automatic relocation, deletion or merge. The manual Uvicorn command retains the original default. New databases use the OS user-data location. Local SQLite files and backups are plaintext; protect them with your OS account permissions.

## Troubleshooting
- Missing Python: install from python.org; make python or py available.
- Dependency installation fails: check internet access and retry with --repair.
- Port occupied: stop the previous process or choose --port 8001.
- A different content set appears: stop, inspect the printed database path, and use --db to choose the correct database.
- Token not accepted: use the token printed by the currently running process, not a previous run.

## Backups
Stop the server. Run the existing verified backup command with the printed database path and a new output filename, using the virtual environment Python. Restore rehearsals should use a separate copy with --db. Never overwrite an active database. No automatic migration backup is created; back up before upgrading an existing installation.

## Scope
Launchers do not install Python itself, launch at OS login, open firewall ports, install an executable or automatically open a browser. The launcher uses version constraints in backend/requirements-lock.txt based on the observed Windows/Ubuntu Python 3.12 runtime installs. CI provides separate local and static archives with SHA-256 checksums and per-file manifests. Extract the local archive to a writable directory, verify its archive checksum first, then run the launcher. A local archive is source distribution, not a standalone executable or offline package installer. The operational CI gate runs the packaged Python launcher in a clean directory on Windows and Ubuntu, checks authentication, restart persistence, backup/restore and occupied-port behavior using disposable databases. Windows uses process-tree termination in CI rather than an interactive Ctrl+C; manual wrapper and macOS testing remain outstanding.
