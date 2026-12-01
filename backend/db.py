"""Small SQLite repository with atomic writes and schema initialization."""
from contextlib import contextmanager
from pathlib import Path
import sqlite3
import json

from .models import slugify

V4_FIELDS = ("title", "location", "description", "status", "slug", "landingUrl", "seoTitle", "seoDescription", "coverImage", "coverAlt")
FIELDS = V4_FIELDS + ("propertyType", "developmentStage", "extendedDescription", "highlights", "gallery")
JSON_FIELDS = frozenset({"highlights", "gallery"})


def project_record(row):
    result = dict(row)
    for key in JSON_FIELDS:
        result[key] = json.loads(result[key])
    return result


def project_values(record):
    return tuple(json.dumps(record[key], ensure_ascii=False) if key in JSON_FIELDS else record[key] for key in FIELDS)

SEED = (
    ("p1", "The Canopy", "Garden District · Fictional", "A quiet residential collection built around open green spaces.", "published", "the-canopy", "./landing-demo.html", "", ""),
    ("p2", "Meridian House", "Riverside · Fictional", "Contemporary homes with a connection to the waterfront.", "published", "meridian-house", "", "", ""),
    ("p3", "Studio Quarter", "Arts District · Fictional", "A mixed-use concept for creative urban living.", "draft", "studio-quarter", "", "", ""),
)


@contextmanager
def connection(path: Path, write: bool = False):
    db = sqlite3.connect(path, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        if write:
            db.execute("BEGIN IMMEDIATE")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with connection(path, write=True) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            db.execute("""CREATE TABLE projects (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL, location TEXT NOT NULL, description TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('draft','published')),
                slug TEXT NOT NULL UNIQUE, landingUrl TEXT NOT NULL,
                seoTitle TEXT NOT NULL, seoDescription TEXT NOT NULL
            )""")
            db.executemany("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?)", SEED)
            db.execute("PRAGMA user_version = 1")
            version = 1
        if version == 1:
            # Separate singleton documents for settings; never reseed existing projects.
            db.execute("""CREATE TABLE cms_settings (
                key TEXT PRIMARY KEY CHECK(key IN ('site','tracking')),
                value TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE leads (
                id TEXT PRIMARY KEY, createdAt INTEGER NOT NULL,
                projectId TEXT NOT NULL, projectTitle TEXT NOT NULL,
                topic TEXT NOT NULL, source TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('new','contacted','closed')),
                note TEXT NOT NULL, attribution TEXT NOT NULL
            )""")
            # Keep historical project snapshots even after project deletion.
            db.execute("PRAGMA user_version = 2")
            version = 2
        if version == 2:
            db.execute("ALTER TABLE projects ADD COLUMN coverImage TEXT NOT NULL DEFAULT 'auto' CHECK(coverImage IN ('auto','hero','canopy','meridian','studio','interior'))")
            db.execute("ALTER TABLE projects ADD COLUMN coverAlt TEXT NOT NULL DEFAULT ''")
            db.execute("PRAGMA user_version = 3")
            version = 3
        if version == 3:
            # Replace the v3 fixed-catalog constraint without changing records or order.
            db.execute("""CREATE TABLE projects_v4 (
                id TEXT PRIMARY KEY, title TEXT NOT NULL, location TEXT NOT NULL,
                description TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('draft','published')),
                slug TEXT NOT NULL UNIQUE, landingUrl TEXT NOT NULL, seoTitle TEXT NOT NULL,
                seoDescription TEXT NOT NULL, coverImage TEXT NOT NULL DEFAULT 'auto',
                coverAlt TEXT NOT NULL DEFAULT ''
            )""")
            columns = "id, " + ", ".join(V4_FIELDS)
            db.execute(f"INSERT INTO projects_v4 ({columns}) SELECT {columns} FROM projects ORDER BY rowid")
            db.execute("DROP TABLE projects")
            db.execute("ALTER TABLE projects_v4 RENAME TO projects")
            db.execute("""CREATE TABLE media (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, width INTEGER NOT NULL,
                height INTEGER NOT NULL, data BLOB NOT NULL
            )""")
            db.execute("PRAGMA user_version = 4")
            version = 4
        if version == 4:
            for field in ("propertyType", "developmentStage", "extendedDescription"):
                db.execute(f"ALTER TABLE projects ADD COLUMN {field} TEXT NOT NULL DEFAULT ''")
            for field in ("highlights", "gallery"):
                db.execute(f"ALTER TABLE projects ADD COLUMN {field} TEXT NOT NULL DEFAULT '[]'")
            db.execute("PRAGMA user_version = 5")
            version = 5
        if version != 5:
            raise RuntimeError("Unsupported database schema version")


def available_slug(db, title: str) -> str:
    base = slugify(title)
    candidate = base
    index = 2
    while db.execute("SELECT 1 FROM projects WHERE slug = ?", (candidate,)).fetchone():
        suffix = f"-{index}"
        candidate = base[:80-len(suffix)].rstrip("-") + suffix
        index += 1
    return candidate
