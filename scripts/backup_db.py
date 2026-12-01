"""Create a verified, non-overwriting local SQLite snapshot. Run from repo root."""
import argparse
from contextlib import closing
import os
from pathlib import Path
import sqlite3

from backend.content_models import Lead, SiteSettings, TrackingSettings
from backend.db import project_record
from backend.content_routes import lead_record
from backend.models import Project
from backend.media import is_upload

from backend.revisions import REVISION_LIMIT, RESOURCE_LIMIT, validate_revision

SCHEMA_VERSION = 6


def verify_snapshot(db):
    db.row_factory = sqlite3.Row
    result = [row[0] for row in db.execute("PRAGMA integrity_check")]
    if result != ["ok"]:
        raise ValueError("SQLite integrity check failed")
    if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        raise ValueError("Unsupported snapshot schema; start the current CMS to migrate first")
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"projects", "cms_settings", "leads", "media", "content_revisions"} <= tables:
        raise ValueError("Not a complete CMS database")
    media = {row[0] for row in db.execute("SELECT id FROM media")}
    references = set()
    for row in db.execute("SELECT * FROM projects"):
        project = Project.model_validate(project_record(row))
        references.update(key for key in [project.coverImage, *project.gallery] if is_upload(key))
    for row in db.execute("SELECT key,value FROM cms_settings"):
        if row["key"] == "site":
            site = SiteSettings.model_validate_json(row["value"])
            if is_upload(site.heroImage):
                references.add(site.heroImage)
        elif row["key"] == "tracking":
            TrackingSettings.model_validate_json(row["value"])
        else:
            raise ValueError("Unknown settings document")
    for row in db.execute("SELECT * FROM leads"):
        Lead.model_validate(lead_record(row))
    if references - media:
        raise ValueError("Snapshot contains missing media references")
    if db.execute("SELECT COUNT(*) FROM content_revisions").fetchone()[0] > REVISION_LIMIT:
        raise ValueError("Revision retention limit exceeded")
    if db.execute("SELECT 1 FROM content_revisions GROUP BY kind, resourceId HAVING COUNT(*) > ?", (RESOURCE_LIMIT,)).fetchone():
        raise ValueError("Resource revision retention limit exceeded")
    for row in db.execute("SELECT * FROM content_revisions"):
        validate_revision(row)
    # Historical references need not still exist; current references must.
    return {table: db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("projects", "cms_settings", "leads", "media", "content_revisions")}


def backup(source: Path, destination: Path):
    source = source.resolve(strict=True)
    destination = destination.absolute()
    if not source.is_file():
        raise ValueError("Source must be an existing CMS database")
    # Never overwrite an existing file (including the live database or a symlink).
    # O_EXCL also closes the check/create race; restrictive mode on POSIX.
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as original:
            with closing(sqlite3.connect(destination)) as snapshot:
                original.backup(snapshot)
                counts = verify_snapshot(snapshot)
        return counts
    except BaseException:
        destination.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        counts = backup(args.source, args.destination)
    except (OSError, sqlite3.Error, ValueError) as error:
        # Do not print database row values or validation input.
        parser.exit(1, "Backup failed (" + type(error).__name__ + "). No verified snapshot created.\n")
    print("Verified snapshot created. " + ", ".join(f"{key}: {value}" for key, value in counts.items()))


if __name__ == "__main__":
    main()
