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
Launchers do not install Python itself, launch at OS login, open firewall ports, install an executable or automatically open a browser. The launcher uses version constraints in backend/requirements-lock.txt based on the observed Windows/Ubuntu Python 3.12 runtime installs. CI provides separate local and static archives with SHA-256 checksums and per-file manifests. Extract the local archive to a writable directory, verify its archive checksum first, then run the launcher. A local archive is source distribution, not a standalone executable or offline package installer. The [verified operational CI gate](https://github.com/tutranz1124-source/CMS-Showcase/actions/runs/46621468525) passed on Windows and Ubuntu using the packaged Python launcher in a clean directory, checking authentication, restart persistence, backup/restore and occupied-port behavior with disposable databases. Windows uses process-tree termination in CI rather than an interactive Ctrl+C; manual wrapper and macOS testing remain outstanding.

## Detailed source maintenance reference

### Source startup

#### Static demo

From the repository root, with Python 3.11+:

```sh
python scripts/build_pages.py _site
python -m http.server 8080 --bind 127.0.0.1 --directory _site
```

Open http://127.0.0.1:8080/ and select CMS workspace. The build destination must not already exist; use a fresh directory for another build. This packages only the static frontend, not the backend or repository files.

#### Full-stack edition — quick start

Install Python 3.11+ first. On Windows, double-click **Start CMS.cmd**. On macOS/Linux, run `sh start-cms.sh`. The first run creates the repository's virtual environment and installs dependencies (internet access required). Later runs reuse the environment unless requirements change. Open the loopback URL printed in the console and enter the generated per-run admin token. Keep the console private and stop the server with Ctrl+C.

New launcher databases are stored outside the repository: `%LOCALAPPDATA%\FormFieldCMS\cms.sqlite3` on Windows, `~/Library/Application Support/FormFieldCMS/cms.sqlite3` on macOS, or the XDG user-data directory on Linux. An existing legacy database under `backend/data/` is reused, not moved; if both locations contain a database the launcher asks you to select one with `--db` or `CMS_DB_PATH`. The manual startup below still uses its original default. The launcher generates a new token every run unless you supply `CMS_ADMIN_TOKEN` yourself; it never writes a secret file.

Options: `python scripts/launch_local.py --install-only`, `--repair`, `--db PATH`, or `--port 8001`. For backups use the database path printed by the launcher. See this installation guide.

#### Full-stack edition (manual Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -c backend/requirements-lock.txt
$env:CMS_ADMIN_TOKEN = (.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))")
.\.venv\Scripts\python.exe -m uvicorn backend.main:create_app --factory --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ and select CMS workspace. Enter the generated secret in the login form (view it privately in your shell with `$env:CMS_ADMIN_TOKEN`). Never commit the secret or put it in URLs. /docs links to the local OpenAPI JSON reference without external scripts.

Uploaded images are limited to 5 MiB input, 16 megapixels, 1800px output edge, 2 MiB output, 40 images and 40 MiB total. Only published project covers, galleries and the current hero are publicly served; deletion of referenced images is blocked. Use the verified backup command below with the server stopped.

SQLite data is stored in backend/data/cms.sqlite3 by default; CMS_DB_PATH can override it. Initial fictional records are seeded once. A restart preserves the database but invalidates process-local sessions. Use one loopback-bound worker. Do not expose the server to the internet. No default password, no cloud service.

#### Refresh self-hosted photography

With the existing Python environment and Pillow installed:

```sh
python scripts/prepare_photos.py prepared-photos
python scripts/build_pages.py offline-demo --photos prepared-photos
python -m http.server 8080 --bind 127.0.0.1 --directory offline-demo
```

Preparation needs internet access to the five existing licensed sources. It creates two bounded WebP sizes per scene and a checksum manifest; the resulting static package needs no photo CDN at runtime. The normal static build now packages the committed, checksum-verified WebP assets automatically. The optional flag supplies a replacement prepared directory for local review. The local FastAPI edition remains unchanged. The separate read-only **Prepare offline photography** workflow produces downloadable packages when the sources are reachable. The initial 10 derivatives were generated and verified (870,296 bytes); review refreshed assets before replacing the committed set.

### Export content and enquiries

Overview offers versioned content JSON (all saved properties, including drafts, and website settings). The package lists required uploaded-media IDs but does not contain image bytes, credentials, tracking settings or enquiries. Use SQLite snapshots for full local recovery. Leads offers UTF-8 CSV with UTC timestamps, historical property titles, campaign labels and fictional notes; formula-like cells are escaped. These are private downloads, not remote uploads. Unsaved editor fields are excluded; static content exports reflect the current applied browser state; enquiry exports may include session-only changes when storage fails. Local exports read the authenticated API and are not a multi-table transactional snapshot. The read-only import preview checks complete v1 packages (up to 2 MiB and 250 properties), identifies changed fields and missing media, and displays prospective replacement effects. The local edition validates again on the server, returns a review fingerprint, and allows explicit confirmed replacement of properties and website settings in one SQLite transaction. Stale reviews and missing images block replacement. The static edition uses one combined versioned localStorage document for properties and site settings, with Web Locks serialization and stale-state checks between cooperating tabs. It imports the legacy keys on first read and retains them unchanged; the first successful content write establishes the combined document. Safe content writes require a browser supporting Web Locks on HTTPS or localhost. Failed content writes do not apply session-only changes. Enquiries, media and tracking configuration are retained. Back up before replacing content.

### Back up the local edition

Stop the local server, activate the existing Python environment, and run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m scripts.backup_db "PATH-PRINTED-BY-LAUNCHER.sqlite3" "NEW-BACKUP.sqlite3"
```

Use a new destination filename in an existing private directory outside the repository when possible. The command uses SQLite's backup API, verifies database integrity, validates stored content and checks image references. It refuses to overwrite any file and removes a failed snapshot. For a restore rehearsal, point `CMS_DB_PATH` at a separate copy of the verified snapshot before starting the server. To restore the live database, stop the server and preserve the current database separately before replacing it; never restore over a running database. Sessions and admin secrets are not included in snapshots. No automatic restore or encrypted backup is provided.

