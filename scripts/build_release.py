"""Build deterministic, allowlisted portfolio distribution ZIPs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo

if __package__:
    from .build_pages import ASSETS, ROOT, build
    from .build_styles import PARTS
else:
    from build_pages import ASSETS, ROOT, build
    from build_styles import PARTS

LOCAL_EXTRA = (
    "README.md", "Start CMS.cmd", "start-cms.sh",
    "backend/__init__.py", "backend/auth.py", "backend/content_models.py",
    "backend/content_routes.py", "backend/db.py", "backend/edit_guard.py",
    "backend/main.py", "backend/media.py", "backend/models.py",
    "backend/portability.py", "backend/public_pages.py", "backend/recovery.py",
    "backend/revisions.py", "backend/security.py", "backend/web.py",
    "backend/requirements.txt", "backend/requirements-lock.txt",
    "scripts/backup_db.py", "scripts/build_pages.py", "scripts/build_styles.py",
    "scripts/launch_local.py", "scripts/prepare_photos.py",
    "docs/INSTALL.md", "docs/IMAGE_CREDITS.md", "docs/ARCHITECTURE.md",
    "docs/CASE_STUDY.md", "docs/DEMO_WALKTHROUGH.md", "docs/RELEASE.md",
    "styles/README.md", "photos/manifest.json",
    *("styles/" + part for part in PARTS),
)
MANIFEST = "RELEASE-MANIFEST.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_bytes(root, name):
    path = root / name
    # Reject symlinks anywhere in the selected path, not merely the file.
    for part in (path, *path.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ValueError("Symlink not allowed: " + name)
    if not path.is_file():
        raise ValueError("Missing release file: " + name)
    data = path.read_bytes()
    if path.suffix in {".py", ".txt", ".md", ".js", ".css", ".html", ".json", ".svg", ".sh", ".cmd"}:
        text = data.decode("utf-8").replace("\r\n", "\n")
        return (text.replace("\n", "\r\n") if path.suffix == ".cmd" else text).encode("utf-8")
    return data


def archive(destination, files, edition, revision):
    manifest = {"format": 1, "edition": edition, "sourceRevision": revision,
                "files": {name: {"bytes": len(data), "sha256": digest(data)}
                          for name, data in sorted(files.items())}}
    entries = {**files, MANIFEST: (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode("utf-8")}
    with ZipFile(destination, "x", compression=ZIP_STORED) as zip_file:
        for name, data in sorted(entries.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if name == "start-cms.sh" else 0o100644) << 16
            info.compress_type = ZIP_STORED
            zip_file.writestr(info, data)
    verify_archive(destination, set(files))
    return digest(destination.read_bytes())


def verify_archive(path, expected):
    with ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != expected | {MANIFEST}:
            raise ValueError("Unexpected release files")
        manifest = json.loads(archive.read(MANIFEST))
        if set(manifest["files"]) != expected:
            raise ValueError("Incomplete release manifest")
        for name, item in manifest["files"].items():
            data = archive.read(name)
            if item != {"bytes": len(data), "sha256": digest(data)}:
                raise ValueError("Release checksum mismatch")
        if archive.testzip() is not None:
            raise ValueError("Release ZIP integrity failure")
    return manifest


def build_release(destination, revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Provide a full lowercase source commit SHA")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    # Verify the normal static build (including photo and stylesheet integrity)
    # before constructing either distribution.
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "static"
        build(stage)
        static_names = (*ASSETS, ".nojekyll", *(
            "photos/" + name for name in sorted(json.loads((ROOT/"photos/manifest.json").read_text(encoding="utf-8")))
        ))
        static = {name: file_bytes(stage, name) for name in static_names}
        # Credits travel with both editions; never distribute standalone photos.
        static["IMAGE_CREDITS.md"] = file_bytes(ROOT, "docs/IMAGE_CREDITS.md")
        local = {name: file_bytes(ROOT, name) for name in LOCAL_EXTRA}
        local.update({name: data for name, data in static.items() if name not in {".nojekyll","IMAGE_CREDITS.md"}})
        destination.mkdir(exist_ok=False)
        try:
            checksums = []
            for edition, files in (("static", static), ("local", local)):
                name = f"form-field-cms-{edition}-{revision[:12]}.zip"
                checksum = archive(destination/name, files, edition, revision)
                checksums.append(f"{checksum}  {name}\n")
            (destination/"SHA256SUMS.txt").write_bytes("".join(checksums).encode("ascii"))
        except BaseException:
            shutil.rmtree(destination)
            raise
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--revision", required=True, help="Full source commit SHA (provenance label)")
    args = parser.parse_args()
    print("Verified release packages:", build_release(args.destination, args.revision))


if __name__ == "__main__":
    main()
